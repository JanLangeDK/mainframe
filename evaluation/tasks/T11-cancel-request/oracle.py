"""Reference solution of T11."""
from pathlib import Path


def edit(path: str, *pairs: tuple[str, str]) -> None:
    file = Path("modernization/online") / path
    text = file.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (path, old, text.count(old))
        text = text.replace(old, new)
    file.write_text(text)


edit("App/Models.cs", ("    Completed, Refused, Stopped,", "    Cancelled, AlreadyCancelled, TooLate, Completed, Refused, Stopped,"),
     ("InBatch, Posted, Rejected }", "InBatch, Posted, Rejected, Cancelled }"),
     ("    public string? Reason { get; init; }", "    public string? Reason { get; init; }\n    /// <summary>The business day shown when the request was cancelled.</summary>\n    public string? CancelledOn { get; init; }"))
edit("App/Requests.cs", ("    /// <summary>The first check that fails;", '''    /// <summary>Takes back a request that no business day has taken yet.</summary>
    public Task<Answer<Request>> CancelRequest(string user, string number) => Change((s, keep) =>
    {
        var open = Open(s, user, number);
        if (open.Outcome != Outcome.Found) return open;
        var held = open.Data!;
        if (held.Status == RequestStatus.Cancelled) return new(Outcome.AlreadyCancelled, held);
        if (held.Status != RequestStatus.Pending) return new(Outcome.TooLate, held);
        var cancelled = held with { Status = RequestStatus.Cancelled, CancelledOn = s.ShownDay() };
        s.Requests[number] = cancelled;
        keep();
        return new(Outcome.Cancelled, cancelled);
    });

    /// <summary>The first check that fails;'''),
     ("        if (open.Data is not { } held) return open;", "        if (open.Data is not { } held) return open;\n        if (held.Status == RequestStatus.Cancelled) return new(Outcome.AlreadyCancelled, held);"))
edit("App/BusinessDay.cs", ("(r.Status == RequestStatus.Unused ? r.ShownDay : r.Day)", "(r.Status switch { RequestStatus.Unused => r.ShownDay, RequestStatus.Cancelled => r.CancelledOn, _ => r.Day })"))
edit("Web/Program.cs", ('app.MapPost("/requests/{number}", RequestPages.Send);', 'app.MapPost("/requests/{number}", RequestPages.Send);\napp.MapPost("/requests/{number}/cancel", RequestPages.Cancel);'))
edit("Web/Services/RequestPages.cs", ("    static RedirectHttpResult ToRequest(", '''    public static async Task<RazorComponentResult> Cancel(OnlineBank bank, ClaimsPrincipal user, string number, IFormCollection form) =>
        Page(number, await bank.CancelRequest(user.UserName(), number));

    static RedirectHttpResult ToRequest('''))
edit("Web/Services/Say.cs", ('RequestStatus.Posted => "Posted", _ => "Rejected",', 'RequestStatus.Posted => "Posted", RequestStatus.Cancelled => "Cancelled", _ => "Rejected",'),
     ("        _ => null,\n    };\n\n    public static string Outcome", '        Online.Outcome.Cancelled => "Cancelled. No business day will take it.",\n        _ => null,\n    };\n\n    public static string Outcome'),
     ('        Online.Outcome.AccountInvalid =>', '        Online.Outcome.AlreadyCancelled => "This request was cancelled.",\n        Online.Outcome.TooLate => "Too late: a business day has taken this request.",\n        Online.Outcome.AccountInvalid =>'))
edit("Web/Pages/RequestPage.razor", ('    else if (Answer.Data is { } r) { <RequestFacts Request="r" /> }', '''    else if (Answer.Data is { } r)
    {
        <RequestFacts Request="r" />
        @if (r.Status == RequestStatus.Pending) { <form method="post" action="/requests/@Number/cancel"><AntiforgeryToken /><button>Cancel this request</button></form> }
    }'''))
edit("README.md", ("- No packages:", "- A pending request can be cancelled by its owner or a supervisor, until a business day takes it. Its number stays used.\n- No packages:"))
