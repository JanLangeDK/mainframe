// The words of the contract for codes of the batch, and the way enums are written.
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Bank.Online;

public static class Words
{
    public static readonly JsonSerializerOptions Json = new() { Converters = { new JsonStringEnumConverter(JsonNamingPolicy.SnakeCaseLower, allowIntegerValues: false) }, PropertyNameCaseInsensitive = true };

    /// <summary>For files written by people: a missing or empty value is an error.</summary>
    public static readonly JsonSerializerOptions Strict = new(Json) { RespectNullableAnnotations = true, RespectRequiredConstructorParameters = true };

    public static string Of(Enum value) => JsonNamingPolicy.SnakeCaseLower.ConvertName(value.ToString());

    public static string AccountType(string code) => code == "S" ? "savings" : "current";

    public static string AccountStatus(string code) => code switch { "A" => "active", "F" => "frozen", _ => "closed" };

    public static string CustomerStatus(string code) => code == "A" ? "active" : "exited";

    public static string BatchType(RequestType type) => type switch { RequestType.Transfer => "XFR", RequestType.Deposit => "DEP", _ => "WDL" };

    public static string? Stage(string code) => code switch
    {
        "OPENED" => "opened", "POSTING" => "posting_stopped", "POSTED" => "posted", "INTEREST" => "interest_stopped", "INTDONE" => "ready_to_close",
        "RESTORE" => "restore_stopped", _ => null,
    };

    /// <summary>Reason of a refusal by the batch rules (Rules.OperationsRefusal).</summary>
    public static string Refusal(string text) => text switch
    {
        _ when text.StartsWith("NOT AFTER LAST COMPLETED") => "not_after_last_completed",
        _ when text.StartsWith("A MONTH END WOULD BE SKIPPED") => "month_end_skipped",
        _ when text.StartsWith("A DAY IS IN PROGRESS") => "day_in_progress",
        _ when text.StartsWith("DATE IS NOT THE DAY IN PROGRESS") => "not_the_day_in_progress",
        _ => text.ToLowerInvariant(),
    };
}
