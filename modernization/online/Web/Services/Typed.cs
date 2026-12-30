using System.Globalization;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Bank.Web;

/// <summary>Days and months from an address or a form. Nothing typed is "", as the use cases want it.</summary>
public static class Typed
{
    /// <summary>2026-01-31 as 20260131; false when it is no day.</summary>
    public static bool Day(string? text, out string day) => Read(text, "yyyy-MM-dd", "yyyyMMdd", out day);

    /// <summary>2026-12 as 202612; false when it is no month.</summary>
    public static bool Month(string? text, out string month) => Read(text, "yyyy-MM", "yyyyMM", out month);

    public static RazorComponentResult Wrong() => new RazorComponentResult<WrongInputPage> { StatusCode = StatusCodes.Status400BadRequest };

    static bool Read(string? text, string typed, string kept, out string value)
    {
        value = "";
        if (string.IsNullOrWhiteSpace(text)) return true;
        if (!DateOnly.TryParseExact(text, typed, CultureInfo.InvariantCulture, DateTimeStyles.None, out var date)) return false;
        value = date.ToString(kept, CultureInfo.InvariantCulture);
        return true;
    }
}
