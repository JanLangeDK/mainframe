// RunBusinessDay, RestartBusinessDay, PublishDay, ArchiveRequests and the access list: commands of the operator, not of a user.
// The jobs, their order and their refusals are those of the batch (modernization/banking); each job keeps one or more complete versions of the document.
namespace Bank.Online;

public sealed partial class OnlineBank
{
    static readonly string[] AfterOpening = ["BKPOST", "BKINT", "BKREC", "BKSTM", "BKEXC", "BKCOMIT"];
    const int HighestGoodCode = 4;

    public async Task<Answer<DayNote>> RunBusinessDay(string date) =>
        await Change((s, keep) => TakeRequests(s, keep, date)) ?? await RunJobs(date, ["BKBKUP", .. AfterOpening]) ?? await PublishDay(date);

    public async Task<Answer<DayNote>> RestartBusinessDay(string date) =>
        await Change<Answer<DayNote>?>((s, _) => Rules.OperationsRefusal("RESTART", date, Batch(s).SysCtl()) is var no and not "" ? Refused(Words.Refusal(no)) : null)
        ?? await RunJobs(date, ["BKREST", .. AfterOpening]) ?? await PublishDay(date);

    static Answer<DayNote> Refused(string reason) => new(Outcome.Refused, new(reason));

    /// <summary>Every waiting request becomes input of the day, in the order of the numbers. A refused day changes nothing.</summary>
    static Answer<DayNote>? TakeRequests(State s, Action keep, string date)
    {
        var ctl = Batch(s).SysCtl();
        if (!Rules.BusinessDate(date).Valid) return Refused("invalid_date");
        if (Rules.OperationsRefusal("VALIDATE", date, ctl) is var no and not "") return Refused(Words.Refusal(no));
        if (LastDay(ctl) != s.ShownDay()) return Refused("not_published");
        var taken = s.Requests.Values.Where(r => r.Waiting).Select(r => r with { Status = RequestStatus.InBatch, Day = date }).ToList();
        foreach (var r in taken) s.Requests[r.Number] = r;
        if (Fails("BKVAL", new(new BatchStore(s, keep), date, [], new() { ["TRANSACTIONS"] = [.. taken.Select(r => Card(r, date))] }))) return StoppedAt("BKVAL");
        keep();
        return null;
    }

    /// <summary>The 80 columns of the daily input (REQUIREMENTS section 3).</summary>
    static string Card(Request r, string date) =>
        $"{r.Number}{date}{Words.BatchType(r.Type)}{r.Account}{r.To,10}{(long)(r.Amount * 100):D11}ON{Text.Pad(r.Text, MaxText)}";

    static bool Fails(string job, JobArgs args) =>
        Jobs.All[job](args) is var r && (r.Rc > HighestGoodCode || r.Abends.Count > 0 || r.NotExecuted.Count > 0);

    static Answer<DayNote> StoppedAt(string job) => new(Outcome.Stopped, new(job));

    async Task<Answer<DayNote>?> RunJobs(string date, string[] jobs)
    {
        bool monthEnd = Rules.BusinessDate(date).MonthEnd;
        foreach (var job in jobs.Where(j => j != "BKSTM" || monthEnd))
            if (!await Change((s, keep) => RunJob(s, keep, job, date))) return StoppedAt(job);
        return null;
    }

    static bool RunJob(State s, Action keep, string job, string date)
    {
        var batch = new BatchStore(s, keep);
        if (job == "BKSTM") s.Statements = Statements.Build(batch, date[..6]);
        if (job == "BKCOMIT") s.Completed = Collect(s, batch, date);
        if (Fails(job, new(batch, date, [], []))) return false;
        keep();
        return true;
    }

    static DayResult Collect(State s, Store batch, string date) => new(date, [.. batch.Accounts().Values], batch.Entries("hist"),
        [.. EndOfDay.Rejects(batch).Select(t => new Rejected(t.Id, t.Seq, t.Reason, t.Type, t.Account, t.Amount))],
        Rules.BusinessDate(date).MonthEnd ? s.Statements : [], EndOfDay.Totals(new(batch, date, [], [])).Figures);

    /// <summary>Balances, results of the requests and reports of the completed day appear together. Repeating it changes nothing.</summary>
    public Task<Answer<DayNote>> PublishDay(string date) => Change((s, keep) =>
    {
        if (LastDay(Batch(s).SysCtl()) != date) return Refused("not_the_completed_day");
        if (s.ShownDay() != date)
        {
            var day = s.Completed!;
            foreach (var r in s.Requests.Values.Where(r => r.Status == RequestStatus.InBatch && r.Day == date).ToList()) s.Requests[r.Number] = Result(r, day);
            s.Published.Add(day);
            s.Completed = null;
            keep();
        }
        return new Answer<DayNote>(Outcome.Completed);
    });

    static Request Result(Request r, DayResult day)
    {
        if (day.Rejects.Find(x => x.Number == r.Number) is { } no) return r with { Status = RequestStatus.Rejected, Reason = no.Reason };
        return day.Movements.Exists(e => e.TranId == r.Number) ? r with { Status = RequestStatus.Posted } : r with { Status = RequestStatus.Pending, Day = null };
    }

    /// <summary>D-034: results and unused numbers of days before the last completed one leave the current list; unused numbers expire.</summary>
    public Task<Answer<DayNote>> ArchiveRequests() => Change((s, keep) =>
    {
        var ctl = Batch(s).SysCtl();
        if (ctl.Open != "") return Refused("day_in_progress");
        if (LastDay(ctl) != s.ShownDay()) return Refused("not_published");
        if (LastDay(ctl) is null) return new(Outcome.Completed);    // before the first day nothing is old
        bool Old(Request r) => !r.Waiting && string.CompareOrdinal((r.Status == RequestStatus.Unused ? r.ShownDay : r.Day) ?? "", ctl.Last) < 0;
        foreach (var r in s.Requests.Values.Where(Old).ToList()) s.Requests[r.Number] = r with { Archived = true };
        keep();
        return new Answer<DayNote>(Outcome.Completed);
    });

    /// <summary>Replaces the access list; a wrong list is refused and the old one stays.</summary>
    public Task<Answer<DayNote>> SetAccess(List<AccessEntry>? list) => Change((s, keep) =>
    {
        bool wrong = list is null || list.Any(e => e is null || e.User == "" || !Enum.IsDefined(e.Role) || e.Accounts.Exists(a => a is null || !AccountNumber().IsMatch(a))) || list.DistinctBy(e => e.User).Count() != list.Count;
        if (wrong || list is null) return Refused("wrong_list");
        s.Access = list;
        keep();
        return new Answer<DayNote>(Outcome.Completed);
    });

    /// <summary>The master accounts of the batch, past the published view: for tests and checks by the operator.</summary>
    public Task<List<Account>> MasterAccounts() => Read(s => Batch(s).Accounts().Values.ToList());
}
