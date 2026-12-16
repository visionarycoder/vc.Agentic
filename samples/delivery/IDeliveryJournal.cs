namespace vc.Agentic.Samples.Delivery;

internal interface IDeliveryJournal
{
    void Initialize();
    JournalRevision? Read(string address, long? revision = null);
    IReadOnlyList<JournalRevision> ReadHistory(string address);
    JournalRevision? Receipt(string requestId);
    long ReadFence(string fenceAddress);
    long AdvanceFence(string fenceAddress, long expectedGeneration);
    JournalRevision Commit(string address, long expectedRevision, string requestId, string content);
    JournalRevision CommitIfCurrent(string fenceAddress, long requiredGeneration,
        string address, long expectedRevision, string requestId, string content);
    JournalRevision? NextPublication();
    void ConfirmPublication(string requestId);
    void ConfirmPublication(string requestId, string destinationRevision, string contentSha256);
    string? ReadPublicationRevision(string requestId);
}
