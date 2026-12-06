using System.Security.Cryptography;
using System.Text.Json;
using vc.Governance;

namespace vc.Agentic.Samples.Delivery;

internal static class Evidence
{
    public static void Check(Transition change, Control control, string directory, string? suiteRoot, bool ontologyDesign)
    {
        string gate = WorkLifecycle.DeliveryGate(change.Kind, change.Target, ontologyDesign);
        string scope = Resolve("scope.json");
        string delivery = Resolve("delivery.json");
        ProjectDeliveryValidator.Validate(gate, scope, delivery, suiteRoot);
        using var baseline = JsonDocument.Parse(File.ReadAllBytes(scope));
        if (baseline.RootElement.GetProperty("suite").GetString() != control.Suite ||
            baseline.RootElement.GetProperty("launch").GetString() != control.Launch)
            throw new InvalidDataException("Baseline belongs to another launch.");
        if (!WorkLifecycle.RequiresIntegrity(change.Kind, change.Target)) return;
        if (gate == "integrated")
        {
            using var result = JsonDocument.Parse(File.ReadAllBytes(delivery));
            if (result.RootElement.GetProperty("candidate").GetString() != control.Receipts["candidate"])
                throw new InvalidDataException("Integration candidate mismatch.");
        }
        string lsi = Resolve("change-set.lsi.json");
        using var manifest = JsonDocument.Parse(File.ReadAllBytes(lsi));
        if (manifest.RootElement.GetProperty("gate").GetString() != "verified" || IntegrityManifestValidator.Validate(lsi).Count != 0)
            throw new InvalidDataException("Expected verified LSI manifest.");

        string Resolve(string name)
        {
            string path = Path.Combine(directory, name);
            if (!control.Digests.TryGetValue(name, out var expected) ||
                Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path))) != expected)
                throw new InvalidDataException($"Unconfirmed evidence bytes for {name}.");
            return path;
        }
    }
}
