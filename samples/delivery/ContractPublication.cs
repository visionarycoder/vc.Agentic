using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using vc.Ifx.Storage.Sqlite;

namespace vc.Agentic.Samples.Delivery;

internal sealed record ContractPublication(ContractObservation Observation, ContractArtifact Artifact)
{
    private const string Prefix = "contract-publication/";
    private const string Slug = "[a-z0-9][a-z0-9.-]*";
    private const string Address = Slug + "(?:/" + Slug + ")*";

    public static void CheckAuthorization(ContractArtifact artifact, Control accepted, Control assigned)
    {
        Require(Regex.IsMatch(artifact.Owner, @"\Aagent/aa/" + Address + @"\z") &&
                ScopeString(assigned.Assignment, "owner") == artifact.Owner,
            "Contract approval must come from the assigned owning Application Architect.");
        Require(artifact.Approval == accepted.Receipts["approvals"] &&
                artifact.Verification == accepted.Receipts["independentVerification"] &&
                artifact.Approval != artifact.Verification, "Contract approval or independent verification mismatch.");
        Require(Regex.IsMatch(artifact.Artifact, @"\A" + Address + @"@[1-9][0-9]*\z") &&
                Token(artifact.Version) && Token(artifact.SourceRevision) &&
                Regex.IsMatch(artifact.Sha256, @"\A[0-9a-f]{64}\z"), "Invalid approved contract artifact.");
    }

    public static RecordRevision Commit(SqliteRevisionStore journal, string fence, long generation,
        ContractObservation observation, RecordRevision producer, Entry entry, string artifactPath)
    {
        Require(entry.Change.Item == observation.Producer && entry.Change.Kind == "contract" &&
                entry.Change.Target == "Completed" &&
                producer.Revision == observation.ProducerRevision &&
                producer.Sha256 == observation.ProducerSha256, "Missing or stale contract producer revision.");
        var artifact = entry.Control.ContractArtifact ?? throw new InvalidDataException("No approved contract artifact.");
        Require(Reference(observation.PublishGrant) && Reference(observation.Readback) &&
                observation.PublishGrant != observation.Readback && Token(observation.Retrieval),
            "Missing authorized publication or independent readback.");
        using var bytes = File.OpenRead(artifactPath);
        Require(Convert.ToHexStringLower(SHA256.HashData(bytes)) == artifact.Sha256,
            "Published contract bytes differ from the approved digest.");
        string address = PublicationAddress(artifact);
        string content = JsonSerializer.Serialize(new ContractPublication(observation, artifact));
        return journal.CommitIfCurrent(fence, generation, address, 0, address, content);
    }

    // Uses the exact producer revision already checked by the work dependency resolver.
    public static (string Reference, ContractArtifact Artifact) Resolve(SqliteRevisionStore journal,
        RecordRevision producer, Entry entry)
    {
        var artifact = entry.Control.ContractArtifact
            ?? throw new InvalidDataException("Missing contract publication authorization: " + entry.Change.Item);
        string address = PublicationAddress(artifact);
        var record = journal.Read(address)
            ?? throw new InvalidDataException("Missing contract publication: " + entry.Change.Item);
        var published = JsonSerializer.Deserialize<ContractPublication>(record.Content)
            ?? throw new InvalidDataException("Invalid contract publication: " + entry.Change.Item);
        Require(record.Revision == 1 && published.Observation.Producer == entry.Change.Item && published.Artifact == artifact &&
                published.Observation.ProducerRevision == producer.Revision &&
                published.Observation.ProducerSha256 == producer.Sha256 &&
                published.Observation.Suite == entry.Control.Suite && published.Observation.Launch == entry.Control.Launch,
            "Stale contract publication: " + entry.Change.Item);
        return (record.Address + "@" + record.Revision.ToString(CultureInfo.InvariantCulture), artifact);
    }

    public static void CheckService(Control observation, Control assigned,
        Dictionary<string, (string Reference, ContractArtifact Artifact)> published)
    {
        if (observation.ContractPublications is not { } bindings || published.Count == 0 || bindings.Count != published.Count)
            throw new InvalidDataException("Missing contract publication bindings for service assignment.");
        string? primary = observation.Receipts.GetValueOrDefault("publication");
        string? owner = ScopeString(assigned.Assignment, "owner");
        Require(primary == assigned.Receipts.GetValueOrDefault("publication") &&
                published.Values.Any(proof => proof.Reference == primary && proof.Artifact.Owner == owner),
            "Service publication receipt must match its owning component's contract.");
        if (assigned.Assignment is not { ValueKind: JsonValueKind.Object } scope ||
            !scope.TryGetProperty("inputs", out var inputs) || inputs.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("Missing contract artifact inputs for service assignment.");
        foreach (var (id, proof) in published)
        {
            Require(bindings.GetValueOrDefault(id) == proof.Reference &&
                    assigned.ContractPublications?.GetValueOrDefault(id) == proof.Reference &&
                    inputs.TryGetProperty(proof.Artifact.Artifact, out var digest) &&
                    digest.ValueKind == JsonValueKind.String && digest.GetString() == proof.Artifact.Sha256,
                "Service contract publication or approved artifact input mismatch: " + id);
        }
    }

    private static string PublicationAddress(ContractArtifact artifact) => Prefix + artifact.Artifact.Replace('@', '/');

    private static string? ScopeString(JsonElement? value, string key) =>
        value is { ValueKind: JsonValueKind.Object } scope && scope.TryGetProperty(key, out var field) &&
        field.ValueKind == JsonValueKind.String ? field.GetString() : null;

    private static bool Token(string value) => !string.IsNullOrEmpty(value) && !value.Any(char.IsWhiteSpace);

    private static bool Reference(string value) => Regex.IsMatch(value, @"\A[^@\s]+@[1-9][0-9]*\z");

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidDataException(message);
    }
}
