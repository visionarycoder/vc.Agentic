using System.Security.Cryptography;
using System.Text.Json;

namespace vc.Agentic.Samples.Delivery;

internal static class PortableArtifacts
{
    public static void Verify(JsonElement plan, string? directory)
    {
        bool indexed = plan.TryGetProperty("artifacts", out var artifactIndex);
        if (!indexed && (plan.GetProperty("proposals").GetArrayLength() != 0 ||
                         plan.GetProperty("checkpoints").GetArrayLength() != 0))
            throw new InvalidDataException("Regenerate the replay plan to resolve proposal and checkpoint artifacts.");
        var required = indexed
            ? artifactIndex.EnumerateArray().Select(value => value.GetString()).ToHashSet(StringComparer.Ordinal)
            : new HashSet<string?>(StringComparer.Ordinal);
        foreach (var entry in plan.GetProperty("events").EnumerateArray())
        {
            using var record = JsonDocument.Parse(entry.GetProperty("content").GetString()!,
                new JsonDocumentOptions { AllowDuplicateProperties = false });
            foreach (var artifact in record.RootElement.GetProperty("artifactRefs").EnumerateArray())
            {
                string? digest = artifact.GetProperty("sha256").GetString();
                if (!indexed) required.Add(digest);
                else if (!required.Contains(digest))
                    throw new InvalidDataException("Artifact missing from the replay plan.");
            }
        }
        if (required.Count == 0) return;
        if (directory == null || !Path.IsPathFullyQualified(directory))
            throw new InvalidDataException("Supply the absolute protected recovery artifact directory.");
        for (DirectoryInfo? parent = new(directory); parent != null; parent = parent.Parent)
            if (!parent.Exists || parent.LinkTarget != null)
                throw new InvalidDataException("Recovery artifacts require a real directory.");
        foreach (string? digest in required)
        {
            if (digest == null || digest.Length != 64 || digest.Any(c => c is not (>= '0' and <= '9' or >= 'a' and <= 'f')))
                throw new InvalidDataException("Invalid replay artifact digest.");
            var artifact = new FileInfo(Path.Combine(directory, digest));
            if (!artifact.Exists || artifact.LinkTarget != null)
                throw new InvalidDataException("Missing replay artifact " + digest);
            using var stream = artifact.OpenRead();
            if (Convert.ToHexStringLower(SHA256.HashData(stream)) != digest)
                throw new InvalidDataException("Changed replay artifact " + digest);
        }
    }
}
