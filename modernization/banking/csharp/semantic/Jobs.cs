// The batch jobs: same inputs, datasets, reports and return codes as the legacy JCL jobs (CONTRACT.md).
using System.Text.RegularExpressions;
using static Bank.Report;

namespace Bank;

public sealed class Abend(string code) : Exception(code);

public sealed class Result
{
    public int Rc { get; set; }
    public List<string> Lines { get; } = [];
    public List<string> Abends { get; } = [];
    public List<string> NotExecuted { get; } = [];
    public List<string> Log { get; } = [];

    public static Result Of(IEnumerable<string> lines)
    {
        var res = new Result();
        res.Lines.AddRange(lines);
        return res;
    }
}

public sealed record JobArgs(Store Store, string Date, Dictionary<string, string> Sets, Dictionary<string, List<string>> Files)
{
    public List<string> Cards(string name) => Files.GetValueOrDefault(name, []).Select(Text.Card).ToList();
}

public static partial class Jobs
{
    public static readonly Dictionary<string, Func<JobArgs, Result>> All = new()
    {
        ["BKINIT"] = Setup.Init, ["BKLOADM"] = Setup.LoadMasters, ["BKVAL"] = Validate, ["BKBKUP"] = Backup,
        ["BKPOST"] = Post, ["BKINT"] = Interest, ["BKREC"] = EndOfDay.Reconcile, ["BKSTM"] = Statements.Run,
        ["BKEXC"] = EndOfDay.Exceptions, ["BKCOMIT"] = Commit, ["BKREST"] = Restart, ["BKDUMP"] = Listings.Dump,
        ["BKHLIST"] = Listings.History, ["BKFIXV"] = Setup.ReplaceValid,
    };

    /// <summary>BKCTL guard: the refused result (RC 16, skipped steps), null when the function is allowed.</summary>
    public static Result? Refusal(JobArgs j, string function, SysCtl ctl, params string[] skipped)
    {
        string reason = Rules.OperationsRefusal(function, j.Date, ctl);
        return reason == "" ? null : Refused(j, function, ctl, reason, skipped);
    }

    static Result Refused(JobArgs j, string function, SysCtl ctl, string reason, params string[] skipped)
    {
        var res = new Result { Rc = 16 };
        res.Log.Add($"BKCTL {function} {j.Date} REFUSED: {reason}");
        res.Log.Add($"BKCTL LAST COMPLETED {ctl.Last} IN PROGRESS {ctl.Open} {ctl.Stage}");
        res.NotExecuted.AddRange(skipped);
        return res;
    }

    /// <summary>Records a report's mark (BR-O06); outside the day in progress after interest it is only logged.</summary>
    public static void RecordCheck(JobArgs j, Result res, string function, Func<SysCtl, SysCtl> mark)
    {
        var ctl = j.Store.SysCtl();
        string reason = Rules.OperationsRefusal(function, j.Date, ctl);
        if (reason == Rules.NoSysCtl)
        {
            res.Rc = 16;
            res.Log.AddRange(Refused(j, function, ctl, reason).Log);
        }
        else if (reason != "") res.Log.Add($"BKCTL {function} {j.Date} NOT RECORDED: {reason}");
        else j.Store.Write("sysctl", mark(ctl));
    }

    static Result Validate(JobArgs j)
    {
        var res = new Result();
        var ctl = j.Store.SysCtl();
        string reason = Rules.BusinessDate(j.Date).Valid
            ? Rules.OperationsRefusal("VALIDATE", j.Date, ctl)
            : "INVALID BUSINESS DATE";
        if (reason != "")
        {
            res.Rc = 16;
            res.Lines.Add(Line("BKVAL REFUSED: ", reason));
            res.Lines.Add(Line("DATE ", Text.Pad(j.Date, 8), " LAST COMPLETED ", Text.Pad(ctl.Last, 8), " IN PROGRESS ",
                Text.Pad(ctl.Open, 8)));
            return res;
        }
        var trans = j.Cards("TRANSACTIONS").Select((c, i) => new Transaction { Card = c, Seq = i + 1 }).ToList();
        Rules.MarkDuplicates(trans);
        foreach (var t in trans)
        {
            string code = Rules.ValidationReason(t, j.Date);
            t.Reason = code == "" && t.Duplicate ? "V08" : code;
        }
        var valid = trans.Where(t => t.Reason == "").ToList();
        var rejects = trans.Where(t => t.Reason != "").ToList();
        decimal amount = valid.Sum(t => t.Amount);
        j.Store.Write("valid", valid);
        j.Store.Write("valrej", rejects);
        j.Store.Write("valctl", new Control("BKVAL", j.Date, [trans.Count, valid.Count, rejects.Count, 0], [amount, 0m]));
        res.Lines.AddRange([Line("BKVAL VALIDATION  BUSINESS DATE ", Text.Pad(j.Date, 8)),
            Counted("RECORDS READ", trans.Count), Counted("VALID", valid.Count), Counted("REJECTED", rejects.Count),
            Money("VALID AMOUNT", amount)]);
        return res;
    }

    static Result Backup(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Refusal(j, "BACKUP", ctl, "BACKUP", "OPEN") is { } refused) return refused;
        if (j.Store.Control("valctl")?.Date != j.Date)
            return Refused(j, "BACKUP", ctl, "LAST GOOD VALIDATION IS NOT OF THIS DATE", "BACKUP", "OPEN");
        j.Store.AddGeneration("acctbk", j.Store.Accounts().Values.ToList());
        j.Store.AddGeneration("custbk", j.Store.Customers().Values.ToList());
        j.Store.Write("sysctl", (ctl with { Open = j.Date }).At("OPENED"));
        var res = new Result();
        res.Log.Add($"BKCTL OPEN {j.Date} OK");
        return res;
    }

    [GeneratedRegex(@"^\(TRK,\((\d+),(\d+)\)\)$")]
    private static partial Regex Space();

    /// <summary>Records a history dataset holds for SPACE=(TRK,(p,s)): 15 secondary extents, 190 records a track.</summary>
    static int HistoryCapacity(string space)
    {
        var m = Space().Match(space);
        return (int.Parse(m.Groups[1].Value) + 15 * int.Parse(m.Groups[2].Value)) * 190;
    }

    static Result Post(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Refusal(j, "POST", ctl, "CLEAN", "POST", "DONE") is { } refused) return refused;
        j.Store.Write("sysctl", ctl.At("POSTING"));
        var res = new Result();
        j.Store.Delete("hist", "postrej", "postctl");
        int capacity = HistoryCapacity(j.Sets.GetValueOrDefault("HISTSPC", "(TRK,(30,30))"));
        var p = new Posting(j.Store.Accounts(), j.Date, capacity);
        try
        {
            foreach (var t in j.Store.Transactions("valid")) p.Post(t);
        }
        catch (Abend e)
        {
            res.Abends.Add(e.Message);
            res.NotExecuted.Add("DONE");
        }
        j.Store.Write("hist", p.History);
        j.Store.Write("postrej", p.Rejects);
        if (res.Abends.Count > 0) return res;    // partial work files remain; masters unchanged
        j.Store.SaveAccounts(p.Accounts);
        j.Store.Write("postctl", new Control("BKPOST", j.Date, [p.Posted, p.Rejects.Count, p.History.Count, p.Fees],
            [p.Credits, p.Debits]));
        j.Store.Write("sysctl", ctl.At("POSTED"));
        res.Lines.AddRange([Line("BKPOST POSTING    BUSINESS DATE ", Text.Pad(j.Date, 8)),
            Counted("POSTED", p.Posted), Counted("REJECTED", p.Rejects.Count), Counted("HISTORY RECORDS", p.History.Count),
            Counted("OVERDRAFT FEES", p.Fees), Money("CREDITS", p.Credits), Money("DEBITS", p.Debits)]);
        return res;
    }

    static Result Interest(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Refusal(j, "INTEREST", ctl, "CLEAN", "INT", "DONE") is { } refused) return refused;
        j.Store.Write("sysctl", ctl.At("INTEREST"));
        var res = new Result();
        j.Store.Delete("intctl");
        var (valid, monthEnd) = Rules.BusinessDate(j.Date);
        if (!valid)
        {
            res.Rc = 16;
            res.Lines.Add("BKINT REFUSED: INVALID BUSINESS DATE");
            res.NotExecuted.Add("DONE");
            return res;
        }
        var accounts = j.Store.Accounts();
        var entries = new List<Entry>();
        int accrued = 0;
        decimal credits = 0, debits = 0, remainders = 0;
        foreach (var a in accounts.Values)
        {
            var (credit, debit, remainder, did) = Rules.ApplyInterest(a, monthEnd);
            accrued += did ? 1 : 0;
            credits += credit; debits += debit; remainders += remainder;
            if (credit != 0)
                entries.Add(new Entry(j.Date, a.No, Entry.InterestSeq, "INT", credit, a.Balance + debit, "INTEREST",
                    "CREDIT INTEREST", "1"));
            if (debit != 0)
                entries.Add(new Entry(j.Date, a.No, Entry.InterestSeq, "ODI", -debit, a.Balance, "INTEREST",
                    "OVERDRAFT INTEREST", "2"));
            if (credit != 0 || debit != 0) a.LastActivity = j.Date;
        }
        j.Store.SaveAccounts(accounts);
        j.Store.Write("hist", j.Store.Entries("hist").Concat(entries).ToList());
        j.Store.Write("intctl", new Control("BKINT", j.Date, [accounts.Count, accrued, entries.Count, 0], [credits, debits],
            remainders));
        j.Store.Write("sysctl", ctl.At("INTDONE"));
        res.Lines.AddRange([Line("BKINT INTEREST    BUSINESS DATE ", Text.Pad(j.Date, 8), "  MONTH END ", monthEnd ? "Y" : "N"),
            Counted("ACCOUNTS READ", accounts.Count), Counted("ACCRUED", accrued), Counted("HISTORY RECORDS", entries.Count),
            Money("CREDIT INTEREST", credits), Money("DEBIT INTEREST", debits), Sub("DISCARDED SUB-CENT", remainders)]);
        return res;
    }

    static Result Commit(JobArgs j)
    {
        if (Refusal(j, "COMMIT", j.Store.SysCtl(), "COMMIT") is { } refused) return refused;
        var hist = j.Store.Entries("hist");
        var res = new Result();
        if (hist.Count > HistoryCapacity(j.Sets.GetValueOrDefault("COMTSPC", "(TRK,(30,30))")))
        {
            res.Abends.Add("COMMIT:SD37");
            return res;
        }
        j.Store.AddGeneration("hist", hist);
        j.Store.Write("sysctl", new SysCtl(Last: j.Date));
        res.Log.Add($"BKCOMIT {j.Date} HISTORY RECORDS {hist.Count:D7}");
        return res;
    }

    static Result Restart(JobArgs j)
    {
        var ctl = j.Store.SysCtl();
        if (Refusal(j, "RESTART", ctl, "RESTORE", "REOPEN") is { } refused) return refused;
        j.Store.Write("sysctl", ctl.At("RESTORE"));
        var accounts = j.Store.Accounts();
        foreach (var a in j.Store.Generations<Account>("acctbk")[^1]) accounts[a.No] = a;
        var customers = j.Store.Customers();
        foreach (var c in j.Store.Generations<Customer>("custbk")[^1]) customers[c.Id] = c;
        j.Store.SaveAccounts(accounts);
        j.Store.SaveCustomers(customers);
        j.Store.Write("sysctl", ctl.At("OPENED"));
        return new Result();
    }
}

/// <summary>BR-P01..P06 over the day's valid transactions, in input order.</summary>
public sealed class Posting(SortedDictionary<string, Account> accounts, string date, int capacity)
{
    public SortedDictionary<string, Account> Accounts { get; } = accounts;
    public List<Entry> History { get; } = [];
    public List<Transaction> Rejects { get; } = [];
    public int Posted { get; private set; }
    public int Fees { get; private set; }
    public decimal Credits { get; private set; }
    public decimal Debits { get; private set; }

    void Record(Transaction t, Account a, string kind, decimal amount, string leg)
    {
        if (History.Count == capacity) throw new Abend("POST:SD37");
        History.Add(new Entry(date, a.No, t.Seq, kind, amount, a.Balance, t.Id, t.Narrative, leg));
        if (amount > 0) Credits += amount; else Debits -= amount;
    }

    public void Post(Transaction t)
    {
        var main = Accounts.GetValueOrDefault(t.Account);
        var to = t.Type == "XFR" ? Accounts.GetValueOrDefault(t.ToAccount) : null;
        t.Reason = Rules.PostingReason(t, main, to);
        if (t.Reason != "") { Rejects.Add(t); return; }
        Posted++;
        decimal old = main!.Balance, move = t.Type == "DEP" ? t.Amount : -t.Amount;
        main.Balance += move;
        main.LastActivity = date;
        Record(t, main, t.Type == "XFR" ? "XFO" : t.Type, move, "1");
        decimal fee = t.Type != "DEP" ? Rules.OverdraftFee(main, old, date) : 0m;
        if (fee != 0)
        {
            Fees++;
            main.Balance -= fee;
            main.FeeDate = date;
            Record(t, main, "FEE", -fee, "3");
        }
        if (t.Type == "XFR")
        {
            to!.Balance += t.Amount;
            to.LastActivity = date;
            Record(t, to, "XFI", t.Amount, "2");
        }
    }
}
