// Translates between the words of the cases (tests/equivalence) and the use cases. It decides nothing itself.
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using Bank.Online;

namespace Bank.Driver;

public sealed class Player
{
    readonly StateFile file;
    readonly OnlineBank bank;
    readonly string seed;
    readonly Dictionary<string, string> numbers = new() { ["UNKNOWN"] = "ON9999999999" };

    public Player(string folder, string seed)
    {
        this.seed = seed;
        file = new(folder);
        bank = new(file);
    }

    public Task Create() => bank.Create(seed);

    public async Task<JsonObject> Perform(JsonObject step)
    {
        string user = Word(step, "as");
        string Get(string key) => Word(step, key);
        return Get("do") switch
        {
            "find_customer" => Search(await bank.FindCustomer(user, Get("text"))),
            "inquiry" => Inquiry(await bank.ShowAccount(user, Get("account"))),
            "issue" => await Issue(user, Get("ref"), Get("type")),
            "submit" => await Submit(user, step),
            "finish" => await Finish(user, step),
            "find" => One(await bank.FindRequest(user, numbers[Get("ref")])),
            "same_number" => await SameNumber(step),
            "together" => await Together(step),
            "history" => History(await bank.ShowHistory(user, Get("account"), Get("day"))),
            "statement" => Statement(await bank.ShowStatement(user, Get("account"), Get("month"))),
            "exceptions" => Exceptions(await bank.ShowExceptions(user, Get("day"))),
            "reconciliation" => Reconciled(await bank.ShowReconciliation(user, Get("day"))),
            "status" => Status(await bank.ShowBatchStatus(user)),
            "day" => await Operate(Get("stop"), b => b.RunBusinessDay(Get("date")), Get("date")),
            "restart" => await Operate("", b => b.RestartBusinessDay(Get("date")), Get("date")),
            "publish" => await Operate(Get("stop"), b => b.PublishDay(Get("date")), Get("date")),
            "archive" => await Operate("", b => b.ArchiveRequests(), ""),
            "access" => await SetAccess(await List(Get("list"))),
            "balances" => Object((await bank.MasterAccounts()).Select(a => (a.No, (JsonNode?)Money(a.Balance)))),
            var other => throw new ArgumentException($"unknown step {other}"),
        };
    }

    // --- requests ---

    static RequestType Kind(string type) => Enum.Parse<RequestType>(type, ignoreCase: true);

    static Draft Form(JsonObject o) => new(Word(o, "account"), Word(o, "amount"), Word(o, "to"), o.ContainsKey("text") ? Word(o, "text") : "CASE");

    async Task<string> Issued(string user, string type) => (await bank.NewRequest(user, Kind(type))).Data!.Number;

    async Task<JsonObject> Issue(string user, string name, string type)
    {
        var answer = await bank.NewRequest(user, Kind(type));
        if (answer.Data is { } r) numbers[name] = r.Number;
        return Fill(answer.Outcome, ("number", answer.Data?.Number));
    }

    async Task<JsonObject> Submit(string user, JsonObject step)
    {
        string name = Word(step, "ref"), interrupt = Word(step, "interrupt");
        var issued = await Issue(user, name, Word(step, "type"));
        if (Word(issued, "outcome") != "issued") return issued;
        bool Recorded(State s) => s.Requests[numbers[name]].Status == RequestStatus.Pending;
        var store = new BreakableStore(file, interrupt == "before_recording" ? Recorded : null, interrupt == "after_recording" ? Recorded : null);
        try { return One(await new OnlineBank(store).SubmitRequest(user, numbers[name], Form(step))); }
        catch (PlannedStop) { return new() { ["outcome"] = "no_answer", ["number"] = numbers[name] }; }
    }

    async Task<JsonObject> Finish(string user, JsonObject step)
    {
        string number = numbers[Word(step, "ref")];
        var open = await bank.FindRequest(user, number);
        return One(open.Outcome == Outcome.NotRecorded ? await bank.SubmitRequest(user, number, Form(step)) : open);
    }

    async Task<JsonObject> SameNumber(JsonObject step)
    {
        string number = numbers[Word(step, "ref")] = await Issued("teller", Word(step, "type"));
        async Task<string> Send(string user, string which) => Words.Of((await bank.SubmitRequest(user, number, Form(step[which]!.AsObject()))).Outcome);
        string[] outcomes = step["together"]?.GetValue<bool>() ?? false
            ? [.. (await Task.WhenAll(Task.Run(() => Send("teller", "first")), Task.Run(() => Send("supervisor", "second")))).Order(StringComparer.Ordinal)]
            : [await Send("teller", "first"), await Send("supervisor", "second")];
        return new() { ["outcomes"] = Texts(outcomes), ["number"] = number };
    }

    async Task<JsonObject> Together(JsonObject step)
    {
        async Task<List<(string Number, Outcome Outcome)>> Work(string user, string key)
        {
            var sent = new List<(string, Outcome)>();
            foreach (var draft in step[key]!.AsArray())
            {
                string number = await Issued(user, Word(step, "type"));
                sent.Add((number, (await bank.SubmitRequest(user, number, Form(draft!.AsObject()))).Outcome));
            }
            return sent;
        }
        var both = (await Task.WhenAll(Task.Run(() => Work("teller", "by_teller")), Task.Run(() => Work("supervisor", "by_supervisor")))).SelectMany(x => x).ToList();
        return new() { ["recorded"] = both.Count(x => x.Outcome == Outcome.Recorded), ["different_numbers"] = both.Select(x => x.Number).Distinct().Count() };
    }

    // --- operator ---

    async Task<List<AccessEntry>> List(string name)
    {
        var usual = (await OnlineBank.ReadAccess(Path.Combine(seed, "access.json")))!;
        return name == "usual" ? usual : usual.FindAll(e => e.Supervisor);
    }

    async Task<JsonObject> Operate(string stop, Func<OnlineBank, Task<Answer<DayNote>>> command, string date)
    {
        var store = stop switch
        {
            "" => new BreakableStore(file),
            "after_posting" => After(c => c.Stage == "POSTED"),
            "during_interest" => After(c => c.Stage == "INTEREST"),
            "before_closing" => After(c => c.Stage == "INTDONE" && c.Exceptions == "Y"),
            "before_publishing" => After(c => c.Open == "" && c.Last == date),
            "halfway" => new BreakableStore(file, before: s => s.ShownDay() == date),
            _ => throw new ArgumentException($"unknown stop {stop}"),
        };
        try
        {
            var answer = await command(new OnlineBank(store));
            var said = Plain(answer.Outcome);
            if (answer.Outcome == Outcome.Refused) said["reason"] = answer.Data!.Text;
            return said;
        }
        catch (PlannedStop) { return new() { ["outcome"] = "stopped" }; }
    }

    Task<JsonObject> SetAccess(List<AccessEntry> list) => Operate("", b => b.SetAccess(list), "");

    BreakableStore After(Func<SysCtl, bool> reached) => new(file, after: s => reached(new BatchStore(s, () => { }).SysCtl()));

    // --- answers ---

    static string Word(JsonObject o, string key) => o[key]?.GetValue<string>() ?? "";

    static JsonObject Plain(Outcome outcome) => new() { ["outcome"] = Words.Of(outcome) };

    static string Money(decimal value) => value.ToString("0.00", CultureInfo.InvariantCulture);

    static JsonArray Texts(IEnumerable<string> texts) => new([.. texts.Select(t => (JsonNode?)t)]);

    static JsonArray Rows(IEnumerable<JsonArray> rows) => new([.. rows]);

    static JsonObject Object(IEnumerable<(string Key, JsonNode? Value)> pairs) => new(pairs.Select(p => KeyValuePair.Create(p.Key, p.Value)));

    static JsonObject Fill(Outcome outcome, params (string, JsonNode?)[] fields)
    {
        var said = Plain(outcome);
        foreach (var (key, value) in fields) said[key] = value;
        return said;
    }

    string Name(string number) => number == "" ? "" : numbers.FirstOrDefault(p => p.Value == number, new("unknown number", "")).Key;

    JsonObject One(Answer<Request> a) => a.Data is not { } r ? Plain(a.Outcome) : Fill(a.Outcome,
        ("number", r.Number), ("type", Words.Of(r.Type)), ("amount", r.Status == RequestStatus.Unused ? null : Money(r.Amount)), ("text", r.Text), ("status", Words.Of(r.Status)),
        ("account", r.Account), ("to", r.To), ("day", r.Day), ("reason", r.Reason), ("by", r.RecordedBy), ("owner", r.Owner));

    static JsonObject Search(Answer<SearchResult> a) => Fill(a.Outcome,
        ("customer", a.Data?.Customer is { } c ? Texts([c.Id, c.Name, c.Status]) : null), ("address", a.Data?.Customer is { } d ? string.Join(" ", d.Address) : null),
        ("accounts", Rows((a.Data?.Accounts ?? []).Select(l => Texts([l.Account, l.Type, l.Status])))));

    JsonObject Inquiry(Answer<AccountView> a) => a.Data is not { } v ? Plain(a.Outcome) : Fill(a.Outcome,
        ("customer", v.Customer), ("last_active", v.LastActive), ("type", v.Type), ("status", v.Status), ("balance", Money(v.Balance)), ("limit", Money(v.Limit)), ("as_of", v.AsOf),
        ("pending_out", Sum(v.Out)), ("pending_in", Sum(v.In)), ("latest", Rows(v.Latest.Select(r => Texts([Name(r.Number), Money(r.Amount), Words.Of(r.Status)])))));

    static JsonArray Sum(Pending p) => new(Money(p.Amount), p.Count);

    JsonArray Line(Movement m) => Texts([m.Date, m.Type, Name(m.Number), Money(m.Amount), m.Balance is { } balance ? Money(balance) : $"rejected {m.Reason}"]);

    JsonObject History(Answer<List<Movement>> a) => a.Data is not { } lines ? Plain(a.Outcome) : Fill(a.Outcome, ("movements", Rows(lines.Select(Line))), ("texts", Texts(lines.Select(m => m.Text))));

    JsonObject Statement(Answer<StatementView> a) => a.Data is not { } s ? Plain(a.Outcome) : Fill(a.Outcome,
        ("month", s.Month), ("account", s.Account), ("customer", s.Customer), ("address", Texts([s.Name, .. s.Address])), ("opening", Money(s.Opening)), ("movements", Rows(s.Movements.Select(Line))), ("closing", Money(s.Closing)));

    JsonObject Exceptions(Answer<List<Rejected>> a) => a.Data is not { } list ? Plain(a.Outcome) : Fill(a.Outcome,
        ("total", list.Count), ("rejected", Rows(list.Select(r => Texts([r.Reason, Name(r.Number), r.Type, r.Account, Money(r.Amount)])))));

    static JsonObject Reconciled(Answer<Reconciliation> a) => a.Data is not { } r ? Plain(a.Outcome) : Fill(a.Outcome,
        ("before", Money(r.Before)), ("credits", Money(r.Credits)), ("debits", Money(r.Debits)), ("after", Money(r.After)),
        ("discarded", r.Discarded.ToString("0.000000", CultureInfo.InvariantCulture)), ("checks", Texts(r.Checks.Select(c => c.Ok ? "PASS" : "FAIL"))), ("details", r.Details));

    static JsonObject Status(Answer<BatchStatus> a) => a.Data is not { } b ? Plain(a.Outcome) : Fill(a.Outcome,
        ("last_completed", b.LastCompleted), ("shown_day", b.ShownDay), ("open", true) /* never closed: the contract's intended difference */, ("in_progress", b.InProgress), ("stage", b.Stage),
        ("reconciled", b.Reconciled), ("exceptions", b.Exceptions), ("statements", b.Statements));
}
