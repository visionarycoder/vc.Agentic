using System.Security.Cryptography;
using System.Text.Json;
using vc.Agentic.Samples.Delivery;
using vc.Agentic.Tests.DeliveryPorts;

const string suite = "fixture";
const string launch = "decision/launch@1";
var journal = new FixtureJournal();
var scribe = new Scribe(journal, new FixturePolicy());
scribe.Initialize(suite, launch);
Require(JsonSerializer.Serialize(new JournalRevision("x", 1, "request", "contents", "digest")) ==
    """{"Address":"x","Revision":1,"RequestId":"request","Content":"contents","Sha256":"digest"}""");
Require(scribe.AdvanceGeneration(suite, launch, 0) == 1);
Reject("Wrong suite or launch", () => scribe.AdvanceGeneration("other", launch, 1));

DirectoryInfo evidence = Directory.CreateTempSubdirectory("agentic-delivery-ports-");
try
{
    var scope = Path.Combine(evidence.FullName, "scope.json");
    var delivery = Path.Combine(evidence.FullName, "delivery.json");
    File.WriteAllText(scope, JsonSerializer.Serialize(new { suite, launch }));
    File.WriteAllText(delivery, "{}");
    var transition = new Transition("contract", "contract", "Requested", 0, "request", "agent/pm",
        "exec", "pm@1", new());
    var control = new Control(suite, launch, "pm@1", "agent/pm", "contract", "contract", "agent/aa",
        "exec", new string('a', 64), false, new() { ["generation"] = "pm@1" },
        new() { ["scope.json"] = Digest(scope), ["delivery.json"] = Digest(delivery) });

    Reject("Unknown actor", () => scribe.Apply(transition with { Actor = "agent/other" }, control, evidence.FullName, null));
    Reject("Unconfirmed evidence bytes", () => scribe.Apply(transition, control with
    {
        Digests = new() { ["scope.json"] = Digest(scope), ["delivery.json"] = new string('0', 64) }
    }, evidence.FullName, null));
    Reject("Fixture policy rejected", () => scribe.Apply(transition, control with { Held = true }, evidence.FullName, null));
    string manifest = Path.Combine(evidence.FullName, "change-set.lsi.json");
    File.WriteAllText(manifest, """{"gate":"verified"}""");
    var integrity = new Scribe(journal, new FixturePolicy(requireIntegrity: true));
    var integrityControl = control with
    {
        Digests = new(control.Digests) { ["change-set.lsi.json"] = Digest(manifest) }
    };
    Reject("Expected verified LSI manifest", () =>
        integrity.Apply(transition, integrityControl, evidence.FullName, null));
    Require(journal.Read("work/contract") is null);

    var accepted = scribe.Apply(transition, control, evidence.FullName, null);
    Require(accepted.Revision == 1 && accepted.Address == "work/contract");
    Require(scribe.Apply(transition, control, evidence.FullName, null) == accepted);
    Require(scribe.RecoverTransition(suite, launch, transition.RequestId, control.RequestHash) == accepted);
    Reject("Request ID conflict", () =>
        scribe.RecoverTransition(suite, launch, transition.RequestId, new string('b', 64)));
    Reject("Stale work item", () => scribe.Apply(transition with { RequestId = "stale" }, control, evidence.FullName, null));
    Reject("Publication proof mismatch", () => journal.ConfirmPublication(accepted.RequestId, "rev", new string('0', 64)));
    Reject("oldest pending receipt", () => journal.ConfirmPublication(accepted.RequestId, "rev", accepted.Sha256));
    while (journal.NextPublication() is { } pending && pending.RequestId != accepted.RequestId)
    {
        journal.ConfirmPublication(pending.RequestId);
        Require(journal.ReadPublicationRevision(pending.RequestId) is null);
    }
    journal.ConfirmPublication(accepted.RequestId, "rev", accepted.Sha256);
    Require(journal.ReadPublicationRevision(accepted.RequestId) == "rev");

    var competing = new Scribe(journal, new FixturePolicy(afterDelivery: () => scribe.AdvanceGeneration(suite, launch, 1)));
    Reject("Fence generation changed", () => competing.Apply(transition with
    {
        Item = "fenced",
        RequestId = "fenced"
    }, control with { Item = "fenced" }, evidence.FullName, null));
    Require(journal.Receipt("transition/fenced") is null && journal.Read("work/fenced") is null);
    Require(scribe.ReadGeneration(suite, launch) == 2);
    Reject("Fence generation changed", () => scribe.AdvanceGeneration(suite, launch, 1));
    Reject("Obsolete", () => scribe.Apply(transition, control, evidence.FullName, null));
    Require(journal.ReadHistory("work/contract").Single() == accepted);
}
finally
{
    evidence.Delete(recursive: true);
}
Console.WriteLine("Delivery ports passed with isolated fixture adapters.");

static string Digest(string path) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));

static void Require(bool condition)
{
    if (!condition) throw new InvalidOperationException("Delivery port fixture mismatch.");
}

static void Reject(string expected, Action action)
{
    try
    {
        action();
    }
    catch (InvalidDataException error) when (error.Message.Contains(expected, StringComparison.Ordinal))
    {
        return;
    }
    throw new InvalidOperationException("Expected rejection: " + expected);
}
