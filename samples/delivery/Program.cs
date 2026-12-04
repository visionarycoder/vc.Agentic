using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.Data.Sqlite;
using vc.Agentic.Samples.Delivery;
using vc.Ifx.Storage.Sqlite;

var options = new JsonSerializerOptions { UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    RespectRequiredConstructorParameters = true, RespectNullableAnnotations = true, AllowDuplicateProperties = false };
try
{
    if (args is ["integrity", var manifest])
    {
        var errors = IntegrityManifestValidator.Validate(manifest);
        if (errors.Count > 0) throw new InvalidDataException(string.Join(Environment.NewLine, errors));
        Console.WriteLine("Checked LSI structure.");
        return 0;
    }
    if (args is ["gate", var stage, var scope, var delivery])
    {
        ProjectDeliveryValidator.Validate(stage, scope, delivery);
        Console.WriteLine($"Checked {stage} structure.");
        return 0;
    }
    if (args.Length < 2) throw new ArgumentException("Expected command and database path.");
    using var db = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = args[1],
        Mode = args[0] == "init" ? SqliteOpenMode.ReadWriteCreate : SqliteOpenMode.ReadWrite }.ToString());
    db.Open();
    var journal = new SqliteRevisionStore(db);
    var scribe = new Scribe(journal);
    switch (args)
    {
        case ["init", _, var suite, var launch]:
            scribe.Initialize(suite, launch);
            break;
        case ["advance", _, var requestPath, var controlPath, var evidence]:
            var request = File.ReadAllBytes(requestPath);
            var control = JsonSerializer.Deserialize<Control>(File.ReadAllBytes(controlPath), options) ?? throw new InvalidDataException();
            if (Convert.ToHexStringLower(SHA256.HashData(request)) != control.RequestHash)
                throw new InvalidDataException("Request differs from observed action.");
            var change = JsonSerializer.Deserialize<Transition>(request, options) ?? throw new InvalidDataException();
            Console.WriteLine(JsonSerializer.Serialize(scribe.Apply(change, control, evidence)));
            break;
        case ["read", _, var address]:
            Console.WriteLine(JsonSerializer.Serialize(journal.Read(address)));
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
        default: throw new ArgumentException("Expected init, advance, assess, read, next, confirm, integrity or gate.");
    }
    return 0;
}
catch (Exception e) when (e is ArgumentException or IOException or InvalidDataException or JsonException
    or SqliteException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException or System.Data.DBConcurrencyException)
{
    Console.Error.WriteLine("Blocked: " + e.Message);
    return 1;
}
