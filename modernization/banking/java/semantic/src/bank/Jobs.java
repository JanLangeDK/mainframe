package bank;

import static bank.Report.counted;
import static bank.Report.line;
import static bank.Report.money;
import static bank.Report.sub;

import bank.Domain.Account;
import bank.Domain.Control;
import bank.Domain.Customer;
import bank.Domain.Entry;
import bank.Domain.SysCtl;
import bank.Domain.Transaction;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.function.UnaryOperator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The daily batch jobs: same inputs, datasets, reports and return codes as the legacy JCL (CONTRACT.md). */
public final class Jobs {
    private Jobs() {}

    static final class Abend extends RuntimeException {
        private static final long serialVersionUID = 1L;

        Abend(String code) {
            super(code);
        }
    }

    static final class Result {
        int rc;
        final List<String> lines = new ArrayList<>(), abends = new ArrayList<>(), notExecuted = new ArrayList<>(),
                log = new ArrayList<>();
    }

    record Args(Store store, String date, Map<String, String> sets, Map<String, List<String>> files) {
        List<String> cards(String name) {
            return files.getOrDefault(name, List.of()).stream().map(Text::card).toList();
        }
    }

    static final Map<String, Function<Args, Result>> ALL = Map.ofEntries(
            Map.entry("BKINIT", Setup::init), Map.entry("BKLOADM", Setup::loadMasters), Map.entry("BKVAL", Jobs::validate),
            Map.entry("BKBKUP", Jobs::backup), Map.entry("BKPOST", Jobs::post), Map.entry("BKINT", Jobs::interest),
            Map.entry("BKREC", EndOfDay::reconcile), Map.entry("BKSTM", Statements::run),
            Map.entry("BKEXC", EndOfDay::exceptions), Map.entry("BKCOMIT", Jobs::commit), Map.entry("BKREST", Jobs::restart),
            Map.entry("BKDUMP", Listings::dump), Map.entry("BKHLIST", Listings::history),
            Map.entry("BKFIXV", Setup::replaceValid));

    /** The operations guard of a job: a refusal result (RC 16, later steps skipped) or null when allowed. */
    static Result refusal(Args a, String function, SysCtl ctl, String... skipped) {
        String reason = Rules.operationsRefusal(function, a.date(), ctl);
        return reason.isEmpty() ? null : refused(a, function, ctl, reason, skipped);
    }

    private static Result refused(Args a, String function, SysCtl ctl, String reason, String... skipped) {
        Result r = new Result();
        r.rc = 16;
        r.log.add("BKCTL %s %s REFUSED: %s".formatted(function, a.date(), reason));
        r.log.add("BKCTL LAST COMPLETED %s IN PROGRESS %s %s".formatted(ctl.last(), ctl.open(), ctl.stage()));
        r.notExecuted.addAll(List.of(skipped));
        return r;
    }

    /** Records a report's mark (BR-O06); outside the day in progress after interest it is only logged. */
    static void recordCheck(Args a, Result res, String function, UnaryOperator<SysCtl> mark) {
        SysCtl ctl = a.store().sysctl();
        String reason = Rules.operationsRefusal(function, a.date(), ctl);
        if (reason.equals(Rules.NO_SYSCTL)) {
            res.rc = 16;
            res.log.addAll(refused(a, function, ctl, reason).log);
        } else if (!reason.isEmpty()) {
            res.log.add("BKCTL %s %s NOT RECORDED: %s".formatted(function, a.date(), reason));
        } else {
            a.store().saveSysctl(mark.apply(ctl));
        }
    }

    static Result validate(Args a) {
        Result res = new Result();
        SysCtl ctl = a.store().sysctl();
        String reason = !Rules.businessDate(a.date()).valid() ? "INVALID BUSINESS DATE"
                : Rules.operationsRefusal("VALIDATE", a.date(), ctl);
        if (!reason.isEmpty()) {
            res.rc = 16;
            res.lines.add(line("BKVAL REFUSED: ", reason));
            res.lines.add(line("DATE ", Text.pad(a.date(), 8), " LAST COMPLETED ", Text.pad(ctl.last(), 8), " IN PROGRESS ",
                    Text.pad(ctl.open(), 8)));
            return res;
        }
        List<String> cards = a.cards("TRANSACTIONS");
        List<Transaction> all = new ArrayList<>();
        for (int i = 0; i < cards.size(); i++) all.add(new Transaction(cards.get(i), i + 1));
        Rules.markDuplicates(all);
        for (Transaction t : all) {
            String code = Rules.validationReason(t, a.date());
            t.reason = code.isEmpty() && t.duplicate ? "V08" : code;
        }
        List<Transaction> valid = all.stream().filter(t -> t.reason.isEmpty()).toList();
        List<Transaction> rejects = all.stream().filter(t -> !t.reason.isEmpty()).toList();
        BigDecimal amount = valid.stream().map(Transaction::amount).reduce(BigDecimal.ZERO, BigDecimal::add);
        a.store().saveTransactions("valid", valid);
        a.store().saveTransactions("valrej", rejects);
        a.store().saveControl("valctl", new Control("BKVAL", a.date(), List.of(all.size(), valid.size(), rejects.size(), 0),
                List.of(amount, BigDecimal.ZERO), BigDecimal.ZERO));
        res.lines.addAll(List.of(line("BKVAL VALIDATION  BUSINESS DATE ", Text.pad(a.date(), 8)),
                counted("RECORDS READ", all.size()), counted("VALID", valid.size()), counted("REJECTED", rejects.size()),
                money("VALID AMOUNT", amount)));
        return res;
    }

    static Result backup(Args a) {
        SysCtl ctl = a.store().sysctl();
        Result refused = refusal(a, "BACKUP", ctl, "BACKUP", "OPEN");
        if (refused != null) return refused;
        if (!a.store().control("valctl").date().equals(a.date()))
            return refused(a, "BACKUP", ctl, "LAST GOOD VALIDATION IS NOT OF THIS DATE", "BACKUP", "OPEN");
        a.store().addGeneration("acctbk", a.store().accounts().values(), Store::fields);
        a.store().addGeneration("custbk", a.store().customers().values(), Store::fields);
        a.store().saveSysctl(new SysCtl(ctl.last(), a.date(), "OPENED"));
        Result res = new Result();
        res.log.add("BKCTL OPEN %s OK".formatted(a.date()));
        return res;
    }

    private static final Pattern SPACE = Pattern.compile("\\(TRK,\\((\\d+),(\\d+)\\)\\)");

    /** Records a history dataset holds for SPACE=(TRK,(p,s)): 15 secondary extents, 190 records a track. */
    static int historyCapacity(String space) {
        Matcher m = SPACE.matcher(space);
        if (!m.matches()) throw new IllegalArgumentException("SPACE " + space);
        return (Integer.parseInt(m.group(1)) + 15 * Integer.parseInt(m.group(2))) * 190;
    }

    static Result post(Args a) {
        Result res = new Result();
        Store s = a.store();
        SysCtl ctl = s.sysctl();
        Result refused = refusal(a, "POST", ctl, "CLEAN", "POST", "DONE");
        if (refused != null) return refused;
        s.saveSysctl(ctl.at("POSTING"));
        s.delete("hist", "postrej", "postctl");
        Posting p = new Posting(s.accounts(), a.date(), historyCapacity(a.sets().getOrDefault("HISTSPC", "(TRK,(30,30))")));
        try {
            s.transactions("valid").forEach(p::post);
        } catch (Abend e) {
            res.abends.add(e.getMessage());
            res.notExecuted.add("DONE");
        }
        s.saveEntries("hist", p.history);        // after an abend the partial work files remain; masters unchanged
        s.saveTransactions("postrej", p.rejects);
        if (!res.abends.isEmpty()) return res;
        s.saveAccounts(p.accounts);
        s.saveControl("postctl", new Control("BKPOST", a.date(), List.of(p.posted, p.rejects.size(), p.history.size(), p.fees),
                List.of(p.credits, p.debits), BigDecimal.ZERO));
        s.saveSysctl(ctl.at("POSTED"));
        res.lines.addAll(List.of(line("BKPOST POSTING    BUSINESS DATE ", Text.pad(a.date(), 8)),
                counted("POSTED", p.posted), counted("REJECTED", p.rejects.size()), counted("HISTORY RECORDS", p.history.size()),
                counted("OVERDRAFT FEES", p.fees), money("CREDITS", p.credits), money("DEBITS", p.debits)));
        return res;
    }

    static Result interest(Args a) {
        Result res = new Result();
        Store s = a.store();
        SysCtl ctl = s.sysctl();
        Result refused = refusal(a, "INTEREST", ctl, "CLEAN", "INT", "DONE");
        if (refused != null) return refused;
        s.saveSysctl(ctl.at("INTEREST"));
        s.delete("intctl");
        Rules.BusinessDate day = Rules.businessDate(a.date());
        if (!day.valid()) {
            res.rc = 16;
            res.lines.add("BKINT REFUSED: INVALID BUSINESS DATE");
            res.notExecuted.add("DONE");
            return res;
        }
        TreeMap<String, Account> accounts = s.accounts();
        List<Entry> entries = new ArrayList<>();
        int accrued = 0;
        BigDecimal credits = BigDecimal.ZERO, debits = BigDecimal.ZERO, remainders = BigDecimal.ZERO;
        for (Account acct : accounts.values()) {
            Rules.Interest i = Rules.applyInterest(acct, day.monthEnd());
            accrued += i.accrued() ? 1 : 0;
            credits = credits.add(i.credit());
            debits = debits.add(i.debit());
            remainders = remainders.add(i.remainder());
            if (i.credit().signum() != 0) entries.add(new Entry(a.date(), acct.no, Entry.INTEREST_SEQ, "INT", i.credit(),
                    acct.balance.add(i.debit()), "INTEREST", "CREDIT INTEREST", "1"));
            if (i.debit().signum() != 0) entries.add(new Entry(a.date(), acct.no, Entry.INTEREST_SEQ, "ODI", i.debit().negate(),
                    acct.balance, "INTEREST", "OVERDRAFT INTEREST", "2"));
            if (i.credit().signum() != 0 || i.debit().signum() != 0) acct.lastActivity = a.date();
        }
        s.saveAccounts(accounts);
        List<Entry> hist = s.entries("hist");
        hist.addAll(entries);
        s.saveEntries("hist", hist);
        s.saveControl("intctl", new Control("BKINT", a.date(), List.of(accounts.size(), accrued, entries.size(), 0),
                List.of(credits, debits), remainders));
        s.saveSysctl(ctl.at("INTDONE"));
        res.lines.addAll(List.of(line("BKINT INTEREST    BUSINESS DATE ", Text.pad(a.date(), 8), "  MONTH END ",
                        day.monthEnd() ? "Y" : "N"),
                counted("ACCOUNTS READ", accounts.size()), counted("ACCRUED", accrued),
                counted("HISTORY RECORDS", entries.size()), money("CREDIT INTEREST", credits), money("DEBIT INTEREST", debits),
                sub("DISCARDED SUB-CENT", remainders)));
        return res;
    }

    static Result commit(Args a) {
        Result refused = refusal(a, "COMMIT", a.store().sysctl(), "COMMIT");
        if (refused != null) return refused;
        List<Entry> hist = a.store().entries("hist");
        Result res = new Result();
        if (hist.size() > historyCapacity(a.sets().getOrDefault("COMTSPC", "(TRK,(30,30))"))) {
            res.abends.add("COMMIT:SD37");
            return res;
        }
        a.store().addGeneration("hist", hist, Store::fields);
        a.store().saveSysctl(new SysCtl(a.date(), "", ""));
        res.log.add("BKCOMIT %s HISTORY RECORDS %07d".formatted(a.date(), hist.size()));
        return res;
    }

    static Result restart(Args a) {
        Store s = a.store();
        SysCtl ctl = s.sysctl();
        Result refused = refusal(a, "RESTART", ctl, "RESTORE", "REOPEN");
        if (refused != null) return refused;
        s.saveSysctl(ctl.at("RESTORE"));
        TreeMap<String, Account> accounts = s.accounts();
        accounts.putAll(Store.keyed(s.generations("acctbk", Store::account).getLast(), x -> x.no));
        TreeMap<String, Customer> customers = s.customers();
        customers.putAll(Store.keyed(s.generations("custbk", Store::customer).getLast(), x -> x.id));
        s.saveAccounts(accounts);
        s.saveCustomers(customers);
        s.saveSysctl(ctl.at("OPENED"));
        return new Result();
    }

    /** BR-P01..P06 over the day's valid transactions, in input order. */
    static final class Posting {
        final TreeMap<String, Account> accounts;
        final String date;
        final int capacity;
        final List<Entry> history = new ArrayList<>();
        final List<Transaction> rejects = new ArrayList<>();
        int posted, fees;
        BigDecimal credits = BigDecimal.ZERO, debits = BigDecimal.ZERO;

        Posting(TreeMap<String, Account> accounts, String date, int capacity) {
            this.accounts = accounts;
            this.date = date;
            this.capacity = capacity;
        }

        void record(Transaction t, Account acct, String kind, BigDecimal amount, String leg) {
            if (history.size() == capacity) throw new Abend("POST:SD37");
            history.add(new Entry(date, acct.no, t.seq, kind, amount, acct.balance, t.id(), t.narrative(), leg));
            if (amount.signum() > 0) credits = credits.add(amount);
            else debits = debits.subtract(amount);
        }

        void post(Transaction t) {
            Account main = accounts.get(t.account());
            Account to = t.type().equals("XFR") ? accounts.get(t.toAccount()) : null;
            t.reason = Rules.postingReason(t, main, to);
            if (!t.reason.isEmpty()) {
                rejects.add(t);
                return;
            }
            posted++;
            BigDecimal old = main.balance;
            BigDecimal move = t.type().equals("DEP") ? t.amount() : t.amount().negate();
            main.balance = main.balance.add(move);
            main.lastActivity = date;
            record(t, main, t.type().equals("XFR") ? "XFO" : t.type(), move, "1");
            BigDecimal fee = t.type().equals("DEP") ? BigDecimal.ZERO : Rules.overdraftFee(main, old, date);
            if (fee.signum() != 0) {
                fees++;
                main.balance = main.balance.subtract(fee);
                main.feeDate = date;
                record(t, main, "FEE", fee.negate(), "3");
            }
            if (t.type().equals("XFR")) {
                to.balance = to.balance.add(t.amount());
                to.lastActivity = date;
                record(t, to, "XFI", t.amount(), "2");
            }
        }
    }

    static String seq(int n) {
        return "%06d".formatted(n);
    }
}
