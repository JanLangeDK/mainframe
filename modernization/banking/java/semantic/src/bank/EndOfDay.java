package bank;

import static bank.Report.COUNT;
import static bank.Report.check;
import static bank.Report.edit;
import static bank.Report.errors;
import static bank.Report.line;
import static bank.Report.money;
import static bank.Report.sub;

import bank.Domain.Account;
import bank.Domain.Control;
import bank.Domain.Entry;
import bank.Domain.Transaction;
import bank.Jobs.Args;
import bank.Jobs.Result;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** End of day: BKREC reconciliation (BR-R01..R06) and BKEXC exceptions report. */
final class EndOfDay {
    private EndOfDay() {}

    record Flow(int count, BigDecimal credits, BigDecimal debits) {
        static Flow of(List<Entry> entries) {
            BigDecimal cr = BigDecimal.ZERO, dr = BigDecimal.ZERO;
            for (Entry e : entries) {
                if (e.amount().signum() > 0) cr = cr.add(e.amount());
                else dr = dr.subtract(e.amount());
            }
            return new Flow(entries.size(), cr, dr);
        }

        boolean matches(Control c) {
            return c.counts().get(2) == count && c.amounts().get(0).compareTo(credits) == 0
                    && c.amounts().get(1).compareTo(debits) == 0;
        }
    }

    static BigDecimal total(Stream<Account> accounts) {
        return accounts.map(a -> a.balance).reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    static Result reconcile(Args a) {
        Store s = a.store();
        Result res = new Result();
        Jobs.recordCheck(a, res, "RECON", c -> c.withReconciled(""));
        if (res.rc != 0) {
            res.notExecuted.addAll(List.of("EXPECT", "EMPTY", "EMPTY2", "SORTEXP", "SORTHIS", "DETAIL", "REC", "DONE"));
            return res;
        }
        List<Account> backup = s.generations("acctbk", Store::account).getLast();
        Map<String, Account> masters = s.accounts();
        BigDecimal before = total(backup.stream()), after = total(masters.values().stream());
        List<Entry> hist = s.entries("hist");
        Flow hp = Flow.of(hist.stream().filter(e -> !e.interest()).toList());
        Flow hi = Flow.of(hist.stream().filter(Entry::interest).toList());
        Control val = s.control("valctl"), post = s.control("postctl"), intr = s.control("intctl");
        BigDecimal expected = before.add(hp.credits()).add(hi.credits()).subtract(hp.debits()).subtract(hi.debits());
        var checks = new LinkedHashMap<String, Boolean>();
        checks.put("BR-R01 BALANCES", after.compareTo(expected) == 0);
        checks.put("BR-R02 RECORD COUNTS", val.counts().get(0) == val.counts().get(1) + val.counts().get(2)
                && val.counts().get(1) == post.counts().get(0) + post.counts().get(1));
        checks.put("BR-R03 CONTROL TOTALS", Stream.of(val, post, intr).allMatch(c -> c.date().equals(a.date()))
                && hp.matches(post) && hi.matches(intr));
        res.lines.addAll(List.of(line("BKREC RECONCILE   BUSINESS DATE ", Text.pad(a.date(), 8)),
                money("BALANCES BEFORE", before), money("CREDITS", hp.credits().add(hi.credits())),
                money("DEBITS", hp.debits().add(hi.debits())), money("BALANCES AFTER", after)));
        checks.forEach((label, ok) -> res.lines.add(check(label, ok)));
        res.lines.add(sub("BR-R04 DISCARDED", intr.remainder()));
        Detail.Findings found = Detail.check(s, a.date(), backup, masters, hist);
        addFindings(res, found);
        if (checks.containsValue(false) || !found.clean()) {
            res.rc = 8;
            res.notExecuted.add("DONE");
        } else {
            Jobs.recordCheck(a, res, "RECONOK", c -> c.withReconciled("Y"));
        }
        return res;
    }

    /** BR-R05 and BR-R06, printed only when they fail: number of errors and the first one. */
    private static void addFindings(Result res, Detail.Findings found) {
        if (!found.accounts.isEmpty()) {
            Detail.AccountError e = found.accounts.getFirst();
            String note = e.expected().compareTo(e.found()) == 0
                    ? "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" : "";
            res.lines.addAll(List.of(check("BR-R05 ACCOUNTS", false), errors("  ACCOUNTS IN ERROR", found.accounts.size()),
                    line("  FIRST: ACCOUNT ", e.account(), note), money("  EXPECTED BALANCE", e.expected()),
                    money("  BALANCE FOUND", e.found())));
        }
        if (!found.movements.isEmpty()) {
            Detail.MovementError e = found.movements.getFirst();
            res.lines.addAll(List.of(check("BR-R06 TRANSACTIONS", false),
                    errors("  MOVEMENTS IN ERROR", found.movements.size()),
                    line("  FIRST: ", Text.pad(e.kind(), 8), " ACCOUNT ", e.account(), " SEQ ", Jobs.seq(e.seq()), " ID ",
                            e.tranId())));
        }
    }

    static Result exceptions(Args a) {
        List<Transaction> rejects = new ArrayList<>(a.store().transactions("valrej"));
        rejects.addAll(a.store().transactions("postrej"));
        rejects.sort(Comparator.comparing((Transaction t) -> t.reason, Text.COLLATION)
                .thenComparing(Transaction::id, Text.COLLATION).thenComparingInt(t -> t.seq));
        Result res = new Result();
        res.lines.add(line("BKEXC EXCEPTIONS  BUSINESS DATE ", Text.pad(a.date(), 8)));
        var groups = rejects.stream().collect(Collectors.groupingBy(t -> t.reason, LinkedHashMap::new, Collectors.toList()));
        groups.forEach((reason, group) -> {
            String text = Text.pad(Rules.REASON_TEXT.getOrDefault(reason, "UNKNOWN REASON"), 25);
            for (Transaction t : group) res.lines.add(line(reason, " ", text, " ", Jobs.seq(t.seq), " ", t.card));
            res.lines.add(line("TOTAL ", reason, " ", text, edit(group.size(), COUNT)));
        });
        res.lines.add(line(Text.pad("TOTAL EXCEPTIONS", 35), edit(rejects.size(), COUNT)));
        Jobs.recordCheck(a, res, "EXCEPTOK", c -> c.withExceptions("Y"));
        return res;
    }
}
