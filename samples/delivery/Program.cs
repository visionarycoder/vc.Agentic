using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.Data.Sqlite;
using vc.Agentic.Samples.Delivery;
using vc.Ifx.Storage.Sqlite;

const int PortableProjectionApplicationId = 0x56435052;

var options = new JsonSerializerOptions { UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    RespectRequiredConstructorParameters = true, RespectNullableAnnotations = true, AllowDuplicateProperties = false };
IDeliveryPolicy policy = new GovernanceDeliveryPolicy();
try
{
    if (args is ["integrity", var manifest])
    {
        var errors = policy.ValidateIntegrity(manifest);
        if (errors.Count > 0) throw new InvalidDataException(string.Join(Environment.NewLine, errors));
        Console.WriteLine("Checked LSI structure.");
        return 0;
    }
    if (args is ["gate", var stage, var scope, var delivery])
    {
        policy.ValidateDelivery(stage, scope, delivery, null);
        Console.WriteLine($"Checked {stage} structure.");
        return 0;
    }
    if (args is ["restore-portable", var target, var planPath, var suiteId, var sourceRevision, var planDigest,
            .. var locations] && locations.Length <= 1)
    {
        byte[] bytes = File.ReadAllBytes(planPath);
        if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != planDigest)
            throw new InvalidDataException("Replay plan digest mismatch.");
        using var document = JsonDocument.Parse(bytes, new JsonDocumentOptions { AllowDuplicateProperties = false });
        var plan = document.RootElement;
        if (plan.GetProperty("schemaVersion").GetInt32() != 1
            || plan.GetProperty("suiteId").GetString() != suiteId
            || plan.GetProperty("revision").GetString() != sourceRevision
            || string.IsNullOrWhiteSpace(sourceRevision) || string.IsNullOrWhiteSpace(suiteId))
            throw new InvalidDataException("Replay plan suite or revision mismatch.");

        PortableArtifacts.Verify(plan, locations.SingleOrDefault());
        string destination = Path.GetFullPath(target);
        string staged = Path.Combine(Path.GetDirectoryName(destination)!, $".portable-projection-{Guid.NewGuid():N}.db");
        using (File.Open(staged, FileMode.CreateNew, FileAccess.Write, FileShare.None)) { }
        try
        {
            using (var projection = new SqliteConnection(new SqliteConnectionStringBuilder
            {
                DataSource = staged, Mode = SqliteOpenMode.ReadWrite, Pooling = false
            }.ToString()))
            {
                projection.Open();
                using (var marker = projection.CreateCommand())
                {
                    marker.CommandText = "PRAGMA application_id = " + PortableProjectionApplicationId.ToString(CultureInfo.InvariantCulture);
                    marker.ExecuteNonQuery();
                }
                IDeliveryJournal store = new IfxDeliveryJournal(new SqliteRevisionStore(projection));
                store.Initialize();
                var seen = new HashSet<string>(StringComparer.Ordinal);
                var streamHeads = new Dictionary<string, string>(StringComparer.Ordinal);
                foreach (var entry in plan.GetProperty("events").EnumerateArray())
                {
                    string content = entry.GetProperty("content").GetString() ?? throw new InvalidDataException("Missing event content.");
                    string id = entry.GetProperty("eventId").GetString() ?? throw new InvalidDataException("Missing event ID.");
                    string address = entry.GetProperty("address").GetString() ?? throw new InvalidDataException("Missing event address.");
                    string hash = entry.GetProperty("sha256").GetString() ?? throw new InvalidDataException("Missing event digest.");
                    long expected = entry.GetProperty("expectedRevision").GetInt64();
                    long resulting = entry.GetProperty("resultingRevision").GetInt64();
                    using var eventDocument = JsonDocument.Parse(content, new JsonDocumentOptions { AllowDuplicateProperties = false });
                    var record = eventDocument.RootElement;
                    if (record.GetProperty("schemaVersion").GetInt32() != 1
                        || record.GetProperty("suiteId").GetString() != suiteId
                        || record.GetProperty("eventId").GetString() != id
                        || record.GetProperty("address").GetString() != address
                        || record.GetProperty("expectedRevision").GetInt64() != expected
                        || record.GetProperty("resultingRevision").GetInt64() != resulting
                        || record.GetProperty("sequence").GetInt64() != resulting
                        || resulting != checked(expected + 1)
                        || Convert.ToHexStringLower(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(content))) != hash)
                        throw new InvalidDataException("Replay event differs from validated plan.");
                    if (record.GetProperty("previousDigest").GetString() != streamHeads.GetValueOrDefault(address)
                        || record.GetProperty("causalEventIds").EnumerateArray().Any(cause => !seen.Contains(cause.GetString()!))
                        || !seen.Add(id))
                        throw new InvalidDataException("Replay event has an invalid predecessor, causal order or duplicate ID.");
                    var receipt = store.Commit(address, expected, id, content);
                    store.ConfirmPublication(receipt.RequestId, sourceRevision, hash);
                    streamHeads[address] = hash;
                }
            }
            // Only a fully replayed read-only projection may appear at the requested path.
            File.Move(staged, destination);
        }
        finally
        {
            File.Delete(staged);
        }
        Console.WriteLine("Restored isolated projection; independent reconciliation and fresh authority required.");
        return 0;
    }
    if (args.Length < 2) throw new ArgumentException("Expected command and database path.");
    using var db = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = args[1],
        Mode = args[0] == "init" ? SqliteOpenMode.ReadWriteCreate : SqliteOpenMode.ReadWrite }.ToString());
    db.Open();
    using (var marker = db.CreateCommand())
    {
        marker.CommandText = "PRAGMA application_id";
        if (marker.ExecuteScalar() is long applicationId && applicationId == PortableProjectionApplicationId
            && args[0] is not ("read" or "history"))
            throw new InvalidDataException("Restored portable projection is read-only.");
    }
    IDeliveryJournal journal = new IfxDeliveryJournal(new SqliteRevisionStore(db));
    var scribe = new Scribe(journal, policy);
    switch (args)
    {
        case ["init", _, var suite, var launch]:
            scribe.Initialize(suite, launch);
            break;
        case ["activate", _, var activeSuite, var activeLaunch, var expected]:
            Console.WriteLine(scribe.AdvanceGeneration(activeSuite, activeLaunch,
                long.Parse(expected, NumberStyles.None, CultureInfo.InvariantCulture)));
            break;
        case ["generation", _, var currentSuite, var currentLaunch]:
            Console.WriteLine(scribe.ReadGeneration(currentSuite, currentLaunch));
            break;
        case ["advance", _, var requestPath, var controlPath, var evidence, .. var roots] when roots.Length <= 1:
            var request = File.ReadAllBytes(requestPath);
            var control = JsonSerializer.Deserialize<Control>(File.ReadAllBytes(controlPath), options) ?? throw new InvalidDataException();
            if (Convert.ToHexStringLower(SHA256.HashData(request)) != control.RequestHash)
                throw new InvalidDataException("Request differs from observed action.");
            var change = JsonSerializer.Deserialize<Transition>(request, options) ?? throw new InvalidDataException();
            Console.WriteLine(JsonSerializer.Serialize(scribe.Apply(change, control, evidence, roots.SingleOrDefault())));
            break;
        case ["recover-transition", _, var recoverySuite, var recoveryLaunch, var requestId, var requestHash]:
            Console.WriteLine(JsonSerializer.Serialize(scribe.RecoverTransition(recoverySuite, recoveryLaunch,
                requestId, requestHash)));
            break;
        case ["read", _, var address]:
            Console.WriteLine(JsonSerializer.Serialize(journal.Read(address)));
            break;
        case ["assignment", _, var assignedSuite, var assignedLaunch, var item] when !string.IsNullOrWhiteSpace(item):
            Console.WriteLine(JsonSerializer.Serialize(scribe.ReadAssignment(assignedSuite, assignedLaunch, item)));
            break;
        case ["publish-contract", _, var observationPath, var artifactPath]:
            var observation = JsonSerializer.Deserialize<ContractObservation>(File.ReadAllBytes(observationPath), options)
                ?? throw new InvalidDataException("Missing contract publication observation.");
            Console.WriteLine(JsonSerializer.Serialize(scribe.PublishContract(observation, artifactPath)));
            break;
        case ["promote-release", _, var promotionPath, var releasePath]:
            var promotion = JsonSerializer.Deserialize<ReleasePromotionObservation>(File.ReadAllBytes(promotionPath), options)
                ?? throw new InvalidDataException("Missing release promotion observation.");
            Console.WriteLine(JsonSerializer.Serialize(scribe.PromoteRelease(promotion, releasePath)));
            break;
        case ["assess", _, .. var items] when items.Length > 0:
            Console.WriteLine(JsonSerializer.Serialize(scribe.Assess(items)));
            break;
        case ["next", _]:
            Console.WriteLine(JsonSerializer.Serialize(journal.NextPublication()));
            break;
        case ["confirm", _, var requestId]:
            journal.ConfirmPublication(requestId);
            break;
        case ["confirm-at", _, var publicationId, var destinationRevision, var contentDigest]:
            journal.ConfirmPublication(publicationId, destinationRevision, contentDigest);
            break;
        case ["publication-revision", _, var publicationId]:
            Console.WriteLine(JsonSerializer.Serialize(journal.ReadPublicationRevision(publicationId)));
            break;
        case ["history", _, var historyAddress]:
            Console.WriteLine(JsonSerializer.Serialize(journal.ReadHistory(historyAddress)));
            break;
        default: throw new ArgumentException("Unknown delivery adapter command.");
    }
    return 0;
}
catch (Exception e) when (e is ArgumentException or IOException or UnauthorizedAccessException or InvalidDataException or JsonException
    or SqliteException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException or System.Data.DBConcurrencyException)
{
    Console.Error.WriteLine("Blocked: " + e.Message);
    return 1;
}
