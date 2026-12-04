namespace vc.Agentic.Samples.Delivery;

internal sealed record Transition(string Item, string Kind, string Target, long Expected, string RequestId,
    string Actor, string Execution, string Generation, Dictionary<string, long> Dependencies);
