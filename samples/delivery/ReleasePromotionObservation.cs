using System.Text.Json.Serialization;

namespace vc.Agentic.Samples.Delivery;

internal sealed record ReleasePromotionObservation(string Suite, string Launch, string Generation,
    string Item, long CompletedRevision, string CompletedSha256, string Candidate, string Artifact,
    string ArtifactSha256, string Target, string Authorization,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    Dictionary<string, string>? MigrationProofs = null);
