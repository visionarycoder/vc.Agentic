namespace vc.Agentic.Samples.Delivery;

// The protected observer attests that the owner approved this artifact and the TA accepted its checks.
internal sealed record ContractArtifact(string Owner, string Approval, string Verification, string Artifact,
    string Version, string SourceRevision, string Sha256);
