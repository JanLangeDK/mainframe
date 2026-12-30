// Everything the bank keeps, as one document: a change is on disk completely or not at all.
using System.Text.Json;

namespace Bank.Online;

/// <summary>The results of one business day, collected when the batch closes it and shown when it is published.</summary>
public sealed record DayResult(string Date, List<Account> Accounts, List<Entry> Movements, List<Rejected> Rejects,
    List<AccountStatement> Statements, Reconciliation Reconciliation);

public sealed class State
{
    public const int CurrentFormat = 1;
    public required int Format { get; init; }
    public long LastNumber { get; set; }
    public SortedDictionary<string, Request> Requests { get; set; } = new(StringComparer.Ordinal);
    public List<AccessEntry> Access { get; set; } = [];
    public List<Account> Loaded { get; set; } = [];
    public List<AccountStatement> Statements { get; set; } = [];
    public DayResult? Completed { get; set; }
    public List<DayResult> Published { get; set; } = [];
    public Dictionary<string, JsonElement> Batch { get; set; } = [];

    /// <summary>This moment of a running job: jobs replace datasets and change nothing else.</summary>
    public State Version()
    {
        var copy = (State)MemberwiseClone();
        copy.Batch = new(Batch);
        return copy;
    }

    public string? ShownDay() => Published.LastOrDefault()?.Date;
    public List<Account> ShownAccounts() => Published.LastOrDefault()?.Accounts ?? Loaded;
    public Account? Shown(string account) => ShownAccounts().Find(a => a.No == account);
    public AccessEntry? Rights(string user) => Access.Find(a => a.User == user);
}

/// <summary>Where the document is. Load may be called at any time; Save only inside Lock.</summary>
public interface IStateStore
{
    Task<IDisposable> Lock();
    Task<State?> Load();
    Task Save(State state);
}

/// <summary>The datasets of the batch jobs inside the document. Every new control record (stage, marks) is a version to keep, with everything
/// written before it: a stop at any moment leaves a state the restart rules expect (BR-O05).</summary>
public sealed class BatchStore(State state, Action keep) : Store("")
{
    public override T Read<T>(string name, T fallback) => state.Batch.TryGetValue(name, out var data) ? data.Deserialize<T>()! : fallback;

    public override void Write<T>(string name, T value)
    {
        state.Batch[name] = JsonSerializer.SerializeToElement(value);
        if (name == "sysctl") keep();
    }

    public override void Delete(params string[] names)
    {
        foreach (var name in names) state.Batch.Remove(name);
    }
}
