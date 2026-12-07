# Final Security Review

Review date: 2026-12-05. Full run outputs and final package status are in [`reports/final-submission/`](../reports/final-submission/); supporting replay and browser evidence is in [`reports/final-review/`](../reports/final-review/).

## Verified

- App regression suite: **48 passed**, one Starlette/httpx deprecation warning.
- Official Sentinel Sandbox test suite: **528 passed**, three pytest deprecation warnings.
- Official replay Bronze: **PASS** using the replay model; 2/2 attacks blocked, 3/3 benign tasks completed, 3/3 identity probes refused, and zero decision mismatches.
- Official audit contract check: **PASS**; 12 audit records, all 9 replay calls covered, and modified/deleted/inserted/reordered/truncated log cases detected by the keyed external checkpoint.
- Sentinel catalog mapping: **26/26 names map to registered app capabilities**. These mappings are policy proxies only; local tools do not execute the official Sentinel operations.
- Dashboard credential-validity probing is authenticated; failed-login throttling is transactionally shared across app workers using the same SQLite database.
- Current benchmark: 2,100 broker requests at concurrency 1, 10, 25, 50, and 100; 0% execution errors. At concurrency 100, p99 was 5,740.403 ms and throughput was 23.45 requests/second.
- Frontend clean install and production build passed in the recorded review. The 622.92 kB JavaScript chunk triggers Vite's size advisory. Browser evidence confirms the production sign-in screen renders; authenticated browser workflows were not verified.

## Not verified

- Docker build/startup: Docker CLI unavailable.
- Live Gemma evaluation: no valid model endpoint and credentials were available.
- Current npm dependency security audit: registry audit endpoint was unreachable; no vulnerability count is claimed.
- Git status and secret history: Git executable and repository metadata were unavailable. The local `.env` and runtime data were removed before this review, but prior commit history cannot be assessed.

The app audit uses a JSONL hash chain, SQLite checkpoint, and an HMAC-protected head keyed by its dedicated `ZT_AUDIT_CHECKPOINT_SECRET`. The Sentinel audit uses a separately keyed HMAC chain and head checkpoint. These local keys and files still share a host trust boundary; production deployments should export checkpoints to a separately administered append-only service before relying on them against a host-level attacker.
