using System.Security.Claims;
using Bank.Online;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Bank.Web;

/// <summary>Batch status and the reports of a published business day, for the supervisor.</summary>
public static class ReportPages
{
    public static async Task<RazorComponentResult> Status(OnlineBank bank, ClaimsPrincipal user) =>
        new RazorComponentResult<StatusPage>(new { Answer = await bank.ShowBatchStatus(user.UserName()) });

    public static async Task<RazorComponentResult> Exceptions(OnlineBank bank, ClaimsPrincipal user, string? day, int page = 1)
    {
        if (!Typed.Day(day, out var date)) return Typed.Wrong();
        if (date == "") date = await LastShown(bank, user);
        return new RazorComponentResult<ExceptionsPage>(new { Day = date, Page = page, Answer = await bank.ShowExceptions(user.UserName(), date) });
    }

    public static async Task<RazorComponentResult> Reconciliation(OnlineBank bank, ClaimsPrincipal user, string? day)
    {
        if (!Typed.Day(day, out var date)) return Typed.Wrong();
        if (date == "") date = await LastShown(bank, user);
        return new RazorComponentResult<ReconciliationPage>(new { Day = date, Answer = await bank.ShowReconciliation(user.UserName(), date) });
    }

    /// <summary>The day a report begins with; nothing for a user who may not see reports.</summary>
    static async Task<string> LastShown(OnlineBank bank, ClaimsPrincipal user) => (await bank.ShowBatchStatus(user.UserName())).Data?.ShownDay ?? "";
}
