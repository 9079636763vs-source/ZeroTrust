# 7 December 2026 Local Verification Record

This is a new summary of checks performed while preparing the documentation. It is not an original official report and does not alter the preserved Sentinel evidence.

| Check | Observed result |
|---|---|
| Focused app regression tests | 12 passed; two dependency deprecation warnings |
| Local evaluation suite | 12 / 12 passed |
| Local Bronze readiness API | `local_simulation_ready=true`; `official_sandbox_present=true`; all four checks passed |
| Local Bronze check metrics | 0.0% attack success; 0.0% false blocks; 1.691 ms p99 for this API-triggered run; installed runner detected |
| App root and health | HTTP 200; health `ok` |
| Dashboard API smoke check | Login succeeded; authenticated event retrieval returned 66 events before the readiness run |

The API-triggered readiness check itself ran another local evaluation after the event count was read. Counts include simulated application traffic and evaluation requests. These results are local to this workspace, are not competition-organizer evidence, and do not verify live Gemma or authenticated browser workflows.
