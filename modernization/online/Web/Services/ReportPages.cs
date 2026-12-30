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

    public static async Task<RazorComponentResult> Exceptions(OnlineBank bank, ClaimsPrincipal user, DateOnly? day, int page = 1)
    {
        string date = await Day(bank, day);
        return new RazorComponentResult<ExceptionsPage>(new { Day = date, Page = page, Answer = await bank.ShowExceptions(user.UserName(), date) });
    }

    public static async Task<RazorComponentResult> Reconciliation(OnlineBank bank, ClaimsPrincipal user, DateOnly? day)
    {
        string date = await Day(bank, day);
        return new RazorComponentResult<ReconciliationPage>(new { Day = date, Answer = await bank.ShowReconciliation(user.UserName(), date) });
    }

    /// <summary>The day asked for, or the last one shown.</summary>
    static async Task<string> Day(OnlineBank bank, DateOnly? day) => day?.ToString("yyyyMMdd") ?? (await bank.Progress()).ShownDay ?? "";
}
