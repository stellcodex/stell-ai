# Archive integration contract
Stage consistent SQLite snapshots locally before any upload. Use a dedicated
private Drive folder and least-privilege credentials supplied outside the repo.
The future uploader must verify remote content against the local SHA-256,
persist upload receipts, retry transient errors with backoff, and never delete
the local copy merely because an upload returned success.
No Drive uploader, encryption, automatic schedule, retention policy or remote
restore is implemented yet. Keep the staging directory private. Monitor disk
space and orphaned snapshots. Do not archive production data without approval.
