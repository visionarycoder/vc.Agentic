using vc.Ifx.Storage.Sqlite;

namespace vc.Agentic.Samples.Delivery;

internal sealed class IfxDeliveryJournal(SqliteRevisionStore store) : IDeliveryJournal
{
    public void Initialize() => store.Initialize();

    public JournalRevision? Read(string address, long? revision = null) =>
        store.Read(address, revision) is { } record ? ToJournalRevision(record) : null;

    public IReadOnlyList<JournalRevision> ReadHistory(string address) =>
        store.ReadHistory(address).Select(ToJournalRevision).ToArray();

    public JournalRevision? Receipt(string requestId) =>
        store.Receipt(requestId) is { } record ? ToJournalRevision(record) : null;

    public long ReadFence(string fenceAddress) => store.ReadFence(fenceAddress);
    public long AdvanceFence(string fenceAddress, long expectedGeneration) => store.AdvanceFence(fenceAddress, expectedGeneration);

    public JournalRevision Commit(string address, long expectedRevision, string requestId, string content) =>
        ToJournalRevision(store.Commit(address, expectedRevision, requestId, content));

    public JournalRevision CommitIfCurrent(string fenceAddress, long requiredGeneration,
        string address, long expectedRevision, string requestId, string content) =>
        ToJournalRevision(store.CommitIfCurrent(fenceAddress, requiredGeneration, address, expectedRevision, requestId, content));

    public JournalRevision? NextPublication() =>
        store.NextPublication() is { } record ? ToJournalRevision(record) : null;

    public void ConfirmPublication(string requestId) => store.ConfirmPublication(requestId);

    public void ConfirmPublication(string requestId, string destinationRevision, string contentSha256) =>
        store.ConfirmPublication(requestId, destinationRevision, contentSha256);

    public string? ReadPublicationRevision(string requestId) => store.ReadPublicationRevision(requestId);

    private static JournalRevision ToJournalRevision(RecordRevision record) =>
        new(record.Address, record.Revision, record.RequestId, record.Content, record.Sha256);
}
