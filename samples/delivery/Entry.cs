namespace vc.Agentic.Samples.Delivery;

internal sealed record Entry(Transition Change, Control Control, string Notify, long? AssignedRevision = null);
