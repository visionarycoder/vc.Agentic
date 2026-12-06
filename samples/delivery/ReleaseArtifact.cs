using System.Security.Cryptography;
using System.Text.RegularExpressions;

namespace vc.Agentic.Samples.Delivery;

internal sealed record ReleaseArtifact(string Artifact, string Sha256)
{
    private const string Segment = "[a-z0-9][a-z0-9.-]*";

    public static bool IsReference(string value) =>
        Regex.IsMatch(value, @"\A" + Segment + "(?:/" + Segment + @")*@[1-9][0-9]*\z");

    public static FileStream OpenVerified(ReleaseArtifact? artifact, string path)
    {
        if (artifact is null)
            throw new InvalidDataException("Missing release artifact.");
        if (!IsReference(artifact.Artifact) || !Regex.IsMatch(artifact.Sha256, @"\A[0-9a-f]{64}\z"))
            throw new InvalidDataException("Invalid approved release artifact.");

        var file = new FileInfo(path);
        if (!file.Exists || file.LinkTarget != null)
            throw new InvalidDataException("Missing protected release artifact bytes.");
        for (var directory = file.Directory; directory != null; directory = directory.Parent)
            if (directory.LinkTarget != null)
                throw new InvalidDataException("Release artifact requires a protected direct path.");

        var readback = file.OpenRead();
        try
        {
            if (Convert.ToHexStringLower(SHA256.HashData(readback)) != artifact.Sha256)
                throw new InvalidDataException("Release artifact bytes differ from the approved digest.");
            return readback;
        }
        catch
        {
            readback.Dispose();
            throw;
        }
    }
}
