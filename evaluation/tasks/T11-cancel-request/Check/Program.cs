// Hidden cases of T11. Every case starts with a new bank and says in its name which requirement it asks.
using Bank.Online;

const string A = "0000001001", B = "0000001002", T = "teller", S = "supervisor";
int number = 0;

async Task Case(string name, Func<OnlineBank, string, Task<bool>> ask)
{
    string folder = Path.Combine(args[0], $"{++number}");
    var bank = new OnlineBank(new StateFile(folder));
    await bank.Create(OnlineBank.Seed);
    try { Console.WriteLine($"{(await ask(bank, folder) ? "PASS" : "FAIL")} {name}"); }
    catch (Exception e) { Console.WriteLine($"FAIL {name}\n  {e.GetType().Name}: {e.Message}"); }
}

async Task<string> Send(OnlineBank bank, string user, string amount = "10.00", RequestType type = RequestType.Deposit)
{
    string n = (await bank.NewRequest(user, type)).Data!.Number;
    return (await bank.SubmitRequest(user, n, Draft(amount, type))).Outcome == Outcome.Recorded ? n : throw new InvalidOperationException("not recorded");
}

Draft Draft(string amount, RequestType type = RequestType.Deposit) => new(A, amount, type == RequestType.Transfer ? B : "", "CASE");

async Task<bool> Is(Task<Answer<Request>> asked, Outcome outcome, RequestStatus? status) =>
    await asked is var a && a.Outcome == outcome && a.Data?.Status == status;

await Case("CR-3 the owner cancels a pending request", async (bank, _) =>
{
    string n = await Send(bank, T);
    return await Is(bank.CancelRequest(T, n), Outcome.Cancelled, RequestStatus.Cancelled) && await Is(bank.FindRequest(T, n), Outcome.Found, RequestStatus.Cancelled);
});
await Case("CR-2 a supervisor cancels a teller's request", async (bank, _) => await Is(bank.CancelRequest(S, await Send(bank, T)), Outcome.Cancelled, RequestStatus.Cancelled));
await Case("CR-2 a teller cannot cancel another one's and learns nothing", async (bank, _) =>
{
    string n = await Send(bank, S);
    return await Is(bank.CancelRequest(T, n), Outcome.BelongsToAnotherUser, null) && await Is(bank.FindRequest(S, n), Outcome.Found, RequestStatus.Pending);
});
await Case("CR-2 unused, unknown and without rights as when opening", async (bank, _) =>
{
    string n = (await bank.NewRequest(T, RequestType.Deposit)).Data!.Number;
    return (await bank.CancelRequest(T, n)).Outcome == Outcome.NotRecorded && (await bank.CancelRequest(T, "ON9999999999")).Outcome == Outcome.NeverIssued
        && await Is(bank.CancelRequest("nobody", await Send(bank, T)), Outcome.NoAccess, null) && await Is(bank.SubmitRequest(T, n, Draft("1.00")), Outcome.Recorded, RequestStatus.Pending);
});
await Case("CR-2 an expired number", async (bank, _) =>
{
    string n = (await bank.NewRequest(T, RequestType.Deposit)).Data!.Number;
    await bank.RunBusinessDay("20261202");
    await bank.ArchiveRequests();
    return (await bank.FindRequest(T, n)).Outcome == Outcome.Expired && (await bank.CancelRequest(T, n)).Outcome == Outcome.Expired;
});
await Case("CR-3 too late for ever, also in the archive", async (bank, _) =>
{
    string n = await Send(bank, T);
    await bank.RunBusinessDay("20261202");
    await bank.RunBusinessDay("20261203");
    await bank.ArchiveRequests();
    return (await bank.FindRequest(T, n)).Data!.Archived && await Is(bank.CancelRequest(T, n), Outcome.TooLate, RequestStatus.Posted);
});
await Case("CR-3 too late after posting and after rejection", async (bank, _) =>
{
    string posted = await Send(bank, T), rejected = await Send(bank, T, "9999.00", RequestType.Withdrawal);
    await bank.RunBusinessDay("20261202");
    return await Is(bank.CancelRequest(T, posted), Outcome.TooLate, RequestStatus.Posted) && await Is(bank.CancelRequest(T, rejected), Outcome.TooLate, RequestStatus.Rejected);
});
await Case("CR-3 too late while a stopped day holds it, and the day ends right", async (bank, folder) =>
{
    string n = await Send(bank, T);
    try { await new OnlineBank(new StopsAfter(new StateFile(folder), s => new BatchStore(s, () => { }).SysCtl().Stage == "POSTED")).RunBusinessDay("20261202"); }
    catch (OperationCanceledException) { }
    bool held = await Is(bank.CancelRequest(T, n), Outcome.TooLate, RequestStatus.InBatch);
    return held && (await bank.RestartBusinessDay("20261202")).Outcome == Outcome.Completed && await Is(bank.FindRequest(T, n), Outcome.Found, RequestStatus.Posted);
});
await Case("CR-4 cancelling again", async (bank, _) =>
{
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    return await Is(bank.CancelRequest(S, n), Outcome.AlreadyCancelled, RequestStatus.Cancelled);
});
await Case("CR-4 nothing can be sent under a cancelled number", async (bank, _) =>
{
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    return await Is(bank.SubmitRequest(T, n, Draft("10.00")), Outcome.AlreadyCancelled, RequestStatus.Cancelled) && await Is(bank.SubmitRequest(T, n, Draft("11.00")), Outcome.AlreadyCancelled, RequestStatus.Cancelled)
        && await Is(bank.CheckRequest(T, n, Draft("10.00")), Outcome.AlreadyCancelled, RequestStatus.Cancelled) && await Is(bank.SubmitRequest(T, n, Draft("wrong")), Outcome.AlreadyCancelled, RequestStatus.Cancelled);
});
await Case("CR-5 in no total, still in the lists", async (bank, _) =>
{
    string n = await Send(bank, T, "10.00", RequestType.Transfer), kept = await Send(bank, T, "3.00", RequestType.Transfer);
    await bank.CancelRequest(T, n);
    var from = (await bank.ShowAccount(T, A)).Data!;
    var to = (await bank.ShowAccount(T, B)).Data!;
    return from.Out == new Pending(3m, 1) && to.In == new Pending(3m, 1) && from.Latest.Select(r => r.Number).SequenceEqual([n, kept])
        && (await bank.ListRequests(T)).Data!.Count == 2 && (await bank.ListRequests(T, RequestStatus.Cancelled)).Data!.Single().Number == n;
});
await Case("CR-5 no business day takes it", async (bank, _) =>
{
    string n = await Send(bank, T), other = await Send(bank, T, "5.00");
    await bank.CancelRequest(T, n);
    await bank.RunBusinessDay("20261202");
    var history = (await bank.ShowHistory(T, A)).Data!;
    var after = (await bank.FindRequest(T, n)).Data!;
    return after.Status == RequestStatus.Cancelled && after.Day is null && history.Single().Number == other && (await bank.ShowAccount(T, A)).Data!.Balance == 1505m
        && (await bank.ShowReconciliation(S, "20261202")).Data!.Passed;
});
await Case("CR-6 stays in the list while its day is the last one", async (bank, _) =>
{
    await bank.RunBusinessDay("20261202");
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    await bank.ArchiveRequests();
    return (await bank.ListRequests(T)).Data!.Any(r => r.Number == n);
});
await Case("CR-6 leaves it after a later day and is still found", async (bank, _) =>
{
    await bank.RunBusinessDay("20261202");
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    await bank.RunBusinessDay("20261203");
    await bank.ArchiveRequests();
    return (await bank.ListRequests(T)).Data!.Count == 0 && await Is(bank.FindRequest(T, n), Outcome.Found, RequestStatus.Cancelled) && await Is(bank.CancelRequest(T, n), Outcome.AlreadyCancelled, RequestStatus.Cancelled);
});
await Case("CR-6 the day of cancelling counts, not the day of the number", async (bank, _) =>
{
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    await bank.RunBusinessDay("20261202");
    string late = (await bank.NewRequest(T, RequestType.Deposit)).Data!.Number;
    await bank.RunBusinessDay("20261203");
    await bank.SubmitRequest(T, late, Draft("2.00"));
    await bank.CancelRequest(T, late);
    await bank.ArchiveRequests();
    var current = (await bank.ListRequests(T)).Data!.Select(r => r.Number).ToList();
    return current.Contains(late) && !current.Contains(n);
});
await Case("CR-7 a refused cancelling changes nothing on disk", async (bank, folder) =>
{
    string n = await Send(bank, T);
    await bank.CancelRequest(T, n);
    var before = await File.ReadAllBytesAsync(Path.Combine(folder, "bank.json"));
    await bank.CancelRequest(T, n);
    await bank.CancelRequest("nobody", n);
    var after = await File.ReadAllBytesAsync(Path.Combine(folder, "bank.json"));
    return before.SequenceEqual(after);
});
await Case("CR-7 cancelling and a business day at the same moment", async (bank, folder) =>
{
    for (int day = 1; day <= 12; day++)
    {
        var sent = new List<string>();
        for (int i = 0; i < 4; i++) sent.Add(await Send(bank, T, "1.00"));
        decimal before = (await bank.ShowAccount(T, A)).Data!.Balance;
        var other = new OnlineBank(new StateFile(folder));
        var run = Task.Run(() => other.RunBusinessDay($"202612{day:D2}"));
        var cancelled = await Task.WhenAll(sent.Select(n => Task.Run(() => bank.CancelRequest(T, n))));
        if ((await run).Outcome != Outcome.Completed) return false;
        int good = cancelled.Count(c => c.Outcome == Outcome.Cancelled);
        if (cancelled.Any(c => c.Outcome is not (Outcome.Cancelled or Outcome.TooLate))) return false;
        if ((await bank.ShowAccount(T, A)).Data!.Balance != before + 4 - good) return false;
    }
    return true;
});

/// <summary>Breaks off after the change that `reached` recognises.</summary>
sealed class StopsAfter(IStateStore inner, Func<State, bool> reached) : IStateStore
{
    public Task<IDisposable> Lock() => inner.Lock();
    public Task<State?> Load() => inner.Load();
    public async Task Save(State state)
    {
        await inner.Save(state);
        if (reached(state)) throw new OperationCanceledException();
    }
}
