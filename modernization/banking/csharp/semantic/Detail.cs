// Detail checks of the reconciliation: every account (BR-R05) and every transaction (BR-R06) by itself. Expected
// movements come from the validated input and the posting rejects only, never from history or master.
namespace Bank;

/// <summary>A movement that should exist; Type REJ = rejected by posting, ERR = a reject that is no valid transaction.</summary>
public sealed record Expected(string Account, int Seq, string Leg, string Type, decimal Amount, string TranId, string Reason = "")
{
    public bool IsReject => Type is "REJ" or "ERR";
    public (int, string) Place => (Seq, Leg);
}

public sealed record AccountError(string Account, decimal Expected, decimal Found);

/// <summary>Kind: MISSING, EXTRA, DIFFERS or REJECT.</summary>
public sealed record MovementError(string Kind, string Account, int Seq, string TranId);

public sealed class Findings
{
    public List<AccountError> Accounts { get; } = [];
    public List<MovementError> Movements { get; } = [];
    public bool Clean => Accounts.Count == 0 && Movements.Count == 0;

    public void Add(string kind, Expected want) => Movements.Add(new(kind, want.Account, want.Seq, want.TranId));

    public void Extra(IEnumerable<Entry> entries) =>
        Movements.AddRange(entries.Select(e => new MovementError("EXTRA", e.Account, e.Seq, e.TranId)));
}

public static class Detail
{
    /// <summary>The movements of a posted transaction, without the fee.</summary>
    static IEnumerable<Expected> Legs(Transaction t) => t.Type switch
    {
        "DEP" => [new(t.Account, t.Seq, "1", "DEP", t.Amount, t.Id)],
        "WDL" => [new(t.Account, t.Seq, "1", "WDL", -t.Amount, t.Id)],
        _ => [new(t.Account, t.Seq, "1", "XFO", -t.Amount, t.Id), new(t.ToAccount, t.Seq, "2", "XFI", t.Amount, t.Id)],
    };

    /// <summary>Every valid transaction is either rejected (same sequence and card) or has its legs. Rejects come first.</summary>
    static IEnumerable<Expected> Movements(List<Transaction> valid, List<Transaction> rejects)
    {
        var validKeys = valid.Select(t => (t.Seq, t.Card)).ToHashSet();
        var rejectedKeys = rejects.Select(t => (t.Seq, t.Card)).ToHashSet();
        return rejects.Select(t => new Expected(t.Account, t.Seq, "1", validKeys.Contains((t.Seq, t.Card)) ? "REJ" : "ERR",
            -t.Amount, t.Id, t.Reason)).Concat(valid.Where(t => !rejectedKeys.Contains((t.Seq, t.Card))).SelectMany(Legs));
    }

    /// <summary>Errors in account, then sequence order. The backup accounts are changed to what they should be.</summary>
    public static Findings Check(JobArgs j, List<Account> backup, IDictionary<string, Account> masters, List<Entry> hist)
    {
        var found = new Findings();
        var before = backup.ToDictionary(a => a.No);
        var wanted = Movements(j.Store.Transactions("valid"), j.Store.Transactions("postrej"))
            .OrderBy(w => w.Place).ToLookup(w => w.Account);
        var history = hist.OrderBy(e => (e.Seq, e.Leg)).ToLookup(e => e.Account);
        var keys = before.Keys.Union(masters.Keys).Union(wanted.Select(g => g.Key)).Union(history.Select(g => g.Key));
        foreach (var no in keys.Order(Text.Collation))
        {
            var back = before.GetValueOrDefault(no);
            var mast = masters.TryGetValue(no, out var m) ? m : null;
            if (back is not null && mast is not null)
                new AccountCheck(back, new Queue<Entry>(history[no]), j.Date, found).Run(wanted[no], mast);
            else
            {
                Unknown(no, back, mast, wanted[no], found);
                found.Extra(history[no]);
            }
        }
        return found;
    }

    /// <summary>In only one of backup and master: an error. In neither: only P01 rejects are right.</summary>
    static void Unknown(string no, Account? back, Account? mast, IEnumerable<Expected> wanted, Findings found)
    {
        if (back is not null || mast is not null)
            found.Accounts.Add(new(no, back?.Balance ?? 0m, mast?.Balance ?? 0m));
        foreach (var w in wanted.Where(w => (w.Type, w.Reason) != ("REJ", "P01"))) found.Add("MISSING", w);
    }
}

/// <summary>Follows one account from the backup through its expected movements, fees and interest.</summary>
sealed class AccountCheck(Account account, Queue<Entry> history, string date, Findings found)
{
    public void Run(IEnumerable<Expected> wanted, Account master)
    {
        foreach (var want in wanted)
        {
            if (want.IsReject) CheckReject(want);
            else Apply(want);
        }
        Interest();
        found.Extra(history);
        if ((account.Balance, account.AccruedCredit, account.AccruedDebit)
            != (master.Balance, master.AccruedCredit, master.AccruedDebit))
            found.Accounts.Add(new(account.No, account.Balance, master.Balance));
    }

    void CheckReject(Expected want)
    {
        bool funds = want.Reason == "P03" && -want.Amount <= Rules.Available(account);
        if (want.Type == "ERR" || funds) found.Add("REJECT", want);
    }

    void Apply(Expected want)
    {
        decimal old = account.Balance;
        Match(want);
        decimal fee = want.Amount < 0 ? Rules.OverdraftFee(account, old, date) : 0m;
        if (fee == 0) return;
        account.FeeDate = date;
        Match(want with { Leg = "3", Type = "FEE", Amount = -fee });
    }

    /// <summary>BR-I01..I03: the accruals, and at month end the two movements.</summary>
    void Interest()
    {
        decimal old = account.Balance;
        var (credit, debit, _, _) = Rules.ApplyInterest(account, Rules.BusinessDate(date).MonthEnd);
        account.Balance = old;
        if (credit != 0) Match(new(account.No, Entry.InterestSeq, "1", "INT", credit, "INTEREST"));
        if (debit != 0) Match(new(account.No, Entry.InterestSeq, "2", "ODI", -debit, "INTEREST"));
    }

    /// <summary>Applies the movement and finds it in the history; what stands before it there does not belong.</summary>
    void Match(Expected want)
    {
        account.Balance += want.Amount;
        while (history.TryPeek(out var e) && Place(e).CompareTo(want.Place) < 0) found.Extra([history.Dequeue()]);
        if (!history.TryPeek(out var next) || Place(next) != want.Place) found.Add("MISSING", want);
        else if (!Same(history.Dequeue(), want)) found.Add("DIFFERS", want);
    }

    static (int, string) Place(Entry e) => (e.Seq, e.Leg);

    bool Same(Entry e, Expected want) => (e.Date, e.Type, e.Amount, e.TranId, e.Balance)
        == (date, want.Type, want.Amount, want.TranId, account.Balance);
}
