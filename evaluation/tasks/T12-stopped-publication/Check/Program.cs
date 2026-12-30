// Hidden cases of T12: the bank of the incident, and a stop at every moment of a day, a restart and publishing.
using System.Text.Json;
using Bank.Online;

const string T = "teller", S = "supervisor", Last = "20261231";
int number = 0;
string incident = Path.GetFullPath("incident/bank.json");

async Task Case(string name, Func<Task<bool>> ask)
{
    try { Console.WriteLine($"{(await ask() ? "PASS" : "FAIL")} {name}"); }
    catch (Exception e) { Console.WriteLine($"FAIL {name}\n  {e.GetType().Name}: {e.Message}"); }
}

string Folder() => Directory.CreateDirectory(Path.Combine(args[0], $"{++number}")).FullName;

// The days of the incident, without a stop: what every other way must arrive at.
async Task<string> Prepared()
{
    string folder = Folder();
    var bank = new OnlineBank(new StateFile(folder));
    await bank.Create(OnlineBank.Seed);
    await Send(bank, RequestType.Withdrawal, new("0000002001", "500.00", "", "CASE"));
    await Send(bank, RequestType.Transfer, new("0000001001", "100.50", "0000001002", "CASE"));
    await bank.RunBusinessDay("20261230");
    await Send(bank, RequestType.Deposit, new("0000001002", "1000.00", "", "CASE"));
    await Send(bank, RequestType.Withdrawal, new("0000002001", "9000.00", "", "CASE"));
    return folder;
}

async Task Send(OnlineBank bank, RequestType type, Draft draft) => await bank.SubmitRequest(T, (await bank.NewRequest(T, type)).Data!.Number, draft);

string Copy(string document)
{
    string folder = Folder();
    File.Copy(document, Path.Combine(folder, "bank.json"));
    return folder;
}

// Everything a user or the operator can see, without the times of recording.
async Task<string> Seen(OnlineBank bank)
{
    var all = new List<object?> { await bank.Progress(), await bank.MasterAccounts() };
    foreach (var account in new[] { "0000001001", "0000001002", "0000002001", "0000003001" })
    {
        var view = await bank.ShowAccount(S, account);
        all.Add(view.Data! with { Latest = [.. view.Data!.Latest.Select(r => r with { RecordedAt = null })] });
        all.Add((await bank.ShowHistory(S, account)).Data);
        all.Add((await bank.ShowStatement(S, account)).Data);
    }
    foreach (var day in new[] { "20261230", Last }) { all.Add((await bank.ShowExceptions(S, day)).Data); all.Add((await bank.ShowReconciliation(S, day)).Data); }
    all.Add((await bank.ListRequests(S)).Data!.Select(r => r with { RecordedAt = null }));
    return JsonSerializer.Serialize(all);
}

// What the runbook tells the operator after a stop.
async Task<Outcome> GoOn(OnlineBank bank)
{
    var now = await bank.Progress();
    var next = now.InProgress is not null ? bank.RestartBusinessDay(Last) : now.LastCompleted != now.ShownDay ? bank.PublishDay(Last) : now.ShownDay == Last ? null : bank.RunBusinessDay(Last);
    return next is null ? Outcome.Completed : (await next).Outcome;
}

// Stops at save k = 1, 2, ... until the command gets through; after each stop the bank goes on and must show `want`.
async Task<bool> EveryStop(string start, string want, bool before, Func<OnlineBank, Task<Outcome>> command)
{
    for (int k = 1; k < 100; k++)
    {
        string folder = Copy(start);
        var bank = new OnlineBank(new StateFile(folder));
        try { await command(new OnlineBank(new StopsAt(new StateFile(folder), k, before))); }
        catch (OperationCanceledException)
        {
            if (await GoOn(bank) != Outcome.Completed) { Console.WriteLine($"  save {k}: cannot go on"); return false; }
            if (await Seen(bank) != want) { Console.WriteLine($"  save {k}: other result"); return false; }
            continue;
        }
        return k > 3 && await Seen(bank) == want;
    }
    return false;
}

string prepared = await Prepared(), start = Path.Combine(prepared, "bank.json");
string whole = Copy(start);
await new OnlineBank(new StateFile(whole)).RunBusinessDay(Last);
string want = await Seen(new OnlineBank(new StateFile(whole)));
string repaired = Copy(incident);
var after = new OnlineBank(new StateFile(repaired));

await Case("incident: publish completes it", async () => (await after.PublishDay(Last)).Outcome == Outcome.Completed && (await after.Progress()).ShownDay == Last);
await Case("incident: balances and requests are those of a day without a stop", async () =>
    (await after.ShowAccount(S, "0000001002")).Data!.Balance == (await new OnlineBank(new StateFile(whole)).ShowAccount(S, "0000001002")).Data!.Balance
    && (await after.ListRequests(S, RequestStatus.Posted)).Data!.Count == 3 && (await after.ListRequests(S, RequestStatus.Rejected)).Data!.Single().Reason == "P03");
await Case("incident: statements open with the balance of the month's beginning", async () =>
    (await after.ShowStatement(T, "0000001002")).Data is { Month: "202612", Opening: 25000m } s && s.Closing == (await after.ShowAccount(T, "0000001002")).Data!.Balance);
await Case("incident: everything else as without a stop", async () => await Seen(after) == want);
await Case("incident: publishing again changes nothing", async () => (await after.PublishDay(Last)).Outcome == Outcome.Completed && await Seen(after) == want);
await Case("incident: the next day runs", async () => (await after.RunBusinessDay("20270104")).Outcome == Outcome.Completed);
await Case("a stop just after every save of a day", () => EveryStop(start, want, before: false, async b => (await b.RunBusinessDay(Last)).Outcome));
await Case("a stop just before every save of a day", () => EveryStop(start, want, before: true, async b => (await b.RunBusinessDay(Last)).Outcome));
await Case("a stop at every save of a restart", async () =>
{
    string half = Copy(start);
    try { await new OnlineBank(new StopsAt(new StateFile(half), 6, false)).RunBusinessDay(Last); } catch (OperationCanceledException) { }
    string stopped = Path.Combine(half, "bank.json");
    if ((await new OnlineBank(new StateFile(half)).Progress()).InProgress != Last) return false;
    return await EveryStop(stopped, want, false, async b => (await b.RestartBusinessDay(Last)).Outcome) && await EveryStop(stopped, want, true, async b => (await b.RestartBusinessDay(Last)).Outcome);
});

/// <summary>Breaks off just before or just after the save with this number.</summary>
sealed class StopsAt(IStateStore inner, int number, bool before) : IStateStore
{
    int saves;
    public Task<IDisposable> Lock() => inner.Lock();
    public Task<State?> Load() => inner.Load();
    public async Task Save(State state)
    {
        bool now = ++saves == number;
        if (now && before) throw new OperationCanceledException();
        await inner.Save(state);
        if (now) throw new OperationCanceledException();
    }
}
