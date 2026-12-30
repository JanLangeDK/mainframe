// Report lines in the legacy layouts: COBOL edited PICTUREs with MOVE semantics, trailing blanks dropped.
using System.Text;
using System.Text.RegularExpressions;

namespace Bank;

public static partial class Report
{
    [GeneratedRegex(@"(.)\((\d+)\)")]
    private static partial Regex Repeat();

    /// <summary>Format a value with a PICTURE such as -Z,ZZZ,ZZ9.99, +9(11).99 or .9(5): excess digits are dropped.</summary>
    public static string Edit(decimal value, string picture)
    {
        string pic = Repeat().Replace(picture, m => new string(m.Groups[1].Value[0], int.Parse(m.Groups[2].Value)));
        char sign = pic[0] is '+' or '-' ? pic[0] : ' ';
        string body = sign == ' ' ? pic : pic[1..];
        int places = body.Contains('.') ? body.Length - body.IndexOf('.') - 1 : 0;
        int slots = body.Count(c => c is 'Z' or '9');
        decimal scaled = decimal.Truncate(Math.Abs(value) * Pow10(places)) % Pow10(slots);
        string digits = ((long)scaled).ToString().PadLeft(slots, '0');
        var sb = new StringBuilder();
        if (value < 0 && sign != ' ') sb.Append('-');
        else if (sign == '+') sb.Append('+');
        else if (sign == '-') sb.Append(' ');
        bool significant = false;
        int d = 0;
        foreach (char c in body)
        {
            if (c is 'Z' or '9')
            {
                char digit = digits[d++];
                significant |= digit != '0' || c == '9';
                sb.Append(significant ? digit : ' ');
            }
            else if (c == ',') sb.Append(significant ? ',' : ' ');
            else { significant = true; sb.Append('.'); }
        }
        return sb.ToString();
    }

    static decimal Pow10(int n) => n == 0 ? 1m : 10m * Pow10(n - 1);

    public const string Count = "Z,ZZZ,ZZ9", Amount = "-Z,ZZZ,ZZZ,ZZZ,ZZ9.99", Remainder = "-Z,ZZZ,ZZ9.999999";

    public static string Line(params string[] parts) => string.Concat(parts).TrimEnd();

    public static string Counted(string label, int n) => Line(Text.Pad(label, 20), Edit(n, Count));

    /// <summary>Number of errors after a 30-column label.</summary>
    public static string Errors(string label, int n) => Line(Text.Pad(label, 30), Edit(n, "ZZ,ZZ9"));

    public static string Check(string label, bool ok) => Line(Text.Pad(label, 30), ok ? "PASS" : "FAIL");

    public static string Money(string label, decimal v) => Line(Text.Pad(label, 20), Edit(v, Amount));

    public static string Sub(string label, decimal v) => Line(Text.Pad(label, 20), Edit(v, Remainder));
}
