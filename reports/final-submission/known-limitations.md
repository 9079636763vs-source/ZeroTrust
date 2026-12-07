# Known Limitations

- Official Bronze PASS is based on the recorded Sentinel replay model, not live Gemma.
- No production Docker runtime or authenticated browser workflow was verified.
- npm's current advisory audit could not reach the registry; dependency vulnerability status is NOT VERIFIED.
- Git history and prior credential exposure are NOT VERIFIED because Git metadata and the Git command are unavailable.
- SQLite and synchronous audit persistence yield multi-second p99 latency at 100 concurrent benchmark workers.
- Official tool mappings cover all names and route authorization via registered capabilities, but some operations are closest-capability proxies without local operation-specific execution.
- The app audit HMAC uses a dedicated `ZT_AUDIT_CHECKPOINT_SECRET`. Local audit storage does not defend against a host administrator or compromised process with access to that secret. Export checkpoints to separately administered append-only storage for that threat model.
- A legacy app log without an HMAC checkpoint is anchored only after its full chain matches the existing SQLite checkpoint. Missing or mismatched legacy DB checkpoints fail closed.
- The frontend build succeeds but its 622.92 kB minified JavaScript bundle triggers Vite's 500 kB advisory.
