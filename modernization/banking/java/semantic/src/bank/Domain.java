package bank;

import java.math.BigDecimal;
import java.util.List;

/** Banking entities (docs/banking/REQUIREMENTS.md section 1) and the 80-column input cards (section 3). */
public final class Domain {
    private Domain() {}

    public static final class Account {
        String no, customer, type, status, lastActivity, feeDate = "";
        BigDecimal balance, overdraftLimit, creditRate, overdraftRate, accruedCredit, accruedDebit, statementOpening;

        boolean active() {
            return status.equals("A");
        }
    }

    public static final class Customer {
        String id, status = "", name;
        String[] address = {"", "", ""};
    }

    /** One input card with its input sequence number, duplicate mark and reject reason. */
    public static final class Transaction {
        final String card;
        final int seq;
        boolean duplicate;
        String reason = "";

        Transaction(String card, int seq) {
            this.card = card;
            this.seq = seq;
        }

        String id() { return card.substring(0, 12); }
        String date() { return card.substring(12, 20); }
        String type() { return card.substring(20, 23); }
        String account() { return card.substring(23, 33); }
        String toAccount() { return card.substring(33, 43); }
        String amountText() { return card.substring(43, 54); }
        String channel() { return card.substring(54, 56); }
        String narrative() { return card.substring(56, 80); }

        BigDecimal amount() {
            return Text.numeric(amountText()) ? new BigDecimal(amountText()).movePointLeft(2) : BigDecimal.ZERO;
        }
    }

    /** One posted movement (history record). */
    public record Entry(String date, String account, int seq, String type, BigDecimal amount, BigDecimal balance,
                        String tranId, String narrative, String leg) {
        static final int INTEREST_SEQ = 999999;

        boolean interest() {
            return seq == INTEREST_SEQ;
        }
    }

    /** Control totals a job leaves for reconciliation. */
    public record Control(String job, String date, List<Integer> counts, List<BigDecimal> amounts, BigDecimal remainder) {
        static final Control EMPTY = new Control("", "", List.of(0, 0, 0, 0), List.of(BigDecimal.ZERO, BigDecimal.ZERO),
                BigDecimal.ZERO);
    }

    /** Operations state: last completed business date and the day in progress (blank: none) with its stage (BR-O05) and the
     * marks of its checks (BR-O06): reconciled Y, statements S (started) or Y (passed), exceptions Y. */
    public record SysCtl(String last, String open, String stage, String reconciled, String statements, String exceptions) {
        SysCtl(String last, String open, String stage) {
            this(last, open, stage, "", "", "");
        }

        /** The day in progress at a new stage; its checks are forgotten. */
        SysCtl at(String newStage) {
            return new SysCtl(last, open, newStage);
        }

        SysCtl withReconciled(String mark) {
            return new SysCtl(last, open, stage, mark, statements, exceptions);
        }

        SysCtl withStatements(String mark) {
            return new SysCtl(last, open, stage, reconciled, mark, exceptions);
        }

        SysCtl withExceptions(String mark) {
            return new SysCtl(last, open, stage, reconciled, statements, mark);
        }
    }
}
