# Security Findings

Review date: 2026-12-05. Scope includes application source and routes, app and Sentinel audit implementations, mapping registry, tests, repository artifacts visible to this workspace, and available execution evidence.

## Fixed

- Unauthenticated `POST /api/agents/validate` revealed whether a supplied simulated agent token was valid. It now requires an ADMIN or SOC_ANALYST dashboard session; the API security suite checks unauthenticated access is rejected.
- Failed-login throttling was process-local and could be bypassed by distributing guesses across app workers. Attempts are now reserved transactionally in the shared SQLite database under an HMAC-derived client key.
- The app audit chain had only a SQLite head checkpoint, so an attacker able to edit both the JSONL log and database could rewrite the head. App log writes now include a keyed HMAC head checkpoint using a dedicated `ZT_AUDIT_CHECKPOINT_SECRET`, in addition to the SQLite checkpoint. Verification detects missing, changed, or stale HMAC checkpoints and refuses to append to a legacy log that fails its existing DB anchor.
- App audit appends now use an inter-process file lock as well as thread locking to serialize sequence and checkpoint updates across server workers.
- Sentinel audit uses a separately stored key, HMAC-chained records, and an HMAC-protected head checkpoint. Its test suite covers truncation, tail deletion, and record modification.
- All 26 Sentinel official tool names resolve to local registered capability names. Per-name tests check registry resolution and construct the bridge's corresponding broker request. The closest-capability mappings are explicit policy proxies; they do not claim local execution coverage for missing operation-specific tools.
- Existing step-up code binds the request and credential hash, expires pending approvals, rechecks identity and current policy/threat results, reserves the review transactionally, and prevents repeat execution. Tests cover replay, changed request, token rotation, threat changes, expiry, and concurrent approval.
- MCP tool calls and `/api/broker/request` use the security broker. Sentinel decisions call the app broker. No separate direct mock-tool execution route was found.

## Open / not verified

- Current npm advisory scan is **NOT VERIFIED** because registry access failed. This is not a confirmed vulnerable dependency, but prevents a current dependency clearance claim.
- Git history and whether credentials were committed in a prior revision are **NOT VERIFIED**; Git is unavailable and this workspace has no `.git` metadata.
- Docker and authenticated browser end-to-end behavior are **NOT VERIFIED**.
- A host administrator or compromised app process can read the signing secret and rewrite local audit/checkpoint files. Production should export signed heads to independently administered append-only storage.
- Existing legacy app audit logs migrate to HMAC anchoring on append only after their chain matches the existing SQLite checkpoint. Logs without a valid DB anchor fail closed and require manual recovery; the current checkout contains no production runtime log.

No confirmed critical or high-severity exploitable issue remains in the reviewed app paths. The open verification gaps mean this is not a production-readiness finding.

Credential handling: `.env.example` contains placeholders. Runtime `.env`, Sentinel private key, test databases and audit logs are excluded from the submission package. Rotate any real credential that may have been shared or committed in a previous copy; Git history could not be audited here.
