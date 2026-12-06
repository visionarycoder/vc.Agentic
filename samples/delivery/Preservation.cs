using System.Text.Json;
using System.Text.RegularExpressions;

namespace vc.Agentic.Samples.Delivery;

internal static class Preservation
{
    public static void Check(Transition change, Control control, JsonElement? assignment,
        Dictionary<string, string> previous)
    {
        if (assignment is not JsonElement scope || scope.ValueKind != JsonValueKind.Object ||
            !scope.TryGetProperty("preserve", out var preserved))
            return;

        if (preserved.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("Invalid preserved behavior criteria.");

        foreach (var criterion in preserved.EnumerateObject())
        {
            string key = "preserve/" + criterion.Name;
            if (!control.Receipts.TryGetValue(key, out var verification) ||
                !Regex.IsMatch(verification, @"\A[^@\s]+@[1-9][0-9]*\z"))
                throw new InvalidDataException("Missing independent preservation verification: " + criterion.Name);
            if (change.Target == "Completed" &&
                (!previous.TryGetValue(key, out var accepted) || accepted != verification))
                throw new InvalidDataException("Changed preservation verification: " + criterion.Name);
        }
    }
}
