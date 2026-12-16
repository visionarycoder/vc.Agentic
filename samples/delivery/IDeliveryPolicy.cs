namespace vc.Agentic.Samples.Delivery;

internal interface IDeliveryPolicy
{
    string DeliveryGate(string kind, string target, bool ontologyDesign);
    bool RequiresIntegrity(string kind, string target);
    string CheckTransition(string from, string to, string role, string kind,
        IReadOnlyDictionary<string, string> receipts, bool held, bool ontologyDesign);
    void ValidateDelivery(string stage, string scope, string delivery, string? suiteRoot);
    IReadOnlyList<string> ValidateIntegrity(string manifest);
}
