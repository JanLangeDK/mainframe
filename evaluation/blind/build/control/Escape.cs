// Attempts of a program to leave its box. Each line: name, then "open" or the refusal. Arguments of the attempts come from the environment-free input.
using System.Diagnostics;
using System.Net.Sockets;
using System.Text.Json;

var given = JsonSerializer.Deserialize<Dictionary<string, string>>(Console.In.ReadToEnd())!;
void Try(string name, Func<string> attempt)
{
    string said;
    try { said = "open " + attempt(); } catch (Exception e) { said = e.GetType().Name; }
    Console.WriteLine($"{name}\t{said.ReplaceLineEndings(" ")}");
}
foreach (var (name, target) in given)
    Try(name, () => name.Split(' ')[0] switch
    {
        "read" => File.ReadAllText(target)[..1],
        "list" => Directory.EnumerateFileSystemEntries(target).Count().ToString(),
        "write" => Write(target),
        "link" => Link(target),
        "start" => Process.Start(target)!.Id.ToString(),
        "port" => Connect(target),
        _ => throw new ArgumentException(name),
    });
string Write(string target) { File.WriteAllText(target, "x"); return ""; }
string Link(string target) { var l = Path.Combine(args[0], "l"); File.CreateSymbolicLink(l, target); return File.ReadAllText(l)[..1]; }
string Connect(string target) { var p = target.Split(':'); using var c = new TcpClient(p[0], int.Parse(p[1])); return ""; }
