// ShowHistory, ShowStatement, ShowExceptions, ShowReconciliation and ShowBatchStatus: results of published days, as the batch made them.
namespace Bank.Online;

public sealed partial class OnlineBank
{
    /// <summary>Newest day first, within a day in the order of the numbers; from `day` back when it is given.</summary>
    public Task<Answer<List<Movement>>> ShowHistory(string user, string account, string day = "") => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<List<Movement>>(Outcome.NoAccess);
        if (!rights.MaySee(account)) return Say<List<Movement>>(Outcome.AccountNotAuthorized);
        var lines = Enumerable.Reverse(s.Published).Where(d => day == "" || string.CompareOrdinal(d.Date, day) <= 0).SelectMany(d => DayLines(s, rights, d, account)).ToList();
        return lines.Count == 0 ? Say<List<Movement>>(Outcome.None) : new(Outcome.Shown, lines);
    });

    static IEnumerable<Movement> DayLines(State s, AccessEntry rights, DayResult day, string account)
    {
        var posted = day.Movements.Where(e => e.Account == account).Select(e => (e.Seq, e.Leg, Line: Posted(s, e)));
        var rejected = day.Rejects.Where(r => r.Account == account && rights.MaySee(s.Requests[r.Number]))
            .Select(r => (r.Seq, Leg: "", Line: new Movement(day.Date, r.Type, r.Number, s.Requests[r.Number].Text, r.Amount, null, r.Reason)));
        return posted.Concat(rejected).OrderBy(x => x.Seq).ThenBy(x => x.Leg, StringComparer.Ordinal).Select(x => x.Line);
    }

    static Movement Posted(State s, Entry e) => e.IsInterest
        ? new(e.Date, e.Type, "", e.Narrative, e.Amount, e.Balance, null)
        : new(e.Date, e.Type, e.TranId, s.Requests[e.TranId].Text, e.Amount, e.Balance, null);

    /// <summary>The newest statement, or the newest up to `month` (YYYYMM).</summary>
    public Task<Answer<StatementView>> ShowStatement(string user, string account, string month = "") => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<StatementView>(Outcome.NoAccess);
        if (!rights.MaySee(account)) return Say<StatementView>(Outcome.AccountNotAuthorized);
        var found = s.Published.SelectMany(d => d.Statements)
            .LastOrDefault(x => x.Account == account && (month == "" || string.CompareOrdinal(x.Month, month) <= 0));
        return found is null ? Say<StatementView>(Outcome.None) : new(Outcome.Shown, new(found.Month, found.Account, found.Customer, found.Name,
            [.. found.Address.Where(l => l != "")], found.Opening, [.. found.Movements.Select(e => Posted(s, e))], found.Closing));
    });

    public Task<Answer<List<Rejected>>> ShowExceptions(string user, string day) => OfDay(user, day, d => d.Rejects);

    public Task<Answer<Reconciliation>> ShowReconciliation(string user, string day) => OfDay(user, day, d => d.Reconciliation);

    Task<Answer<T>> OfDay<T>(string user, string day, Func<DayResult, T> part) where T : class => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<T>(Outcome.NoAccess);
        if (!rights.Supervisor) return Say<T>(Outcome.SupervisorOnly);
        return s.Published.Find(d => d.Date == day) is { } found ? new(Outcome.Shown, part(found)) : Say<T>(Outcome.None);
    });

    public Task<Answer<BatchStatus>> ShowBatchStatus(string user) => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<BatchStatus>(Outcome.NoAccess);
        return rights.Supervisor ? new(Outcome.Shown, ProgressOf(s)) : Say<BatchStatus>(Outcome.SupervisorOnly);
    });

    /// <summary>The same for the operator, who is no user, and to choose the day a report page begins with.</summary>
    public Task<BatchStatus> Progress() => Read(ProgressOf);

    static BatchStatus ProgressOf(State s)
    {
        var ctl = Batch(s).SysCtl();
        bool? Mark(string mark) => ctl.Open == "" ? null : mark == "Y";
        return new(LastDay(ctl), s.ShownDay(), ctl.Open == "" ? null : ctl.Open, Words.Stage(ctl.Stage), Mark(ctl.Reconciled), Mark(ctl.Exceptions), Mark(ctl.Statements));
    }

    static string? LastDay(SysCtl ctl) => ctl.Last == "00000000" ? null : ctl.Last;
}
