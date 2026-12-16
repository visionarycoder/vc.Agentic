using vc.Agentic.Samples.Delivery;

namespace vc.Agentic.Tests.DeliveryPorts;

// Accepts only the transitions exercised by this fixture.
internal sealed class FixturePolicy : IDeliveryPolicy
{
    public string DeliveryGate(string kind, string target, bool ontologyDesign) => "ready";
    public bool RequiresIntegrity(string kind, string target) => false;

    public string CheckTransition(string from, string to, string role, string kind,
        IReadOnlyDictionary<string, string> receipts, bool held, bool ontologyDesign)
    {
        if (from != "Absent" || to != "Requested" || role != "PM" || kind != "contract" || held)
            throw new InvalidDataException("Fixture policy rejected the transition.");
        return "agent/pm";
    }

    public void ValidateDelivery(string stage, string scope, string delivery, string? suiteRoot)
    {
        if (stage != "ready" || File.ReadAllText(delivery) != "{}")
            throw new InvalidDataException("Fixture policy rejected the delivery evidence.");
    }

    public IReadOnlyList<string> ValidateIntegrity(string manifest) =>
        throw new InvalidDataException("The fixture has no qualified integrity validator.");
}
