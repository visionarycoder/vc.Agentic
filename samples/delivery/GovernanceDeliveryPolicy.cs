using vc.Governance;

namespace vc.Agentic.Samples.Delivery;

internal sealed class GovernanceDeliveryPolicy : IDeliveryPolicy
{
    public string DeliveryGate(string kind, string target, bool ontologyDesign) =>
        WorkLifecycle.DeliveryGate(kind, target, ontologyDesign);

    public bool RequiresIntegrity(string kind, string target) => WorkLifecycle.RequiresIntegrity(kind, target);

    public string CheckTransition(string from, string to, string role, string kind,
        IReadOnlyDictionary<string, string> receipts, bool held, bool ontologyDesign) =>
        WorkLifecycle.Check(from, to, role, kind, receipts, held, ontologyDesign);

    public void ValidateDelivery(string stage, string scope, string delivery, string? suiteRoot) =>
        ProjectDeliveryValidator.Validate(stage, scope, delivery, suiteRoot);

    public IReadOnlyList<string> ValidateIntegrity(string manifest) => IntegrityManifestValidator.Validate(manifest);
}
