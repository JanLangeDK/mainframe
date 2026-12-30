// Month end: BKSTM account statements (BR-S01) with the closing balance check (BR-S02).
using static Bank.Report;

namespace Bank;

/// <summary>One account in one month; the balance of every movement is the running balance of the statement.</summary>
public sealed record AccountStatement(string Month, string Account, string Customer, string Name, string[] Address, decimal Opening,
    List<Entry> Movements, decimal Closing);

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

    static AccountStatement Statement(Account a, Customer? customer, IEnumerable<Entry> entries, string month)
    {
        var c = customer ?? new Customer { Id = a.Customer, Name = "*** CUSTOMER NOT FOUND" };
        decimal running = a.StatementOpening;
        var movements = entries.Select(e => e with { Balance = running += e.Amount }).ToList();
        return new(month, a.No, a.Customer, c.Name, c.Address, a.StatementOpening, movements, running);
    }

    /// <summary>BR-S01: the statements of a month, for accounts with movements or a balance. Reads only.</summary>
    public static List<AccountStatement> Build(Store s, string month)
    {
        var customers = s.Customers();
        var history = MonthHistory(s, month);
        return s.Accounts().Values.Where(a => history[a.No].Any() || a.Balance != 0)
            .Select(a => Statement(a, customers.GetValueOrDefault(a.Customer), history[a.No], month)).ToList();
    }

    static IEnumerable<string> StatementLines(AccountStatement s) =>
    [
        Line("STATEMENT ACCOUNT ", s.Account, " CUSTOMER ", s.Customer),
        .. s.Address.Prepend(s.Name).Select(x => Line("    ", Text.Pad(x, 30))),
        Line(Text.Pad("OPENING BALANCE", 74), Edit(s.Opening, Balance)),
        .. s.Movements.Select(e => Line(e.Date, " ", e.Seq.ToString("D6"), " ", e.Type, " ", Text.Pad(e.TranId, 12), " ",
            Text.Pad(e.Narrative, 24), " ", Edit(e.Amount, "-ZZZ,ZZZ,ZZ9.99"), " ", Edit(e.Balance, Balance))),
        Line(Text.Pad("CLOSING BALANCE", 74), Edit(s.Closing, Balance)),
    ];

    public static Result Run(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Jobs.Refusal(j, "STATEMNT", ctl, "INITW", "SORT", "STM", "DONE") is { } refused) return refused;
        j.Store.Write("sysctl", ctl with { Statements = "S" });
        string month = j.Date[..6];
        var accounts = j.Store.Accounts();
        var statements = Build(j.Store, month);
        var res = new Result();
        res.Lines.Add(Line("BKSTM STATEMENTS  PERIOD ", month));
        bool ok = true;
        foreach (var s in statements)
        {
            var a = accounts[s.Account];
            res.Lines.AddRange(StatementLines(s));
            if (s.Closing != a.Balance)
            {
                ok = false;
                res.Lines.Add(Line("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", Edit(a.Balance, Balance)));
            }
            res.Lines.Add("");
            a.StatementOpening = s.Closing;
        }
        j.Store.SaveAccounts(accounts);
        res.Lines.AddRange([Counted("STATEMENTS", statements.Count), Line(Text.Pad("BR-S02 CLOSING = MASTER", 30), ok ? "PASS" : "FAIL")]);
        if (ok) j.Store.Write("sysctl", ctl with { Statements = "Y" });
        else
        {
            res.Rc = 8;
            res.NotExecuted.Add("DONE");
        }
        return res;
    }
}
