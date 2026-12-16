namespace vc.Agentic.Samples.Delivery;

// Keep the serialized receipt shape and property order stable for existing callers.
internal sealed record JournalRevision(string Address, long Revision, string RequestId, string Content, string Sha256);
