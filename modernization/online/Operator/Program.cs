// The commands of the operator, the person at this computer (CONTRACT.md, "Operator"). They may run while the web program runs.
using Bank.Online;

const string Usage = """
    Usage: Bank.Operator COMMAND [--data FOLDER]
      status            what is completed, shown and in progress
      day YYYYMMDD      a business day: every waiting request, posting, interest, checks, publishing
      restart YYYYMMDD  goes on with a day that stopped
      publish YYYYMMDD  shows a completed day that is not shown yet
      archive           old requests leave the current list
      access FILE       replaces the access list (format: seed/access.json)
    Exit: 0 done | 2 refused or stopped | 5 wrong use
    """;
string folder = StateFile.UsualFolder;
var words = args.ToList();
if (words.IndexOf("--data") is var at and >= 0 && at + 1 < words.Count)
{
    folder = words[at + 1];
    words.RemoveRange(at, 2);
}
var bank = new OnlineBank(new StateFile(folder));
Func<Task<Answer<DayNote>>>? command = words switch
{
    ["day", var date] => () => bank.RunBusinessDay(date),
    ["restart", var date] => () => bank.RestartBusinessDay(date),
    ["publish", var date] => () => bank.PublishDay(date),
    ["archive"] => bank.ArchiveRequests,
    ["access", var file] when File.Exists(file) => async () => await bank.SetAccess(await OnlineBank.ReadAccess(file)),
    ["status"] => () => Task.FromResult(new Answer<DayNote>(Outcome.Shown)),
    _ => null,
};
if (command is null) { Console.Error.WriteLine(Usage); return 5; }
if (!await bank.Ready()) { Console.Error.WriteLine($"no bank that can be read in {folder}; the web program makes one when it starts"); return 2; }
var answer = await command();
if (answer.Outcome != Outcome.Shown) Console.WriteLine($"{Words.Of(answer.Outcome)} {answer.Data?.Text}".TrimEnd());
var now = await bank.Progress();
Console.WriteLine($"last completed {now.LastCompleted ?? "none"}, shown {now.ShownDay ?? "none"}, in progress {now.InProgress ?? "none"} {now.Stage}".TrimEnd());
return answer.Outcome is Outcome.Completed or Outcome.Shown ? 0 : 2;
