namespace Bank.Web;

/// <summary>Long lists in pages of twenty lines.</summary>
public static class Paging
{
    const int Size = 20;

    public static IEnumerable<T> Of<T>(List<T> all, int page) => all.Skip((Nearest(page, all.Count) - 1) * Size).Take(Size);

    /// <summary>The page itself, or the first or last one when there is no such page.</summary>
    public static int Nearest(int page, int lines) => Math.Clamp(page, 1, Count(lines));

    public static int Count(int lines) => Math.Max(1, (lines + Size - 1) / Size);
}
