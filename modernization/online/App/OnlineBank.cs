// The use cases of the online bank. Every call reads the document again and asks for the rights of the user again.
using System.Text.Json;

namespace Bank.Online;

public sealed partial class OnlineBank(IStateStore store)
{
    async Task<State> Load() => await store.Load() ?? throw new InvalidOperationException("the bank has no data: call Create first");

    async Task<T> Read<T>(Func<State, T> look) => look(await Load());

    /// <summary>One change at a time. `change` calls keep for every version that must reach the disk, in that order; without it nothing happened.</summary>
    async Task<T> Change<T>(Func<State, Action, T> change)
    {
        using var held = await store.Lock();
        var state = await Load();
        var versions = new List<State>();
        var answer = change(state, () => versions.Add(state.Version()));
        foreach (var version in versions) await store.Save(version);
        return answer;
    }

    /// <summary>The start data beside every program that uses this library.</summary>
    public static readonly string Seed = Path.Combine(AppContext.BaseDirectory, "seed");

    /// <summary>Start data from the load cards of the batch and the access list; existing data is never touched.</summary>
    public async Task Create(string seed)
    {
        using var held = await store.Lock();
        if (await store.Load() is not null) return;
        var state = new State { Format = State.CurrentFormat, Access = (await ReadAccess(Path.Combine(seed, "access.json")))! };
        var batch = new BatchStore(state, () => { });
        async Task<List<string>> Cards(string name) => [.. await File.ReadAllLinesAsync(Path.Combine(seed, name + ".txt"))];
        var cards = new Dictionary<string, List<string>> { ["ACCOUNTS"] = await Cards("accounts"), ["CUSTOMERS"] = await Cards("customers") };
        foreach (var job in new[] { "BKINIT", "BKLOADM" })
            if (Jobs.All[job](new JobArgs(batch, "", [], cards)) is { Rc: not 0 } failed)
                throw new InvalidDataException($"{job}: {string.Join("; ", failed.Log)}");
        state.Loaded = [.. batch.Accounts().Values];
        await store.Save(state);
    }

    /// <summary>The list in a file, or null when the file holds none; SetAccess refuses that.</summary>
    public static async Task<List<AccessEntry>?> ReadAccess(string file)
    {
        try { return JsonSerializer.Deserialize<List<AccessEntry>>(await File.ReadAllBytesAsync(file), Words.Strict); }
        catch (JsonException) { return null; }
    }

    /// <summary>The document is there and can be read.</summary>
    public async Task<bool> Ready()
    {
        try { return await store.Load() is not null; }
        catch (JsonException) { return false; }
    }

    /// <summary>The access list, for the choice at the start of the demonstration.</summary>
    public Task<List<AccessEntry>> Users() => Read(s => s.Access);

    static Store Batch(State s) => new BatchStore(s, () => { });

    static Answer<T> Say<T>(Outcome outcome) where T : class => new(outcome);
}
