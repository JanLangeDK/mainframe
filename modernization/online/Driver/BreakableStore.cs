using Bank.Online;

namespace Bank.Driver;

public sealed class PlannedStop : Exception;

/// <summary>Breaks the program just before or just after a chosen change is on disk. Only this test program has it.</summary>
public sealed class BreakableStore(IStateStore inner, Func<State, bool>? before = null, Func<State, bool>? after = null) : IStateStore
{
    public Task<IDisposable> Lock() => inner.Lock();
    public Task<State?> Load() => inner.Load();

    public async Task Save(State state)
    {
        if (before?.Invoke(state) == true) throw new PlannedStop();
        await inner.Save(state);
        if (after?.Invoke(state) == true) throw new PlannedStop();
    }
}
