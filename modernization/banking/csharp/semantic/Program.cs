// Banking batch jobs, C# semantic modernization. Contract: modernization/banking/CONTRACT.md.
// Usage: Bank JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
using Bank;

string job = args[0];
string data = "", date = "";
var sets = new Dictionary<string, string>();
var files = new Dictionary<string, List<string>>();
for (int i = 1; i < args.Length; i += 2)
{
    string value = args[i + 1];
    string[] pair = value.Split('=', 2);
    switch (args[i])
    {
        case "--data": data = value; break;
        case "--date": date = value; break;
        case "--set": sets[pair[0]] = pair[1]; break;
        case "--file": files[pair[0]] = File.Exists(pair[1]) ? [.. File.ReadAllLines(pair[1])] : []; break;
        default: Console.Error.WriteLine($"unknown option {args[i]}"); return 5;
    }
}
if (!Jobs.All.TryGetValue(job, out var run)) { Console.Error.WriteLine($"unknown job {job}"); return 5; }
var res = run(new JobArgs(new Store(data), date, sets, files));
foreach (var line in res.Log) Console.Error.WriteLine(line);
foreach (var code in res.Abends) Console.Error.WriteLine($"ABEND {code}");
foreach (var step in res.NotExecuted) Console.Error.WriteLine($"NOT EXECUTED {step}");
if (res.Lines.Count > 0) Console.Out.Write(string.Join("\n", res.Lines) + "\n");
return res.Rc;
