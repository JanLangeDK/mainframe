// End of day: BKREC reconciliation (BR-R01..R06) and BKEXC exceptions report.
using static Bank.Report;

namespace Bank;

public static class EndOfDay
{
    sealed record Flow(int Count, decimal Credits, decimal Debits)
    {
        public static Flow Of(IEnumerable<Entry> entries)
        {
            var list = entries.ToList();
            return new(list.Count, list.Where(e => e.Amount > 0).Sum(e => e.Amount),
                list.Where(e => e.Amount <= 0).Sum(e => -e.Amount));
        }

        public bool Matches(Control c) => c.Counts[2] == Count && c.Amounts[0] == Credits && c.Amounts[1] == Debits;
    }

    public static Result Reconcile(JobArgs j)
    {
        var s = j.Store;
        var res = new Result();
        Jobs.RecordCheck(j, res, "RECON", c => c with { Reconciled = "" });
        if (res.Rc != 0)
        {
            res.NotExecuted.AddRange(["EXPECT", "EMPTY", "EMPTY2", "SORTEXP", "SORTHIS", "DETAIL", "REC", "DONE"]);
            return res;
        }
        var backup = s.Generations<Account>("acctbk")[^1];
        var masters = s.Accounts();
        decimal before = backup.Sum(a => a.Balance), after = masters.Values.Sum(a => a.Balance);
        var hist = s.Entries("hist");
        var hp = Flow.Of(hist.Where(e => !e.IsInterest));
        var hi = Flow.Of(hist.Where(e => e.IsInterest));
        var val = s.Control("valctl") ?? Control.Empty;
        var post = s.Control("postctl") ?? Control.Empty;
        var intr = s.Control("intctl") ?? Control.Empty;
        (string Label, bool Ok)[] checks =
        [
            ("BR-R01 BALANCES", after == before + hp.Credits + hi.Credits - hp.Debits - hi.Debits),
            ("BR-R02 RECORD COUNTS",
                val.Counts[0] == val.Counts[1] + val.Counts[2] && val.Counts[1] == post.Counts[0] + post.Counts[1]),
            ("BR-R03 CONTROL TOTALS",
                new[] { val, post, intr }.All(c => c.Date == j.Date) && hp.Matches(post) && hi.Matches(intr)),
        ];
        res.Lines.AddRange([Line("BKREC RECONCILE   BUSINESS DATE ", Text.Pad(j.Date, 8)), Money("BALANCES BEFORE", before),
            Money("CREDITS", hp.Credits + hi.Credits), Money("DEBITS", hp.Debits + hi.Debits), Money("BALANCES AFTER", after)]);
        res.Lines.AddRange(checks.Select(c => Check(c.Label, c.Ok)));
        res.Lines.Add(Sub("BR-R04 DISCARDED", intr.Remainder));
        var found = Detail.Check(j, backup, masters, hist);
        res.Lines.AddRange(FindingLines(found));
        if (checks.All(c => c.Ok) && found.Clean) Jobs.RecordCheck(j, res, "RECONOK", c => c with { Reconciled = "Y" });
        else
        {
            res.Rc = 8;
            res.NotExecuted.Add("DONE");
        }
        return res;
    }

    /// <summary>BR-R05 and BR-R06, printed only when they fail: number of errors and the first one.</summary>
    static IEnumerable<string> FindingLines(Findings found)
    {
        List<string> lines = [];
        if (found.Accounts is [var a, ..])
            lines.AddRange([Check("BR-R05 ACCOUNTS", false), Errors("  ACCOUNTS IN ERROR", found.Accounts.Count),
                Line("  FIRST: ACCOUNT ", a.Account,
                    a.Expected == a.Found ? "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" : ""),
                Money("  EXPECTED BALANCE", a.Expected), Money("  BALANCE FOUND", a.Found)]);
        if (found.Movements is [var m, ..])
            lines.AddRange([Check("BR-R06 TRANSACTIONS", false), Errors("  MOVEMENTS IN ERROR", found.Movements.Count),
                Line("  FIRST: ", Text.Pad(m.Kind, 8), " ACCOUNT ", m.Account, " SEQ ", m.Seq.ToString("D6"), " ID ", m.TranId)]);
        return lines;
    }

    public static Result Exceptions(JobArgs j)
    {
        var rejects = j.Store.Transactions("valrej").Concat(j.Store.Transactions("postrej"))
            .OrderBy(t => t.Reason, Text.Collation).ThenBy(t => t.Id, Text.Collation).ThenBy(t => t.Seq).ToList();
        var res = new Result();
        res.Lines.Add(Line("BKEXC EXCEPTIONS  BUSINESS DATE ", Text.Pad(j.Date, 8)));
        foreach (var group in rejects.GroupBy(t => t.Reason))
        {
            string text = Text.Pad(Rules.ReasonText.GetValueOrDefault(group.Key, "UNKNOWN REASON"), 25);
            res.Lines.AddRange(group.Select(t => Line(t.Reason, " ", text, " ", t.Seq.ToString("D6"), " ", t.Card)));
            res.Lines.Add(Line("TOTAL ", group.Key, " ", text, Edit(group.Count(), Count)));
        }
        res.Lines.Add(Line(Text.Pad("TOTAL EXCEPTIONS", 35), Edit(rejects.Count, Count)));
        Jobs.RecordCheck(j, res, "EXCEPTOK", c => c with { Exceptions = "Y" });
        return res;
    }
}
