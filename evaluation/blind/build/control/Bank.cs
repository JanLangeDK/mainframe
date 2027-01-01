// Control program for scripts/build.py: shows that the way from source to verdict works. Written by the evaluator, never given to a builder.
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;

var folder = args[0];
var step = JsonNode.Parse(Console.In.ReadToEnd())!.AsObject();
using var turn = Wait(Path.Combine(folder, "lock"));
Console.WriteLine(new Bank(Path.Combine(folder, "bank.json")).Do(step).ToJsonString());

static FileStream Wait(string file)
{
    while (true)
        try { return new FileStream(file, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
        catch (IOException) { Thread.Sleep(5); }
}

class Refused(string why) : Exception(why);
class Fault() : Exception("the work was interrupted");
record Transaction(string Id, string Type, string Account, string? To, decimal Amount);

class State
{
    public Dictionary<string, decimal> Accounts { get; set; } = [];
    public List<string> Customers { get; set; } = [];
    public string LastClosed { get; set; } = "";
    public string Day { get; set; } = "";
    public string Progress { get; set; } = "none";
    public bool Damaged { get; set; }
    public Dictionary<string, decimal> PointAccounts { get; set; } = [];
    public List<string> PointCustomers { get; set; } = [];
    public string ValidatedFor { get; set; } = "";
    public List<Transaction> Transactions { get; set; } = [];
    public SortedSet<string> Confirmations { get; set; } = [];
    public List<string[]> History { get; set; } = [];
    public List<string> Rejected { get; set; } = [];
    public Dictionary<string, List<string[]>> Permanent { get; set; } = [];
}

class Bank(string file)
{
    State s = File.Exists(file) ? JsonSerializer.Deserialize<State>(File.ReadAllText(file))! : new();

    public JsonObject Do(JsonObject step)
    {
        switch (Text(step, "do"))
        {
            case "start": Fill(step); s.LastClosed = Text(step, "last_closed"); Save(); return [];
            case "see": return See();
            case "add": s.Accounts[Text(step, "account")] = Money(step["amount"]); s.Customers.Add(Text(step, "customer")); Save(); return [];
            case "damage": s.Damaged = true; s.LastClosed = ""; Save(); return [];
        }
        try
        {
            if (s.Damaged) throw new Refused("the record of the last closed day is missing; have it checked by hand");
            Work(step);
            return new() { ["result"] = "accepted" };
        }
        catch (Refused e) { return new() { ["result"] = "refused", ["reason"] = $"{e.Message} (last closed: {s.LastClosed}, in progress: {s.Day}, {s.Progress})" }; }
        catch (Fault e) { return new() { ["result"] = "failed", ["reason"] = e.Message }; }
    }

    void Work(JsonObject step)
    {
        string date = Text(step, "date"), fault = Text(step, "fault");
        switch (Text(step, "do"))
        {
            case "validate":
                Need(s.Day == "" && Later(date), "no validation now");
                (s.ValidatedFor, s.Transactions) = (date, [.. step["transactions"]!.AsArray().Select(Read)]);
                break;
            case "open":
                Need(s.Day == "" && Later(date), "this day can not be opened");
                if (fault != "") throw new Fault();
                (s.PointAccounts, s.PointCustomers, s.Day, s.Progress) = (new(s.Accounts), [.. s.Customers], date, "opened");
                Forget();
                break;
            case "post":
                Need(Current(date) && s.Progress == "opened", "posting is not possible now");
                Post(fault);
                break;
            case "interest":
                Need(Current(date) && s.Progress == "posting finished", "interest is not possible now");
                Interest(step["amounts"]!.AsObject(), fault);
                break;
            case "confirm":
                var what = Text(step, "what");
                Need(s.Progress == "interest finished" && (what != "statements" || MonthEnd()), "nothing to confirm now");
                s.Confirmations.Add(what);
                break;
            case "restore":
                Need(Current(date), "this day is not in progress");
                Need(!Finished() || Yes(step, "confirmed"), "posting had finished; confirm the restore");
                Restore(fault);
                break;
            case "close":
                Need(Current(date) && s.Progress == "interest finished" && s.Confirmations.IsSupersetOf(Needed()), "the day is not ready to be closed");
                if (fault != "") throw new Fault();
                (s.Permanent[date], s.LastClosed, s.Day, s.Progress) = (s.History, date, "", "none");
                Forget();
                break;
            case "load":
                Need(s.Day == "" && Yes(step, "fresh"), "the start data can only be loaded as a fresh start");
                Fill(step);
                break;
        }
        Save();
    }

    void Post(string fault)
    {
        s.Progress = "posting started";
        Forget();
        Save();
        Stop(fault, "at start");
        for (var n = 1; n <= s.Transactions.Count && s.ValidatedFor == s.Day; n++)
        {
            Apply(s.Transactions[n - 1], fault, n);
            Stop(fault, $"after {n}");
        }
        Stop(fault, "finish");
        s.Progress = "posting finished";
    }

    void Apply(Transaction t, string fault, int number)
    {
        (string? Account, decimal Change)[] moves = t.Type switch
        {
            "deposit" => [(t.Account, t.Amount)],
            "withdrawal" => [(t.Account, -t.Amount)],
            _ => [(t.Account, -t.Amount), (t.To, t.Amount)],
        };
        if (moves.Any(m => m.Account is null || !s.Accounts.ContainsKey(m.Account)) || s.Accounts[t.Account] + moves[0].Change < 0) { s.Rejected.Add(t.Id); return; }
        foreach (var m in moves) { Move(t.Id, m.Account!, m.Change, fault); Stop(fault, $"inside {number}"); }
    }

    void Interest(JsonObject amounts, string fault)
    {
        s.Progress = "interest started";
        Save();
        var n = 0;
        foreach (var (account, amount) in amounts) { Move("interest", account, Money(amount), fault); Stop(fault, $"after {++n}"); }
        s.Progress = "interest finished";
    }

    void Restore(string fault)
    {
        s.Progress = "restore started";
        s.Confirmations.Clear();
        Stop(fault, "midway");
        (s.Accounts, s.Customers, s.Progress) = (new(s.PointAccounts), [.. s.PointCustomers], "opened");
    }

    void Move(string id, string account, decimal change, string fault)
    {
        Stop(fault, $"account {account}");
        s.Accounts[account] += change;
        s.History.Add([id, account, Show(change), Show(s.Accounts[account])]);
    }

    void Stop(string fault, string here) { if (fault == here) { Save(); throw new Fault(); } }
    void Forget() { s.Confirmations.Clear(); s.History = []; s.Rejected = []; }
    bool Later(string date) => string.CompareOrdinal(date, s.LastClosed) > 0;
    bool Current(string date) => s.Day != "" && date == s.Day;
    bool Finished() => s.Progress is "posting finished" or "interest started" or "interest finished";
    bool MonthEnd() => DateTime.ParseExact(s.Day, "yyyyMMdd", CultureInfo.InvariantCulture).AddDays(1).Day == 1;
    string[] Needed() => MonthEnd() ? ["balance", "exceptions", "statements"] : ["balance", "exceptions"];
    static void Need(bool right, string why) { if (!right) throw new Refused(why); }

    void Fill(JsonObject step) => s = new()
    {
        Accounts = step["accounts"]!.AsObject().ToDictionary(a => a.Key, a => Money(a.Value)),
        Customers = [.. step["customers"]!.AsArray().Select(c => (string)c!)],
    };

    JsonObject See() => new()
    {
        ["balances"] = JsonSerializer.SerializeToNode(s.Accounts.ToDictionary(a => a.Key, a => Show(a.Value))), ["customers"] = JsonSerializer.SerializeToNode(s.Customers),
        ["progress"] = s.Progress, ["day"] = s.Day, ["last_closed"] = s.LastClosed, ["confirmations"] = JsonSerializer.SerializeToNode(s.Confirmations),
        ["history"] = JsonSerializer.SerializeToNode(s.History), ["permanent"] = JsonSerializer.SerializeToNode(s.Permanent), ["rejected"] = JsonSerializer.SerializeToNode(s.Rejected),
    };

    void Save() { File.WriteAllText(file + ".new", JsonSerializer.Serialize(s)); File.Move(file + ".new", file, true); }
    static Transaction Read(JsonNode? t) => new(Text(t!.AsObject(), "id"), Text(t.AsObject(), "type"), Text(t.AsObject(), "account"), (string?)t["to"], Money(t["amount"]));
    static string Text(JsonObject o, string name) => (string?)o[name] ?? "";
    static bool Yes(JsonObject o, string name) => o[name] is { } v && v.GetValue<bool>();
    static decimal Money(JsonNode? n) => decimal.Parse((string)n!, CultureInfo.InvariantCulture);
    static string Show(decimal d) => d.ToString("0.00", CultureInfo.InvariantCulture);
}
