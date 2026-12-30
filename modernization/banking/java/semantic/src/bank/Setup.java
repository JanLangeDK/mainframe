package bank;

import bank.Domain.Account;
import bank.Domain.Customer;
import bank.Domain.SysCtl;
import bank.Domain.Transaction;
import bank.Jobs.Args;
import bank.Jobs.Result;
import java.math.BigDecimal;
import java.util.Comparator;
import java.util.List;
import java.util.TreeMap;

/** BKINIT (empty datasets), BKLOADM (masters from load cards) and the test-only BKFIXV. */
final class Setup {
    private Setup() {}

    static Result init(Args a) {
        Store s = a.store();
        s.addGeneration("hist", List.<Domain.Entry>of(), Store::fields);   // day 0
        s.saveSysctl(new SysCtl("00000000", "", ""));
        s.saveTransactions("valid", List.of());
        s.saveTransactions("valrej", List.of());
        s.delete("valctl");
        return new Result();
    }

    /** Test only: WORK.VALID becomes the one given transaction. */
    static Result replaceValid(Args a) {
        a.store().saveTransactions("valid", List.of(new Transaction(a.cards("TRANSACTIONS").getFirst(), 1)));
        return new Result();
    }

    /** ACCTLOAD card -> account, null when a money field is not numeric. */
    static Account loadAccount(String c) {
        String[] f = {c.substring(21, 34), c.substring(34, 43), c.substring(43, 48), c.substring(48, 53), c.substring(53, 62),
            c.substring(62, 71)};
        for (String x : f) if (!Text.numeric(x)) return null;
        Account a = new Account();
        a.no = c.substring(0, 10);
        a.customer = c.substring(10, 18);
        a.type = c.substring(18, 19);
        a.status = c.substring(19, 20);
        BigDecimal balance = new BigDecimal(f[0]).movePointLeft(2);
        a.balance = c.charAt(20) == '-' ? balance.negate() : balance;
        a.overdraftLimit = new BigDecimal(f[1]).movePointLeft(2);
        a.creditRate = new BigDecimal(f[2]).movePointLeft(5);
        a.overdraftRate = new BigDecimal(f[3]).movePointLeft(5);
        a.accruedCredit = new BigDecimal(f[4]).movePointLeft(6);
        a.accruedDebit = new BigDecimal(f[5]).movePointLeft(6);
        a.statementOpening = a.balance;
        a.lastActivity = c.substring(71, 79).stripTrailing();
        return a;
    }

    static TreeMap<String, Account> loadAccounts(List<String> cards, Result res) {
        TreeMap<String, Account> out = new TreeMap<>(Text.COLLATION);
        String prev = null;
        for (String c : cards.stream().sorted(Comparator.comparing((String x) -> x.substring(0, 10), Text.COLLATION)).toList()) {
            String no = c.substring(0, 10);
            Account a = loadAccount(c);
            if (prev != null && Text.COLLATION.compare(no, prev) <= 0) error(res, "BKLOAD ACCOUNT OUT OF SEQUENCE " + no);
            else if (a == null) error(res, "BKLOAD ACCOUNT NOT NUMERIC " + no);
            else out.put(no, a);
            prev = no;
        }
        return out;
    }

    static TreeMap<String, Customer> loadCustomers(List<String> cards, Result res) {
        TreeMap<String, Customer> out = new TreeMap<>(Text.COLLATION);
        Comparator<String> order = Comparator.comparing((String x) -> x.substring(1, 9), Text.COLLATION)
                .thenComparing(x -> x.substring(0, 1), Text.COLLATION).thenComparing(x -> x.substring(9, 10), Text.COLLATION);
        Customer current = null;
        String prev = null;
        for (String c : cards.stream().sorted(order).toList()) {
            String id = c.substring(1, 9);
            char line = c.charAt(9);
            if (c.charAt(0) == '1') {
                if (prev != null && Text.COLLATION.compare(id, prev) <= 0) error(res, "BKLOAD CUSTOMER OUT OF SEQUENCE " + id);
                current = new Customer();
                current.id = id;
                current.status = c.substring(9, 10);
                current.name = c.substring(10, 40).stripTrailing();
                out.put(id, current);
                prev = id;
            } else if (c.charAt(0) == '2' && id.equals(prev) && line >= '1' && line <= '3') {
                current.address[line - '1'] = c.substring(10, 40).stripTrailing();
            } else {
                error(res, "BKLOAD BAD CUSTOMER CARD " + c.substring(0, 9));
            }
        }
        return out;
    }

    private static void error(Result res, String message) {
        res.log.add(message);
        res.rc = 12;
    }

    static Result loadMasters(Args a) {
        Result res = new Result();
        Jobs.recordCheck(a, res, "RELOAD", c -> c.withReconciled(""));   // new masters were never reconciled
        if (res.rc != 0) {
            res.notExecuted.addAll(List.of("SRTACC", "SRTCUS", "LOAD", "DEFINE", "DUMP"));
            return res;
        }
        TreeMap<String, Account> accounts = loadAccounts(a.cards("ACCOUNTS"), res);
        TreeMap<String, Customer> customers = loadCustomers(a.cards("CUSTOMERS"), res);
        if (res.rc != 0) {
            res.notExecuted.addAll(List.of("DEFINE", "DUMP"));
            return res;
        }
        a.store().saveAccounts(accounts);
        a.store().saveCustomers(customers);
        res.lines.addAll(Listings.dumpLines(a.store()));
        return res;
    }
}
