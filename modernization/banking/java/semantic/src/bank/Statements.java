package bank;

import static bank.Report.check;
import static bank.Report.counted;
import static bank.Report.edit;
import static bank.Report.line;

import bank.Domain.Account;
import bank.Domain.Customer;
import bank.Domain.Entry;
import bank.Domain.SysCtl;
import bank.Jobs.Args;
import bank.Jobs.Result;
import java.math.BigDecimal;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** Month end: BKSTM account statements (BR-S01) with the closing balance check (BR-S02). */
final class Statements {
    private static final String BALANCE = "-Z,ZZZ,ZZZ,ZZ9.99";

    private Statements() {}

    /** Every history generation plus WORK.HIST, for one month: account -> entries in statement order. */
    static Map<String, List<Entry>> monthHistory(Store s, String month) {
        Comparator<Entry> order = Comparator.comparing(Entry::account, Text.COLLATION).thenComparing(Entry::date, Text.COLLATION)
                .thenComparingInt(Entry::seq).thenComparing(Entry::leg, Text.COLLATION);
        return Stream.concat(s.generations("hist", Store::entry).stream().flatMap(List::stream), s.entries("hist").stream())
                .filter(e -> e.date().startsWith(month)).sorted(order)
                .collect(Collectors.groupingBy(Entry::account, () -> new TreeMap<>(Text.COLLATION), Collectors.toList()));
    }

    static BigDecimal statement(Account a, Customer customer, List<Entry> entries, List<String> lines) {
        String name = customer == null ? "*** CUSTOMER NOT FOUND" : customer.name;
        String[] address = customer == null ? new String[] {"", "", ""} : customer.address;
        BigDecimal running = a.statementOpening;
        lines.add(line("STATEMENT ACCOUNT ", a.no, " CUSTOMER ", a.customer));
        lines.add(line("    ", Text.pad(name, 30)));
        for (String x : address) lines.add(line("    ", Text.pad(x, 30)));
        lines.add(line(Text.pad("OPENING BALANCE", 74), edit(running, BALANCE)));
        for (Entry e : entries) {
            running = running.add(e.amount());
            lines.add(line(e.date(), " ", Jobs.seq(e.seq()), " ", e.type(), " ", Text.pad(e.tranId(), 12), " ",
                    Text.pad(e.narrative(), 24), " ", edit(e.amount(), "-ZZZ,ZZZ,ZZ9.99"), " ", edit(running, BALANCE)));
        }
        lines.add(line(Text.pad("CLOSING BALANCE", 74), edit(running, BALANCE)));
        return running;
    }

    static Result run(Args a) {
        Store s = a.store();
        SysCtl ctl = s.sysctl();
        Result refused = Jobs.refusal(a, "STATEMNT", ctl, "INITW", "SORT", "STM", "DONE");
        if (refused != null) return refused;
        s.saveSysctl(ctl.withStatements("S"));
        String month = a.date().substring(0, 6);
        TreeMap<String, Account> accounts = s.accounts();
        TreeMap<String, Customer> customers = s.customers();
        Map<String, List<Entry>> history = monthHistory(s, month);
        Result res = new Result();
        res.lines.add(line("BKSTM STATEMENTS  PERIOD ", month));
        int count = 0;
        boolean ok = true;
        for (Account acct : accounts.values()) {
            List<Entry> entries = history.getOrDefault(acct.no, List.of());
            if (entries.isEmpty() && acct.balance.signum() == 0) continue;
            count++;
            BigDecimal closing = statement(acct, customers.get(acct.customer), entries, res.lines);
            if (closing.compareTo(acct.balance) != 0) {
                ok = false;
                res.lines.add(line("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", edit(acct.balance, BALANCE)));
            }
            res.lines.add("");
            acct.statementOpening = closing;
        }
        s.saveAccounts(accounts);
        res.lines.add(counted("STATEMENTS", count));
        res.lines.add(check("BR-S02 CLOSING = MASTER", ok));
        if (ok) {
            s.saveSysctl(ctl.withStatements("Y"));
        } else {
            res.rc = 8;
            res.notExecuted.add("DONE");
        }
        return res;
    }
}
