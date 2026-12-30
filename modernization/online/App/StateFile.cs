// The document as a JSON file of this computer. Synthetic data only. Enums are written as words, so that a new word never changes the meaning of old data.
using System.Text.Json;

namespace Bank.Online;

public sealed class StateFile(string folder) : IStateStore
{
    /// <summary>Where the web program and the operator look when nothing else is said.</summary>
    public static readonly string UsualFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "mainframe-lab-bank");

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

    /// <summary>null only when there is no file; a file that is not this bank's document is an error.</summary>
    public async Task<State?> Load()
    {
        if (!File.Exists(Document)) return null;
        var state = JsonSerializer.Deserialize<State>(await File.ReadAllBytesAsync(Document), Words.Json);
        return state?.Format == State.CurrentFormat ? state : throw new JsonException($"{Document} is not a document of this version");
    }

    /// <summary>A complete new file replaces the old one in a single step, and is on the disk before anyone is told so.</summary>
    public async Task Save(State state)
    {
        string next = Document + ".new";
        await using (var file = File.Create(next))
        {
            await JsonSerializer.SerializeAsync(file, state, Words.Json);
            file.Flush(flushToDisk: true);
        }
        File.Move(next, Document, overwrite: true);
        using var replaced = File.OpenHandle(Document, FileMode.Open, FileAccess.ReadWrite);
        RandomAccess.FlushToDisk(replaced);    // the new name too
    }
}
