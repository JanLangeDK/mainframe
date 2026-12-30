// Persistent data: one JSON file per dataset in the data directory; generation groups as lists, oldest first.
// Read, Write and Delete are the only access to storage: the online bank (modernization/online) keeps the datasets elsewhere.
using System.Text.Json;

namespace Bank;

public class Store(string root)
{
    public static readonly Dictionary<string, int> Limits = new() { ["hist"] = 40, ["acctbk"] = 5, ["custbk"] = 5 };

    string PathOf(string name) => Path.Combine(root, name + ".json");

    public virtual T Read<T>(string name, T fallback) =>
        File.Exists(PathOf(name)) ? JsonSerializer.Deserialize<T>(File.ReadAllText(PathOf(name)))! : fallback;

    public virtual void Write<T>(string name, T value)
    {
        Directory.CreateDirectory(root);
        File.WriteAllText(PathOf(name), JsonSerializer.Serialize(value));
    }

    public virtual void Delete(params string[] names)
    {
        foreach (var n in names) File.Delete(PathOf(n));
    }

    SortedDictionary<string, T> Master<T>(string name, Func<T, string> key) =>
        new(Read<List<T>>(name, []).ToDictionary(key), Text.Collation);

    void SaveMaster<T>(string name, IDictionary<string, T> records, Func<T, string> key) =>
        Write(name, records.Values.OrderBy(key, Text.Collation).ToList());

    public SortedDictionary<string, Account> Accounts() => Master<Account>("accounts", a => a.No);

    public void SaveAccounts(IDictionary<string, Account> a) => SaveMaster("accounts", a, x => x.No);

    public SortedDictionary<string, Customer> Customers() => Master<Customer>("customers", c => c.Id);

    public void SaveCustomers(IDictionary<string, Customer> c) => SaveMaster("customers", c, x => x.Id);

    public SysCtl SysCtl() => Read<SysCtl?>("sysctl", null) ?? new SysCtl();

    public List<Transaction> Transactions(string name) => Read<List<Transaction>>(name, []);

    public List<Entry> Entries(string name) => Read<List<Entry>>(name, []);

    public Control? Control(string name) => Read<Control?>(name, null);

    public List<List<T>> Generations<T>(string group) => Read<List<List<T>>>("gdg-" + group, []);

    public void AddGeneration<T>(string group, List<T> records)
    {
        var gens = Generations<T>(group);
        gens.Add(records);
        Write("gdg-" + group, gens.TakeLast(Limits[group]).ToList());
    }
}
