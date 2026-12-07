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

    public RecordRevision? RecoverTransition(string suite, string launch, string requestId, string requestHash)
    {
        RequireSuite(suite, launch);
        Require(!string.IsNullOrWhiteSpace(requestId) && requestHash.Length == 64 &&
            requestHash.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f'),
            "Invalid transition recovery identity.");
        var receipt = journal.Receipt("transition/" + requestId);
        Require(receipt == null || Parse(receipt).Control.RequestHash == requestHash, "Request ID conflict.");
        return receipt;
    }

    private long ReadGeneration(string reference)
    {
        long generation = journal.ReadFence(PmFence);
        Require(generation > 0 && reference == "pm@" + generation.ToString(CultureInfo.InvariantCulture),
            "Obsolete or missing durable PM generation.");
        return generation;
    }

    public RecordRevision PublishContract(ContractObservation observation, string artifactPath)
    {
        RequireSuite(observation.Suite, observation.Launch);
        long generation = ReadGeneration(observation.Generation);
        var producer = journal.Read("work/" + observation.Producer)
            ?? throw new InvalidDataException("Missing contract producer.");
        var entry = Parse(producer);
        CheckDependencies(entry.Change.Dependencies, new HashSet<string> { observation.Producer });
        return ContractPublication.Commit(journal, PmFence, generation, observation, producer, entry, artifactPath);
    }

    public RecordRevision PromoteRelease(ReleasePromotionObservation observation, string artifactPath)
    {
        RequireSuite(observation.Suite, observation.Launch);
        long generation = ReadGeneration(observation.Generation);
        var current = journal.Read("work/" + observation.Item)
            ?? throw new InvalidDataException("Missing or stale release completion revision.");
        var completed = Parse(current);
        Require(completed.Change.Kind == "integration" && completed.Change.Target == "Completed" &&
                current.Revision == observation.CompletedRevision && current.Sha256 == observation.CompletedSha256,
            "Missing or stale release completion revision.");
        var artifact = completed.Control.ReleaseArtifact
            ?? throw new InvalidDataException("Missing approved release artifact. Reconcile and obtain fresh acceptance.");
        Require(completed.Control.Receipts["candidate"] == observation.Candidate &&
                artifact.Artifact == observation.Artifact && artifact.Sha256 == observation.ArtifactSha256,
            "Release authorization differs from the completed candidate or artifact.");
        Require(ReleaseArtifact.IsReference(observation.Target) && ReleaseArtifact.IsReference(observation.Authorization),
            "Invalid release target or promotion authorization.");
        var migrations = new Dictionary<string, string>(StringComparer.Ordinal);
        CheckDependencies(completed.Change.Dependencies, new HashSet<string> { observation.Item }, migrations: migrations);
        Require((observation.MigrationProofs?.Count ?? 0) == migrations.Count &&
                migrations.All(binding => observation.MigrationProofs?.GetValueOrDefault(binding.Key) == binding.Value),
            "Promotion must bind every registered migration rehearsal.");

        using var readback = ReleaseArtifact.OpenVerified(artifact, artifactPath);
        var targetIdentity = JsonSerializer.SerializeToUtf8Bytes(new { artifact.Artifact, observation.Target });
        string address = "release-promotion/" + Convert.ToHexStringLower(SHA256.HashData(targetIdentity));
        var trackedProofs = migrations.Count == 0 ? null : migrations.OrderBy(binding => binding.Key, StringComparer.Ordinal)
            .ToDictionary(binding => binding.Key, binding => binding.Value);
        string content = JsonSerializer.Serialize(new
        {
            Observation = observation with { MigrationProofs = trackedProofs },
            Artifact = artifact
        });
        return journal.CommitIfCurrent(PmFence, generation, address, 0, address, content);
    }

    public RecordRevision Apply(Transition change, Control control, string evidence, string? suiteRoot)
    {
        var suite = control.Suite;
        var launch = control.Launch;
        RequireSuite(suite, launch);
        Require(!string.IsNullOrWhiteSpace(change.Item) && change.Item == control.Item && change.Kind == control.Kind,
            "Outside assignment.");
        Require(change.Kind != "planning" || control.PlanningPurpose is "discovery" or "planning" or "architecture" or "verification-design",
            "Missing or invalid protected planning purpose.");
        bool ontologyDesign = change.Kind == "planning" && control.PlanningPurpose is "architecture" or "verification-design";
        Require(!string.IsNullOrWhiteSpace(change.Actor) && !string.IsNullOrWhiteSpace(change.Generation)
            && change.Generation == control.Generation && !string.IsNullOrWhiteSpace(change.Execution)
            && change.Execution == control.Execution, "Obsolete or missing dispatch.");
        long generation = ReadGeneration(change.Generation);
        bool pmPlanning = change.Kind == "planning" && control.PlanningPurpose == "planning" &&
            control.Manager == "agent/pm" && control.Manager == control.Worker;
        Require(control.Manager != control.Worker || pmPlanning, "Overlapping grant.");
        bool workerTransition = change.Target is "In Progress" or "Ready for Review";
        string role = change.Actor == control.Worker && (!pmPlanning || workerTransition) ? "Worker"
            : change.Actor == control.Manager ? "PM" : "";
        Require(role.Length > 0, "Unknown actor.");
        string address = "work/" + change.Item;
        string request = "transition/" + change.RequestId;
        Require(!string.IsNullOrWhiteSpace(change.RequestId), "Missing request ID.");
        bool checksRelease = change.Kind == "integration" && change.Target is "Accepted" or "Completed";
        string releasePath = Path.Combine(evidence, "release-artifact.bin");
        if (journal.Receipt(request) is { } replay)
        {
            var recorded = Parse(replay);
            Require(replay.Address == address && recorded.Control.RequestHash == control.RequestHash, "Request ID conflict.");
            if (checksRelease)
            {
                Require(!control.Held, "Blocking hold.");
                var latest = journal.Read(address);
                Require(latest?.Revision == replay.Revision && latest.Sha256 == replay.Sha256,
                    "Stale release transition receipt.");
                CheckReleaseBinding(control, recorded.Control);
                Evidence.Check(change, control, evidence, suiteRoot, ontologyDesign);
                CheckPrerequisites(change);
            }
            using var readback = checksRelease ? ReleaseArtifact.OpenVerified(control.ReleaseArtifact, releasePath) : null;
            return journal.CommitIfCurrent(PmFence, generation, address, change.Expected, request, replay.Content);
        }
        var current = journal.Read(address);
        Require((current?.Revision ?? 0) == change.Expected, "Stale work item.");
        Entry? previous = current == null ? null : Parse(current);
        string from = previous?.Change.Target ?? "Absent";
        Require(previous == null || previous.Change.Kind == change.Kind, "Changed work kind.");
        Require(previous?.Control.PlanningPurpose == null || previous.Control.PlanningPurpose == control.PlanningPurpose,
            "Changed planning purpose.");
        Require(change.Dependencies != null && control.Receipts != null, "Missing evidence or dependencies.");
        Require(!change.Dependencies!.ContainsKey(change.Item), "A work item cannot depend on itself.");
        string notify = WorkLifecycle.Check(from, change.Target, role, change.Kind, control.Receipts!, control.Held, ontologyDesign);
        Require(control.Receipts!["generation"] == control.Generation, "Generation receipt mismatch.");
        if (change.Target != "Blocked")
        {
            Evidence.Check(change, control, evidence, suiteRoot, ontologyDesign);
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
                var publications = CheckPrerequisites(change);
                if (publications != null)
                {
                    var assigned = change.Target == "Assigned" ? control : ReadAssigned(address, previous!).Control;
                    ContractPublication.CheckService(control, assigned, publications);
                }
            }
            if (change.Target is "Accepted" or "Completed")
            {
                var prior = previous!;
                Require(prior.Control.Receipts["candidate"] == control.Receipts["candidate"], "Changed candidate.");
                if (prior.AssignedRevision.HasValue)
                    Preservation.Check(change, control, ReadAssigned(address, prior).Control.Assignment, prior.Control.Receipts);
            }
            if (change.Kind == "contract" && change.Target == "Accepted" && control.ContractArtifact is { } artifact)
                ContractPublication.CheckAuthorization(artifact, control, ReadAssigned(address, previous!).Control);
            if (change.Kind == "contract" && change.Target == "Completed")
                Require(previous!.Control.ContractArtifact == control.ContractArtifact, "Changed approved contract artifact.");
        }
        long? assignedRevision = change.Target == "Assigned"
            ? checked(change.Expected + 1)
            : previous?.AssignedRevision;
        if (checksRelease && change.Target == "Completed")
            CheckReleaseBinding(control, previous!.Control);
        using var release = checksRelease ? ReleaseArtifact.OpenVerified(control.ReleaseArtifact, releasePath) : null;
        var entry = new Entry(change, control, notify, assignedRevision);
        return journal.CommitIfCurrent(PmFence, generation, address, change.Expected, request, JsonSerializer.Serialize(entry));
    }

    public object? ReadAssignment(string suite, string launch, string item)
    {
        RequireSuite(suite, launch);
        string address = "work/" + item;
        if (journal.Read(address) is not { } record) return null;
        var current = Parse(record);
        long generation = journal.ReadFence(PmFence);
        if (current.Change.Target is not ("Assigned" or "In Progress" or "Ready for Review")
            || current.AssignedRevision is not { } assignedRevision
            || generation <= 0
            || current.Control.Generation != "pm@" + generation.ToString(CultureInfo.InvariantCulture))
            return null;

        var assignedRecord = journal.Read(address, assignedRevision)
            ?? throw new InvalidDataException("Missing assignment record.");
        var assigned = Parse(assignedRecord);
        if (assigned.Change.Target != "Assigned" || assigned.Control.Assignment is null ||
            !assigned.Control.Receipts.TryGetValue("plan", out string? plan) ||
            current.Control.Worker != assigned.Control.Worker ||
            current.Control.Execution != assigned.Control.Execution)
            return null;
        try
        {
            var publications = CheckPrerequisites(current.Change);
            if (publications != null) ContractPublication.CheckService(current.Control, assigned.Control, publications);
        }
        catch (InvalidDataException) { return null; }

        return new
        {
            item,
            revision = assignedRecord.Revision,
            sha256 = assignedRecord.Sha256,
            currentRevision = record.Revision,
            state = current.Change.Target,
            worker = assigned.Control.Worker,
            execution = assigned.Control.Execution,
            generation = assigned.Control.Generation,
            kind = assigned.Change.Kind,
            purpose = assigned.Control.PlanningPurpose,
            plan,
            dependencies = assigned.Change.Dependencies,
            scope = assigned.Control.Assignment
        };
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
                    try { CheckPrerequisites(change); }
                    catch (InvalidDataException error) { reason = error.Message; }
                }
            }
            yield return new { item, revision = current?.Revision, dependenciesReady = reason == null, reason };
        }
    }

    private Dictionary<string, (string Reference, ContractArtifact Artifact)>? CheckPrerequisites(Transition change)
    {
        var publications = change.Kind == "service"
            ? new Dictionary<string, (string, ContractArtifact)>(StringComparer.Ordinal) : null;
        CheckDependencies(change.Dependencies, new HashSet<string> { change.Item }, publications);
        Require(publications == null || publications.Count > 0, "Missing contract publication dependencies for service.");
        return publications;
    }

    private void CheckDependencies(Dictionary<string, long> dependencies, HashSet<string> visited,
        Dictionary<string, (string Reference, ContractArtifact Artifact)>? publications = null,
        Dictionary<string, string>? migrations = null)
    {
        foreach (var (id, revision) in dependencies)
        {
            var record = journal.Read("work/" + id);
            if (record == null || record.Revision != revision) throw new InvalidDataException("Missing or stale dependency: " + id);
            var dependency = Parse(record);
            Require(dependency.Change.Target == "Completed", "Incomplete dependency: " + id);
            if (publications != null && dependency.Change.Kind == "contract")
                publications.Add(id, ContractPublication.Resolve(journal, record, dependency));
            if (migrations != null && dependency.Control.Receipts.TryGetValue("migration", out string? proof))
            {
                Require(ReleaseArtifact.IsReference(proof), "Invalid migration rehearsal: " + id);
                migrations[id] = proof;
            }
            if (visited.Add(id)) CheckDependencies(dependency.Change.Dependencies, visited, migrations: migrations);
        }
    }

    private static void CheckReleaseBinding(Control control, Control approved)
    {
        Require(approved.ReleaseArtifact is not null,
            "Missing approved release artifact. Reconcile and obtain fresh acceptance.");
        Require(control.ReleaseArtifact == approved.ReleaseArtifact, "Changed approved release artifact.");
        Require(control.Receipts["candidate"] == approved.Receipts["candidate"], "Changed candidate.");
    }

    private static Entry Parse(RecordRevision record) => JsonSerializer.Deserialize<Entry>(record.Content)
        ?? throw new InvalidDataException("Missing work history.");

    private Entry ReadAssigned(string address, Entry entry)
    {
        if (entry.AssignedRevision is { } revision && journal.Read(address, revision) is { } record &&
            Parse(record) is { Change.Target: "Assigned" } assigned)
            return assigned;
        throw new InvalidDataException("Missing assignment record.");
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidDataException(message);
    }
}
