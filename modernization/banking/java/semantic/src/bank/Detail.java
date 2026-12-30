package bank;

import bank.Domain.Account;
import bank.Domain.Entry;
import bank.Domain.Transaction;
import java.math.BigDecimal;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Function;

/**
 * Detail checks of the reconciliation: every account (BR-R05) and every transaction (BR-R06) by itself. Expected
 * movements come from the validated input and the posting rejects only, never from history or master.
 */
final class Detail {
    private Detail() {}

    /** Position of a movement within its account. */
    record Place(int seq, String leg) implements Comparable<Place> {
        private static final Comparator<Place> ORDER = Comparator.comparingInt(Place::seq).thenComparing(Place::leg);

        static Place of(Entry e) {
            return new Place(e.seq(), e.leg());
        }

        @Override
        public int compareTo(Place o) {
            return ORDER.compare(this, o);
        }
    }

    /** A movement that should exist; type REJ = rejected by posting, ERR = a reject that is no valid transaction. Single:
     * the transaction concerns this account only. */
    record Expected(String account, Place place, String type, BigDecimal amount, String tranId, String reason,
                    boolean single) {
        Expected(String account, Place place, String type, BigDecimal amount, String tranId) {
            this(account, place, type, amount, tranId, "", true);
        }

        boolean reject() {
            return type.equals("REJ") || type.equals("ERR");
        }
    }

    record AccountError(String account, BigDecimal expected, BigDecimal found) {}

    /** Kind: MISSING, EXTRA, DIFFERS, REJECT or RULE. */
    record MovementError(String kind, String account, int seq, String tranId) {}

    static final class Findings {
        final List<AccountError> accounts = new ArrayList<>();
        final List<MovementError> movements = new ArrayList<>();

        boolean clean() {
            return accounts.isEmpty() && movements.isEmpty();
        }

        void add(String kind, Expected want) {
            movements.add(new MovementError(kind, want.account(), want.place().seq(), want.tranId()));
        }

        void extra(Entry e) {
            movements.add(new MovementError("EXTRA", e.account(), e.seq(), e.tranId()));
        }
    }

    private static BigDecimal mainAmount(Transaction t) {
        return t.type().equals("DEP") ? t.amount() : t.amount().negate();
    }

    /** The movements of a posted transaction, without the fee. */
    private static List<Expected> legs(Transaction t) {
        Place first = new Place(t.seq, "1");
        if (!t.type().equals("XFR")) return List.of(new Expected(t.account(), first, t.type(), mainAmount(t), t.id()));
        return List.of(new Expected(t.account(), first, "XFO", mainAmount(t), t.id()),
                new Expected(t.toAccount(), new Place(t.seq, "2"), "XFI", t.amount(), t.id()));
    }

    private static Expected rejected(Transaction t, String type, String leg) {
        return new Expected(t.account(), new Place(t.seq, leg), type, mainAmount(t), t.id(), t.reason, !t.type().equals("XFR"));
    }

    /** A reject that is no valid transaction; leg 0 comes before a movement of the same account. */
    private static Expected stray(Transaction t) {
        return rejected(t, "ERR", "0");
    }

    private static boolean strayBefore(Transaction reject, Transaction valid) {
        return reject.seq < valid.seq || (reject.seq == valid.seq && !reject.card.equals(valid.card));
    }

    /** Merge by sequence, one to one: a valid transaction is either rejected (same card) or has its legs. */
    private static List<Expected> movements(List<Transaction> valid, List<Transaction> rejects) {
        Deque<Transaction> waiting = new ArrayDeque<>(rejects);
        List<Expected> out = new ArrayList<>();
        for (Transaction t : valid) {
            while (!waiting.isEmpty() && strayBefore(waiting.peek(), t)) out.add(stray(waiting.poll()));
            if (!waiting.isEmpty() && waiting.peek().seq == t.seq) out.add(rejected(waiting.poll(), "REJ", "1"));
            else out.addAll(legs(t));
        }
        waiting.forEach(r -> out.add(stray(r)));
        return out;
    }

    /** Account to its records in sequence and leg order. */
    private static <T> Map<String, Deque<T>> byAccount(List<T> records, Function<T, String> account, Function<T, Place> place) {
        Map<String, Deque<T>> groups = new HashMap<>();
        records.stream().sorted(Comparator.comparing(place))
                .forEach(r -> groups.computeIfAbsent(account.apply(r), k -> new ArrayDeque<>()).add(r));
        return groups;
    }

    /** Errors in account, then sequence order. The backup accounts are changed to what they should be. */
    static Findings check(Store s, String date, List<Account> backup, Map<String, Account> masters, List<Entry> hist) {
        Findings found = new Findings();
        Map<String, Account> before = Store.keyed(backup, a -> a.no);
        var wanted = byAccount(movements(s.transactions("valid"), s.transactions("postrej")), Expected::account, Expected::place);
        var history = byAccount(hist, Entry::account, Place::of);
        Set<String> keys = new TreeSet<>(Text.COLLATION);
        for (Map<String, ?> m : List.of(before, masters, wanted, history)) keys.addAll(m.keySet());
        for (String no : keys) {
            Account back = before.get(no), mast = masters.get(no);
            Deque<Expected> steps = wanted.getOrDefault(no, new ArrayDeque<>());
            Deque<Entry> entries = history.getOrDefault(no, new ArrayDeque<>());
            if (back != null && mast != null) {
                new AccountCheck(back, entries, date, found).run(steps, mast);
            } else {
                unknown(no, back, mast, steps, found);
                entries.forEach(found::extra);
            }
        }
        return found;
    }

    /** In only one of backup and master: an error. In neither: only P01 rejects are right. */
    private static void unknown(String no, Account back, Account mast, Deque<Expected> wanted, Findings found) {
        if (back != null || mast != null)
            found.accounts.add(new AccountError(no, back == null ? BigDecimal.ZERO : back.balance,
                    mast == null ? BigDecimal.ZERO : mast.balance));
        for (Expected w : wanted)
            if (!w.type().equals("REJ") || !w.reason().equals("P01")) found.add(w.reject() ? "REJECT" : "MISSING", w);
    }

    /** Follows one account from the backup through its expected movements, fees and interest. */
    private record AccountCheck(Account account, Deque<Entry> history, String date, Findings found) {
        void run(Deque<Expected> wanted, Account master) {
            for (Expected want : wanted) {
                if (want.reject()) checkReject(want);
                else apply(want);
            }
            interest();
            history.forEach(found::extra);
            if (!equal(account.balance, master.balance) || !equal(account.accruedCredit, master.accruedCredit)
                    || !equal(account.accruedDebit, master.accruedDebit))
                found.accounts.add(new AccountError(account.no, account.balance, master.balance));
        }

        private void checkReject(Expected want) {
            if (want.type().equals("ERR") || !reasonHolds(want)) found.add("REJECT", want);
        }

        /** BR-P03; a credit needs no funds. */
        private boolean hasFunds(BigDecimal amount) {
            return amount.signum() >= 0 || amount.negate().compareTo(Rules.available(account)) <= 0;
        }

        /** P01 and P02 of a transfer may concern the other account: not checked. */
        private boolean reasonHolds(Expected want) {
            return switch (want.reason()) {
                case "P01" -> !want.single();
                case "P02" -> !want.single() || !account.active();
                case "P03" -> !hasFunds(want.amount());
                default -> false;
            };
        }

        private void apply(Expected want) {
            BigDecimal old = account.balance;
            match(want, account.active() && hasFunds(want.amount()));
            BigDecimal fee = want.amount().signum() < 0 ? Rules.overdraftFee(account, old, date) : BigDecimal.ZERO;
            if (fee.signum() == 0) return;
            account.feeDate = date;
            match(new Expected(want.account(), new Place(want.place().seq(), "3"), "FEE", fee.negate(), want.tranId()), true);
        }

        /** BR-I01..I03: the accruals, and at month end the two movements. */
        private void interest() {
            BigDecimal old = account.balance;
            Rules.Interest i = Rules.applyInterest(account, Rules.businessDate(date).monthEnd());
            account.balance = old;
            if (i.credit().signum() != 0) match(interestMovement("1", "INT", i.credit()), true);
            if (i.debit().signum() != 0) match(interestMovement("2", "ODI", i.debit().negate()), true);
        }

        private Expected interestMovement(String leg, String type, BigDecimal amount) {
            return new Expected(account.no, new Place(Entry.INTEREST_SEQ, leg), type, amount, "INTEREST");
        }

        /** Applies the movement and finds it in the history; what stands before it there does not belong. Not
         * allowed: it was posted against BR-P02 or BR-P03. */
        private void match(Expected want, boolean allowed) {
            account.balance = account.balance.add(want.amount());
            while (!history.isEmpty() && Place.of(history.peek()).compareTo(want.place()) < 0) found.extra(history.poll());
            if (history.isEmpty() || !Place.of(history.peek()).equals(want.place())) found.add("MISSING", want);
            else if (!same(history.poll(), want)) found.add("DIFFERS", want);
            else if (!allowed) found.add("RULE", want);
        }

        private boolean same(Entry e, Expected want) {
            return e.date().equals(date) && e.type().equals(want.type()) && equal(e.amount(), want.amount())
                    && e.tranId().equals(want.tranId()) && equal(e.balance(), account.balance);
        }

        private static boolean equal(BigDecimal a, BigDecimal b) {
            return a.compareTo(b) == 0;
        }
    }
}
