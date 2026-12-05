using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using vc.Governance;
using vc.Ifx.Storage.Sqlite;

namespace vc.Agentic.Samples.Delivery;

internal sealed class Scribe(SqliteRevisionStore journal)
{
    public void Initialize(string suite, string launch)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(suite);
        ArgumentException.ThrowIfNullOrWhiteSpace(launch);
        journal.Initialize();
        journal.Commit("suite", 0, "bootstrap", JsonSerializer.Serialize(new { suite, launch }));
        foreach (var package in new[] { "ontology", "discovery" })
            journal.Commit("intake/" + package, 0, "bootstrap/" + package,
                JsonSerializer.Serialize(new { suite, launch, package, owner = "PO" }));
    }

    private const string PmFence = "runtime/pm";

    private void RequireSuite(string suite, string launch)
    {
        Require(journal.Read("suite")?.Content == JsonSerializer.Serialize(new { suite, launch }),
            "Wrong suite or launch.");
        Require(journal.Read("intake/ontology") != null && journal.Read("intake/discovery") != null, "Incomplete setup.");
    }

    public long AdvanceGeneration(string suite, string launch, long expectedGeneration)
    {
        RequireSuite(suite, launch);
        return journal.AdvanceFence(PmFence, expectedGeneration);
    }

    public long ReadGeneration(string suite, string launch)
    {
        RequireSuite(suite, launch);
        return journal.ReadFence(PmFence);
    }

    public RecordRevision Apply(Transition change, Control control, string evidence)
    {
        var suite = control.Suite;
        var launch = control.Launch;
        RequireSuite(suite, launch);
        Require(!string.IsNullOrWhiteSpace(change.Item) && change.Item == control.Item && change.Kind == control.Kind,
            "Outside assignment.");
        Require(!string.IsNullOrWhiteSpace(change.Actor) && !string.IsNullOrWhiteSpace(change.Generation)
            && change.Generation == control.Generation && !string.IsNullOrWhiteSpace(change.Execution)
            && change.Execution == control.Execution, "Obsolete or missing dispatch.");
        long generation = journal.ReadFence(PmFence);
        Require(generation > 0 && change.Generation == "pm@" + generation.ToString(CultureInfo.InvariantCulture),
            "Obsolete or missing durable PM generation.");
        string role = change.Actor == control.Manager ? "PM" : change.Actor == control.Worker ? "Worker" : "";
        Require(role.Length > 0 && control.Manager != control.Worker, "Unknown actor or overlapping grant.");
        string address = "work/" + change.Item;
        string request = "transition/" + change.RequestId;
        Require(!string.IsNullOrWhiteSpace(change.RequestId), "Missing request ID.");
        if (journal.Receipt(request) is { } replay)
        {
            Require(replay.Address == address && Parse(replay).Control.RequestHash == control.RequestHash, "Request ID conflict.");
            return journal.CommitIfCurrent(PmFence, generation, address, change.Expected, request, replay.Content);
        }
        var current = journal.Read(address);
        Require((current?.Revision ?? 0) == change.Expected, "Stale work item.");
        Entry? previous = current == null ? null : Parse(current);
        string from = previous?.Change.Target ?? "Absent";
        Require(previous == null || previous.Change.Kind == change.Kind, "Changed work kind.");
        Require(change.Dependencies != null && control.Receipts != null, "Missing evidence or dependencies.");
        Require(!change.Dependencies!.ContainsKey(change.Item), "A work item cannot depend on itself.");
        string notify = WorkLifecycle.Check(from, change.Target, role, change.Kind, control.Receipts!, control.Held);
        Require(control.Receipts!["generation"] == control.Generation, "Generation receipt mismatch.");
        if (change.Target != "Blocked")
        {
            Evidence.Check(change, control, evidence);
            if (change.Target == "Assigned")
            {
                Require(!string.IsNullOrWhiteSpace(control.Worker), "Missing assigned worker.");
                for (long revision = change.Expected; revision > 0; revision--)
                {
                    var earlier = Parse(journal.Read(address, revision)!);
                    if (earlier.Change.Target == "Assigned")
                        Require(earlier.Control.Execution != control.Execution, "Retired execution identifier.");
                }
            }
            if (from == "Defined" && change.Target == "Assigned")
                Require(previous!.Change.Dependencies.OrderBy(x => x.Key).SequenceEqual(change.Dependencies!.OrderBy(x => x.Key)),
                    "Assignment changed defined dependencies.");
            if (from is "Assigned" or "In Progress" or "Ready for Review" or "Accepted")
            {
                Require(previous!.Control.Worker == control.Worker && previous.Control.Execution == control.Execution
                    && previous.Control.Generation == control.Generation, "Reconcile and reassign first.");
                Require(previous.Change.Dependencies.OrderBy(x => x.Key).SequenceEqual(change.Dependencies!.OrderBy(x => x.Key)),
                    "Dependencies changed during execution.");
            }
            if (change.Target is "Assigned" or "In Progress" or "Ready for Review" or "Accepted" or "Completed")
            {
                CheckDependencies(change.Dependencies!, new HashSet<string> { change.Item });
                if (change.Kind == "service")
                    Require(control.Receipts["publication"] == ContractPublication(change.Dependencies!).Reference,
                        "Publication receipt differs from the accepted contract revisions.");
            }
            if (change.Target is "Accepted" or "Completed")
                Require(previous!.Control.Receipts["candidate"] == control.Receipts["candidate"], "Changed candidate.");
        }
        var entry = new Entry(change, control, notify);
        return journal.CommitIfCurrent(PmFence, generation, address, change.Expected, request, JsonSerializer.Serialize(entry));
    }

    // The PM supplies the already-approved priority order. This read does not reserve or dispatch work.
    public IEnumerable<object> Assess(string[] items)
    {
        foreach (string item in items.Distinct(StringComparer.Ordinal))
        {
            var current = journal.Read("work/" + item);
            string? reason = null;
            if (current == null) reason = "Unknown item";
            else
            {
                var change = Parse(current).Change;
                if (change.Target != "Defined") reason = "State: " + change.Target;
                else
                {
                    try { CheckDependencies(change.Dependencies, new HashSet<string> { item }); }
                    catch (InvalidDataException error) { reason = error.Message; }
                }
            }
            yield return new { item, revision = current?.Revision, dependenciesReady = reason == null, reason };
        }
    }

    private void CheckDependencies(Dictionary<string, long> dependencies, HashSet<string> visited)
    {
        foreach (var (id, revision) in dependencies)
        {
            var record = journal.Read("work/" + id);
            if (record == null || record.Revision != revision) throw new InvalidDataException("Missing or stale dependency: " + id);
            var dependency = Parse(record).Change;
            Require(dependency.Target == "Completed", "Incomplete dependency: " + id);
            if (visited.Add(id)) CheckDependencies(dependency.Dependencies, visited);
        }
    }

    public Publication ContractPublication(Dictionary<string, long> dependencies)
    {
        CheckDependencies(dependencies, new HashSet<string>());
        var contracts = dependencies.OrderBy(pair => pair.Key, StringComparer.Ordinal)
            .Select(pair => journal.Read("work/" + pair.Key)!)
            .Where(record => Parse(record).Change.Kind == "contract")
            .Select(record => new
            {
                record.Address, record.Revision, record.Sha256,
                Destination = journal.ReadPublicationRevision(record.RequestId)
                    ?? throw new InvalidDataException("Missing verified publication for " + record.Address + ".")
            }).ToArray();
        Require(contracts.Length != 0, "Service work requires a published contract.");
        string digest = Convert.ToHexStringLower(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(contracts)));
        return new Publication("publication/" + digest + "@1", contracts.Select(contract => contract.Sha256).ToArray());
    }

    internal sealed record Publication(string Reference, string[] Artifacts);

    private static Entry Parse(RecordRevision record) => JsonSerializer.Deserialize<Entry>(record.Content)
        ?? throw new InvalidDataException("Missing work history.");

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidDataException(message);
    }
}
