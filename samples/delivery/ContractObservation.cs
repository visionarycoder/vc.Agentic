namespace vc.Agentic.Samples.Delivery;

// The protected observer independently retrieves the published bytes and stages them alongside this observation.
internal sealed record ContractObservation(string Suite, string Launch, string Generation, string Producer,
    long ProducerRevision, string ProducerSha256, string Retrieval, string PublishGrant, string Readback);
