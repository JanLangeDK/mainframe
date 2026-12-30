// Month end: BKSTM account statements (BR-S01) with the closing balance check (BR-S02).
using static Bank.Report;

namespace Bank;

public static class Statements
{
    const string Balance = "-Z,ZZZ,ZZZ,ZZ9.99";

    /// <summary>Every history generation plus WORK.HIST, for one month: account -> entries in statement order.</summary>
    static ILookup<string, Entry> MonthHistory(Store s, string month) =>
        s.Generations<Entry>("hist").SelectMany(g => g).Concat(s.Entries("hist"))
            .Where(e => e.Date[..6] == month)
            .OrderBy(e => e.Account, Text.Collation).ThenBy(e => e.Date, Text.Collation)
            .ThenBy(e => e.Seq).ThenBy(e => e.Leg, Text.Collation)
            .ToLookup(e => e.Account);

    static decimal Statement(Account a, Customer? customer, IEnumerable<Entry> entries, List<string> lines)
    {
        var c = customer ?? new Customer { Id = a.Customer, Name = "*** CUSTOMER NOT FOUND" };
        decimal running = a.StatementOpening;
        lines.Add(Line("STATEMENT ACCOUNT ", a.No, " CUSTOMER ", a.Customer));
        lines.AddRange(c.Address.Prepend(c.Name).Select(x => Line("    ", Text.Pad(x, 30))));
        lines.Add(Line(Text.Pad("OPENING BALANCE", 74), Edit(running, Balance)));
        foreach (var e in entries)
        {
            running += e.Amount;
            lines.Add(Line(e.Date, " ", e.Seq.ToString("D6"), " ", e.Type, " ", Text.Pad(e.TranId, 12), " ",
                Text.Pad(e.Narrative, 24), " ", Edit(e.Amount, "-ZZZ,ZZZ,ZZ9.99"), " ", Edit(running, Balance)));
        }
        lines.Add(Line(Text.Pad("CLOSING BALANCE", 74), Edit(running, Balance)));
        return running;
    }

    public static Result Run(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Jobs.Refusal(j, "STATEMNT", ctl, "INITW", "SORT", "STM", "DONE") is { } refused) return refused;
        j.Store.Write("sysctl", ctl with { Statements = "S" });
        string month = j.Date[..6];
        var accounts = j.Store.Accounts();
        var customers = j.Store.Customers();
        var history = MonthHistory(j.Store, month);
        var res = new Result();
        res.Lines.Add(Line("BKSTM STATEMENTS  PERIOD ", month));
        int count = 0;
        bool ok = true;
        foreach (var a in accounts.Values)
        {
            var entries = history[a.No];
            if (!entries.Any() && a.Balance == 0) continue;
            count++;
            decimal closing = Statement(a, customers.GetValueOrDefault(a.Customer), entries, res.Lines);
            if (closing != a.Balance)
            {
                ok = false;
                res.Lines.Add(Line("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", Edit(a.Balance, Balance)));
            }
            res.Lines.Add("");
            a.StatementOpening = closing;
        }
        j.Store.SaveAccounts(accounts);
        res.Lines.AddRange([Counted("STATEMENTS", count), Line(Text.Pad("BR-S02 CLOSING = MASTER", 30), ok ? "PASS" : "FAIL")]);
        if (ok) j.Store.Write("sysctl", ctl with { Statements = "Y" });
        else
        {
            res.Rc = 8;
            res.NotExecuted.Add("DONE");
        }
        return res;
    }
}
