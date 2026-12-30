package bank;

import bank.Domain.Account;
import bank.Domain.SysCtl;
import bank.Domain.Transaction;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Business rules as pure functions (BR-xxx ids from docs/banking/REQUIREMENTS.md). */
public final class Rules {
    static final BigDecimal FEE = new BigDecimal("25.00");
    static final BigDecimal MAX_AMOUNT = new BigDecimal("50000.00");
    static final BigDecimal MAX_ATM_WITHDRAWAL = new BigDecimal("1000.00");
    private static final Set<String> TYPES = Set.of("DEP", "WDL", "XFR");
    private static final Set<String> CHANNELS = Set.of("BR", "AT", "ON");
    private static final int[] DAYS = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    static final Map<String, String> REASON_TEXT = Map.ofEntries(
            Map.entry("V01", "TRANSACTION ID BLANK"), Map.entry("V02", "WRONG OR INVALID DATE"),
            Map.entry("V03", "INVALID TYPE"), Map.entry("V04", "INVALID ACCOUNT"),
            Map.entry("V05", "INVALID TO-ACCOUNT"), Map.entry("V06", "INVALID AMOUNT"),
            Map.entry("V07", "INVALID CHANNEL OR LIMIT"), Map.entry("V08", "DUPLICATE TRANSACTION ID"),
            Map.entry("P01", "ACCOUNT NOT FOUND"), Map.entry("P02", "ACCOUNT NOT ACTIVE"),
            Map.entry("P03", "INSUFFICIENT FUNDS"));

    private Rules() {}

    record BusinessDate(boolean valid, boolean monthEnd) {}

    static boolean leap(int y) {
        return y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
    }

    /** Validity and month end of a business date YYYYMMDD; year 0000 follows the Gregorian rule. */
    static BusinessDate businessDate(String date) {
        if (date.length() != 8 || !Text.numeric(date)) return new BusinessDate(false, false);
        int year = Integer.parseInt(date.substring(0, 4));
        int month = Integer.parseInt(date.substring(4, 6));
        int day = Integer.parseInt(date.substring(6));
        if (month < 1 || month > 12 || day < 1) return new BusinessDate(false, false);
        int last = month == 2 && leap(year) ? 29 : DAYS[month - 1];
        return new BusinessDate(day <= last, day == last);
    }

    static final String NO_SYSCTL = "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND";

    /** BR-O06: interest done, reconciled, exceptions printed and, at month end, statements passed. */
    private static boolean dayComplete(String date, SysCtl ctl) {
        return ctl.stage().equals("INTDONE") && ctl.reconciled().equals("Y") && ctl.exceptions().equals("Y")
                && (!businessDate(date).monthEnd() || ctl.statements().equals("Y"));
    }

    /** BR-O07: month YYYYMM of the next day: that of the last completed date or, after its end, the next one. */
    private static String monthDue(String last) {
        int year = Integer.parseInt(last.substring(0, 4));
        int month = Integer.parseInt(last.substring(4, 6));
        if (businessDate(last).monthEnd()) month++;
        return month > 12 ? "%04d01".formatted(year + 1) : "%04d%02d".formatted(year, month);
    }

    /** BR-O02..O07 guards: empty when allowed, else the reason. */
    static String operationsRefusal(String function, String date, SysCtl ctl) {
        if (ctl.last().isBlank()) return NO_SYSCTL;
        if (function.equals("VALIDATE") || function.equals("BACKUP")) {
            if (!ctl.open().isBlank()) return "A DAY IS IN PROGRESS: RESTART OR COMMIT IT";
            if (Text.COLLATION.compare(date, ctl.last()) <= 0) return "NOT AFTER LAST COMPLETED DATE";
            return ctl.last().equals("00000000") || date.startsWith(monthDue(ctl.last())) ? ""
                    : "A MONTH END WOULD BE SKIPPED: SEE BR-O07";
        }
        if (function.equals("RELOAD")) return "";
        if (ctl.open().isBlank() || !ctl.open().equals(date)) return "DATE IS NOT THE DAY IN PROGRESS";
        return switch (function) {
            case "RESTART" -> "";
            case "POST", "INTEREST" -> {
                String needed = function.equals("POST") ? "OPENED" : "POSTED";
                yield ctl.stage().equals(needed) ? "" : "OUT OF ORDER OR ALREADY RUN: SEE BR-O05";
            }
            case "COMMIT" -> dayComplete(date, ctl) ? "" : "DAY IS NOT COMPLETE: SEE BR-O06";
            case "STATEMNT" -> businessDate(date).monthEnd() && ctl.stage().equals("INTDONE") && ctl.statements().isBlank()
                    ? "" : "NOT MONTH END, EARLY OR ALREADY RUN: BR-O06";
            case "RECON", "RECONOK", "EXCEPTOK" -> ctl.stage().equals("INTDONE") ? "" : "INTEREST NOT DONE";
            default -> "UNKNOWN FUNCTION";
        };
    }

    private static boolean accountNo(String s) {
        return Text.numeric(s) && s.chars().anyMatch(c -> c != '0');
    }

    /** BR-V01..V07: the first failing rule's reason code, empty when valid. */
    static String validationReason(Transaction t, String date) {
        if (t.id().isBlank()) return "V01";
        if (!Text.numeric(t.date()) || !t.date().equals(date)) return "V02";
        if (!TYPES.contains(t.type())) return "V03";
        if (!accountNo(t.account())) return "V04";
        boolean toOk = t.type().equals("XFR") ? accountNo(t.toAccount()) && !t.toAccount().equals(t.account())
                : t.toAccount().isBlank();
        if (!toOk) return "V05";
        if (!Text.numeric(t.amountText()) || t.amount().signum() == 0 || t.amount().compareTo(MAX_AMOUNT) > 0) return "V06";
        boolean atmLimit = t.channel().equals("AT") && t.type().equals("WDL") && t.amount().compareTo(MAX_ATM_WITHDRAWAL) > 0;
        if (!CHANNELS.contains(t.channel()) || atmLimit) return "V07";
        return "";
    }

    /** BR-V08: every later occurrence of a transaction id is a duplicate. */
    static void markDuplicates(List<Transaction> transactions) {
        Set<String> seen = new HashSet<>();
        for (Transaction t : transactions) t.duplicate = !seen.add(t.id());
    }

    /** BR-P03: funds a debit may use; savings accounts have no overdraft limit. */
    static BigDecimal available(Account a) {
        return a.type.equals("S") ? a.balance : a.balance.add(a.overdraftLimit);
    }

    /** BR-P01..P04: both accounts of a transfer are checked before either is updated. */
    static String postingReason(Transaction t, Account main, Account to) {
        boolean transfer = t.type().equals("XFR");
        if (main == null || (transfer && to == null)) return "P01";
        if (!main.active() || (transfer && !to.active())) return "P02";
        if (t.type().equals("DEP")) return "";
        return t.amount().compareTo(available(main)) > 0 ? "P03" : "";
    }

    /** BR-P05: a debit taking a current account from >= 0 to < 0 costs 25.00, once per day. */
    static BigDecimal overdraftFee(Account a, BigDecimal oldBalance, String date) {
        boolean crossed = oldBalance.signum() >= 0 && a.balance.signum() < 0;
        return a.type.equals("C") && crossed && !a.feeDate.equals(date) ? FEE : BigDecimal.ZERO;
    }

    /** R1: amount x rate / 365, rounded half up to 6 decimals (exact quotient). */
    static BigDecimal dailyAccrual(BigDecimal amount, BigDecimal rate) {
        return amount.multiply(rate).divide(BigDecimal.valueOf(365), 6, RoundingMode.HALF_UP);
    }

    /** R2: round half up to the cent. */
    static BigDecimal cents(BigDecimal v) {
        return v.setScale(2, RoundingMode.HALF_UP);
    }

    record Interest(BigDecimal credit, BigDecimal debit, BigDecimal remainder, boolean accrued) {}

    /** BR-I01..I03 on one account. */
    static Interest applyInterest(Account a, boolean monthEnd) {
        BigDecimal zero = BigDecimal.ZERO;
        if (!a.active()) return new Interest(zero, zero, zero, false);
        boolean accrued = false;
        if (a.type.equals("S") && a.balance.signum() > 0) {
            a.accruedCredit = a.accruedCredit.add(dailyAccrual(a.balance, a.creditRate));
            accrued = true;
        }
        if (a.type.equals("C") && a.balance.signum() < 0) {
            a.accruedDebit = a.accruedDebit.add(dailyAccrual(a.balance.negate(), a.overdraftRate));
            accrued = true;
        }
        if (!monthEnd) return new Interest(zero, zero, zero, accrued);
        BigDecimal credit = cents(a.accruedCredit), debit = cents(a.accruedDebit);
        BigDecimal remainder = a.accruedCredit.subtract(credit).add(a.accruedDebit).subtract(debit);
        a.balance = a.balance.add(credit).subtract(debit);
        a.accruedCredit = zero;
        a.accruedDebit = zero;
        return new Interest(credit, debit, remainder, accrued);
    }
}
