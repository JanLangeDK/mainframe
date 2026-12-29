// BKDUMP (masters) and BKHLIST (history).
using System.Text.RegularExpressions;
using static Bank.Report;

namespace Bank;

public static partial class Listings
{
    public static IEnumerable<string> DumpLines(Store store)
    {
        foreach (var a in store.Accounts().Values)
        {
            yield return Line(a.No, " ", a.Customer, " ", a.Type, a.Status, " ", Edit(a.Balance, "+9(11).99"), " ",
                Edit(a.OverdraftLimit, "9(7).99"), " ", Edit(a.CreditRate, ".9(5)"), " ",
                Edit(a.OverdraftRate, ".9(5)"), " ", Text.Pad(a.LastActivity, 8), " ", a.FeeDate);
            yield return Line(a.No, " ACR ", Edit(a.AccruedCredit, "+9(9).9(6)"), " ",
                Edit(a.AccruedDebit, "+9(9).9(6)"), " ", Edit(a.StatementOpening, "+9(11).99"));
        }
        foreach (var c in store.Customers().Values)
        {
            yield return Line(c.Id, " ", c.Status, " ", c.Name);
            foreach (var line in c.Address) yield return Line(c.Id, "   ", line);
        }
    }

    public static Result Dump(JobArgs j) => Result.Of(DumpLines(j.Store));

    [GeneratedRegex(@"^HIST\((0|-\d+)\)$")]
    private static partial Regex Generation();

    public static Result History(JobArgs j)
    {
        string which = j.Sets["HIST"];
        IEnumerable<Entry> entries;
        if (which == "WORK.HIST") entries = j.Store.Entries("hist");
        else
        {
            var gens = j.Store.Generations<Entry>("hist");
            var m = Generation().Match(which);
            entries = m.Success
                ? gens[gens.Count - 1 + int.Parse(m.Groups[1].Value)]
                : Enumerable.Reverse(gens).SelectMany(g => g);
        }
        return Result.Of(entries.Select(e => Line(e.Date, " ", e.Seq.ToString("D6"), " ", e.Leg, " ", e.Account, " ",
            e.Type, " ", Edit(e.Amount, "+9(9).99"), " ", Edit(e.Balance, "+9(11).99"), " ", Text.Pad(e.TranId, 12), " ",
            e.Narrative)));
    }
}
