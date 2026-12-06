using System.Text.Json;

namespace vc.Agentic.Samples.Delivery;

// Produced only by the suite's protected dispatch and observation service.
internal sealed record Control(string Suite, string Launch, string Generation, string Manager,
    string Item, string Kind, string Worker, string Execution, string RequestHash,
    bool Held, Dictionary<string, string> Receipts, Dictionary<string, string> Digests, string? PlanningPurpose = null,
    JsonElement? Assignment = null, ContractArtifact? ContractArtifact = null,
    Dictionary<string, string>? ContractPublications = null, ReleaseArtifact? ReleaseArtifact = null);
