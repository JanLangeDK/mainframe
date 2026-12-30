// The document as a JSON file of this computer. Synthetic data only.
using System.Text.Json;

namespace Bank.Online;

public sealed class StateFile(string folder) : IStateStore
{
    static readonly TimeSpan Patience = TimeSpan.FromSeconds(30);

    string Document => Path.Combine(folder, "bank.json");

    /// <summary>One writer at a time, also among several processes: the operating system frees the lock when a process ends.</summary>
    public async Task<IDisposable> Lock()
    {
        Directory.CreateDirectory(folder);
        for (var until = DateTime.UtcNow + Patience; ; await Task.Delay(5))
        {
            try { return new FileStream(Path.Combine(folder, "bank.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
            catch (IOException) when (DateTime.UtcNow < until) { }
        }
    }

    public async Task<State?> Load() => File.Exists(Document) ? JsonSerializer.Deserialize<State>(await File.ReadAllBytesAsync(Document)) : null;

    /// <summary>A complete new file replaces the old one in a single step.</summary>
    public async Task Save(State state)
    {
        string next = Document + ".new";
        await using (var file = File.Create(next))
        {
            await JsonSerializer.SerializeAsync(file, state);
            file.Flush(flushToDisk: true);
        }
        File.Move(next, Document, overwrite: true);
    }
}
