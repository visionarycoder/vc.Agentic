using System.Security.Cryptography;
using System.Text;
using vc.Agentic.Samples.Delivery;

namespace vc.Agentic.Tests.DeliveryPorts;

// Test-only storage for the single serialized writer.
internal sealed class FixtureJournal : IDeliveryJournal
{
    private readonly Dictionary<string, List<JournalRevision>> records = new();
    private readonly Dictionary<string, JournalRevision> receipts = new();
    private readonly Dictionary<string, long> fences = new();
    private readonly HashSet<string> acknowledged = new();
    private readonly Dictionary<string, string> publications = new();

    public void Initialize() { }

    public JournalRevision? Read(string address, long? revision = null) =>
        ReadHistory(address).LastOrDefault(record => revision is null || revision == record.Revision);

    public IReadOnlyList<JournalRevision> ReadHistory(string address) =>
        records.TryGetValue(address, out var history) ? history.ToArray() : [];

    public JournalRevision? Receipt(string requestId) => receipts.GetValueOrDefault(requestId);
    public long ReadFence(string fenceAddress) => fences.GetValueOrDefault(fenceAddress);

    public long AdvanceFence(string fenceAddress, long expectedGeneration)
    {
        if (ReadFence(fenceAddress) != expectedGeneration)
            throw new InvalidDataException("Fence generation changed.");
        return fences[fenceAddress] = checked(expectedGeneration + 1);
    }

    public JournalRevision Commit(string address, long expectedRevision, string requestId, string content)
    {
        if (Receipt(requestId) is { } receipt)
        {
            if (receipt.Address != address || receipt.Revision != expectedRevision + 1 || receipt.Content != content)
                throw new InvalidDataException("Request ID conflict.");
            return receipt;
        }
        if ((Read(address)?.Revision ?? 0) != expectedRevision)
            throw new InvalidDataException("Record revision changed.");

        var record = new JournalRevision(address, checked(expectedRevision + 1), requestId, content,
            Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(content))));
        if (!records.TryGetValue(address, out var history))
            records[address] = history = new();
        history.Add(record);
        receipts.Add(requestId, record);
        return record;
    }

    public JournalRevision CommitIfCurrent(string fenceAddress, long requiredGeneration,
        string address, long expectedRevision, string requestId, string content)
    {
        if (ReadFence(fenceAddress) != requiredGeneration)
            throw new InvalidDataException("Fence generation changed.");
        return Commit(address, expectedRevision, requestId, content);
    }

    public JournalRevision? NextPublication() =>
        receipts.Values.FirstOrDefault(record => !acknowledged.Contains(record.RequestId));

    public void ConfirmPublication(string requestId) => Acknowledge(requestId);

    public void ConfirmPublication(string requestId, string destinationRevision, string contentSha256)
    {
        if (GetReceipt(requestId).Sha256 != contentSha256 ||
            (publications.TryGetValue(requestId, out var saved) && saved != destinationRevision))
            throw new InvalidDataException("Publication proof mismatch.");
        Acknowledge(requestId);
        publications[requestId] = destinationRevision;
    }

    public string? ReadPublicationRevision(string requestId) => publications.GetValueOrDefault(requestId);
    private JournalRevision GetReceipt(string requestId) => Receipt(requestId) ?? throw new InvalidDataException("Missing receipt.");

    private void Acknowledge(string requestId)
    {
        if (!acknowledged.Contains(requestId) && NextPublication()?.RequestId != requestId)
            throw new InvalidDataException("Confirm the oldest pending receipt first.");
        acknowledged.Add(requestId);
    }
}
