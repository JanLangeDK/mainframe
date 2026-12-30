using System.Security.Claims;
using Bank.Online;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.AspNetCore.Mvc;

namespace Bank.Web;

/// <summary>What a form sends; a missing field is an empty one.</summary>
public sealed record DraftForm(string? Account, string? Amount, string? To, string? Text)
{
    public Draft Draft => new(Account ?? "", Amount ?? "", To ?? "", Text ?? "");
}

/// <summary>A request: get a number, fill in, check, confirm; or open a number again. Everything after the first step names the number.</summary>
public static class RequestPages
{
    public static async Task<Results<RedirectHttpResult, RazorComponentResult>> List(OnlineBank bank, ClaimsPrincipal user, string? number, RequestStatus? status, int page = 1)
    {
        if (!string.IsNullOrWhiteSpace(number)) return ToRequest(number.Trim().ToUpperInvariant());
        var answer = await bank.ListRequests(user.UserName(), status);
        return new RazorComponentResult<RequestsPage>(new { Refused = answer.Data is null ? answer.Outcome : (Outcome?)null, Status = status, Page = page, Requests = answer.Data });
    }

    public static async Task<Results<RedirectHttpResult, RazorComponentResult>> New(OnlineBank bank, ClaimsPrincipal user, [FromForm] RequestType type)
    {
        if (!Enum.IsDefined(type)) return Typed.Wrong();
        var answer = await bank.NewRequest(user.UserName(), type);
        return answer.Data is { } r ? ToRequest(r.Number) : new RazorComponentResult<RequestsPage>(new { Refused = answer.Outcome });
    }

    public static async Task<RazorComponentResult> Show(OnlineBank bank, ClaimsPrincipal user, string number) =>
        Page(number, await bank.FindRequest(user.UserName(), number));

    /// <summary>Judges what is typed and shows it for confirmation; records nothing.</summary>
    public static async Task<RazorComponentResult> Check(OnlineBank bank, ClaimsPrincipal user, string number, [FromForm] DraftForm form) =>
        Page(number, await bank.CheckRequest(user.UserName(), number, form.Draft), form.Draft);

    /// <summary>Records. Sent again, by reload or after a lost answer, it says that it is recorded already.</summary>
    public static async Task<RazorComponentResult> Send(OnlineBank bank, ClaimsPrincipal user, string number, [FromForm] DraftForm form) =>
        Page(number, await bank.SubmitRequest(user.UserName(), number, form.Draft), form.Draft);

    static RedirectHttpResult ToRequest(string number) => TypedResults.Redirect($"/requests/{Uri.EscapeDataString(number)}");

    static RazorComponentResult Page(string number, Answer<Request> answer, Draft? typed = null) =>
        new RazorComponentResult<RequestPage>(new { Number = number, Answer = answer, Typed = typed });
}
