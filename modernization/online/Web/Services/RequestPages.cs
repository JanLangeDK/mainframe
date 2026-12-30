using System.Security.Claims;
using Bank.Online;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Bank.Web;

/// <summary>Requests by number, read only.</summary>
public static class RequestPages
{
    public static Results<RedirectHttpResult, RazorComponentResult> Find(string? number) =>
        string.IsNullOrWhiteSpace(number) ? new RazorComponentResult<FindRequestPage>() : TypedResults.Redirect($"/requests/{Uri.EscapeDataString(number.Trim().ToUpperInvariant())}");

    public static async Task<RazorComponentResult> Show(OnlineBank bank, ClaimsPrincipal user, string number) =>
        new RazorComponentResult<RequestPage>(new { Number = number, Answer = await bank.FindRequest(user.UserName(), number) });
}
