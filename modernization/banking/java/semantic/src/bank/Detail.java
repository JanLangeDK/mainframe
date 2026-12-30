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
import java.util.stream.Collectors;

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

    /** A movement that should exist; type REJ = rejected by posting, ERR = a reject that is no valid transaction. */
    record Expected(String account, Place place, String type, BigDecimal amount, String tranId, String reason) {
        Expected(String account, Place place, String type, BigDecimal amount, String tranId) {
            this(account, place, type, amount, tranId, "");
        }

        boolean reject() {
            return type.equals("REJ") || type.equals("ERR");
        }
    }

    record AccountError(String account, BigDecimal expected, BigDecimal found) {}

    /** Kind: MISSING, EXTRA, DIFFERS or REJECT. */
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

    /** The movements of a posted transaction, without the fee. */
    private static List<Expected> legs(Transaction t) {
        Place first = new Place(t.seq, "1");
        BigDecimal debit = t.amount().negate();
        return switch (t.type()) {
            case "DEP" -> List.of(new Expected(t.account(), first, "DEP", t.amount(), t.id()));
            case "WDL" -> List.of(new Expected(t.account(), first, "WDL", debit, t.id()));
            default -> List.of(new Expected(t.account(), first, "XFO", debit, t.id()),
                    new Expected(t.toAccount(), new Place(t.seq, "2"), "XFI", t.amount(), t.id()));
        };
    }

    /** A reject belongs to a valid transaction when sequence and card are equal. */
    private record Key(int seq, String card) {
        static Key of(Transaction t) {
            return new Key(t.seq, t.card);
        }
    }

    private static Set<Key> keys(List<Transaction> l) {
        return l.stream().map(Key::of).collect(Collectors.toSet());
    }

    /** Every valid transaction is either rejected or has its legs. Rejects come first. */
    private static List<Expected> movements(List<Transaction> valid, List<Transaction> rejects) {
        Set<Key> validKeys = keys(valid), rejectedKeys = keys(rejects);
        List<Expected> out = new ArrayList<>();
        for (Transaction t : rejects) {
            String type = validKeys.contains(Key.of(t)) ? "REJ" : "ERR";
            out.add(new Expected(t.account(), new Place(t.seq, "1"), type, t.amount().negate(), t.id(), t.reason));
        }
        for (Transaction t : valid) if (!rejectedKeys.contains(Key.of(t))) out.addAll(legs(t));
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
        for (Expected w : wanted) if (!w.type().equals("REJ") || !w.reason().equals("P01")) found.add("MISSING", w);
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
            boolean funds = want.reason().equals("P03") && want.amount().negate().compareTo(Rules.available(account)) <= 0;
            if (want.type().equals("ERR") || funds) found.add("REJECT", want);
        }

        private void apply(Expected want) {
            BigDecimal old = account.balance;
            match(want);
            BigDecimal fee = want.amount().signum() < 0 ? Rules.overdraftFee(account, old, date) : BigDecimal.ZERO;
            if (fee.signum() == 0) return;
            account.feeDate = date;
            match(new Expected(want.account(), new Place(want.place().seq(), "3"), "FEE", fee.negate(), want.tranId()));
        }

        /** BR-I01..I03: the accruals, and at month end the two movements. */
        private void interest() {
            BigDecimal old = account.balance;
            Rules.Interest i = Rules.applyInterest(account, Rules.businessDate(date).monthEnd());
            account.balance = old;
            if (i.credit().signum() != 0) match(interestMovement("1", "INT", i.credit()));
            if (i.debit().signum() != 0) match(interestMovement("2", "ODI", i.debit().negate()));
        }

        private Expected interestMovement(String leg, String type, BigDecimal amount) {
            return new Expected(account.no, new Place(Entry.INTEREST_SEQ, leg), type, amount, "INTEREST");
        }

        /** Applies the movement and finds it in the history; what stands before it there does not belong. */
        private void match(Expected want) {
            account.balance = account.balance.add(want.amount());
            while (!history.isEmpty() && Place.of(history.peek()).compareTo(want.place()) < 0) found.extra(history.poll());
            if (history.isEmpty() || !Place.of(history.peek()).equals(want.place())) found.add("MISSING", want);
            else if (!same(history.poll(), want)) found.add("DIFFERS", want);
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
