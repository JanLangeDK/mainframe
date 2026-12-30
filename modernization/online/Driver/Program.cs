// Test program: plays steps of the contract cases on the application, without a web page. One JSON step per line in, one JSON answer per line out.
// Usage: Bank.Driver FOLDER SEED     (scripts/equivalence.py --impl dotnet starts it)
using System.Text.Json;
using System.Text.Json.Nodes;
using Bank.Driver;

var player = new Player(args[0], args[1]);
await player.Create();
while (await Console.In.ReadLineAsync() is { } line)
    Console.WriteLine((await player.Perform(JsonNode.Parse(line)!.AsObject())).ToJsonString());
