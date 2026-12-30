// End of day: BKREC reconciliation (BR-R01..R04) and BKEXC exceptions report.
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
            res.NotExecuted.AddRange(["REC", "DONE"]);
            return res;
        }
        decimal before = s.Generations<Account>("acctbk")[^1].Sum(a => a.Balance);
        decimal after = s.Accounts().Values.Sum(a => a.Balance);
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
        res.Lines.AddRange(checks.Select(c => Line(Text.Pad(c.Label, 30), c.Ok ? "PASS" : "FAIL")));
        res.Lines.Add(Sub("BR-R04 DISCARDED", intr.Remainder));
        if (checks.All(c => c.Ok)) Jobs.RecordCheck(j, res, "RECONOK", c => c with { Reconciled = "Y" });
        else
        {
            res.Rc = 8;
            res.NotExecuted.Add("DONE");
        }
        return res;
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
