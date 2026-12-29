package bank;

import static bank.Report.edit;
import static bank.Report.line;

import bank.Domain.Account;
import bank.Domain.Customer;
import bank.Domain.Entry;
import bank.Jobs.Args;
import bank.Jobs.Result;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** BKDUMP (masters) and BKHLIST (history). */
final class Listings {
    private static final Pattern GENERATION = Pattern.compile("HIST\\((0|-\\d+)\\)");

    private Listings() {}

    static List<String> dumpLines(Store s) {
        List<String> out = new ArrayList<>();
        for (Account a : s.accounts().values()) {
            out.add(line(a.no, " ", a.customer, " ", a.type, a.status, " ", edit(a.balance, "+9(11).99"), " ",
                    edit(a.overdraftLimit, "9(7).99"), " ", edit(a.creditRate, ".9(5)"), " ", edit(a.overdraftRate, ".9(5)"), " ",
                    Text.pad(a.lastActivity, 8), " ", a.feeDate));
            out.add(line(a.no, " ACR ", edit(a.accruedCredit, "+9(9).9(6)"), " ", edit(a.accruedDebit, "+9(9).9(6)"), " ",
                    edit(a.statementOpening, "+9(11).99")));
        }
        for (Customer c : s.customers().values()) {
            out.add(line(c.id, " ", c.status, " ", c.name));
            for (String addr : c.address) out.add(line(c.id, "   ", addr));
        }
        return out;
    }

    static Result dump(Args a) {
        Result res = new Result();
        res.lines.addAll(dumpLines(a.store()));
        return res;
    }

    static Result history(Args a) {
        String which = a.sets().get("HIST");
        List<Entry> entries;
        if (which.equals("WORK.HIST")) {
            entries = a.store().entries("hist");
        } else {
            List<List<Entry>> gens = a.store().generations("hist", Store::entry);
            Matcher m = GENERATION.matcher(which);
            entries = m.matches() ? gens.get(gens.size() - 1 + Integer.parseInt(m.group(1)))
                    : gens.reversed().stream().flatMap(List::stream).toList();
        }
        Result res = new Result();
        for (Entry e : entries) {
            res.lines.add(line(e.date(), " ", Jobs.seq(e.seq()), " ", e.leg(), " ", e.account(), " ", e.type(), " ",
                    edit(e.amount(), "+9(9).99"), " ", edit(e.balance(), "+9(11).99"), " ", Text.pad(e.tranId(), 12), " ",
                    e.narrative()));
        }
        return res;
    }
}
