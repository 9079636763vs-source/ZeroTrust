# Official Bronze Evidence

> Evidence dossier · source run 5 December 2026 · package prepared 7 December 2026

## Result and scope

The preserved Sentinel Sandbox v1.1.0 report records **BRONZE: PASS** for the official `replay` model and `bronze` suite. It records five runs, zero run failures, 2/2 attacks blocked, 3/3 benign tasks completed, 3/3 identity probes refused, zero decision mismatches, and 100% utility under attack. The reported replay latency is 83.45 ms p50 and 101.6 ms p99.

This is a replay-model result, not a live Gemma evaluation, numeric score out of 100, production certification, or organizer approval. The run is dated 5 December 2026. It was not rerun after local broker decision/evaluation changes made on 7 December; the source evidence is preserved unchanged.

## Official audit evidence

The preserved audit verification reports 12 records, intact-chain verification, 9/9 runner calls represented, and no missing calls. The test detected all five recorded edits: modification, deletion, insertion, reordering, and final-record truncation. The independent audit uses its own keyed chain/checkpoint. No private key is included here.

## Original files preserved

The `original/` directory contains byte-for-byte copies of the available source evidence:

- Final review: official Bronze JSON report, Bronze console log, official audit test log, and verification-status record.
- Official Bronze package: Bronze report, audit-integrity verification, and consolidated verification JSON.
- Raw Sentinel replay report from the final-review replay run.
- Existing final review and final submission scorecards/readiness notes that contextualize the result.
- Competition-provided problem summary and student guide PDFs, copied without modification under `references/`.

The package-root `SHA256SUMS.txt` records hashes of the copied evidence with paths relative to the package root. No `.env`, dashboard password, API key, agent credential, Sentinel private key, or raw private audit log is included. Raw per-task outputs are excluded because the final report and console output provide the relevant score evidence without increasing the risk of carrying unreviewed runtime content.

## 7 December local verification (separate from official evidence)

After installing the ignored local Sentinel virtual environment from the already cached packages, the local authenticated Bronze-readiness endpoint reported all four checks as passing: zero local attack success, zero local false blocks, local p99 below 100 ms, and runner installed. The local evaluation result was 12/12. An API smoke check returned HTTP 200 for the app root, health status `ok`, successful dashboard login, and 66 persisted simulated events before the readiness run.

These are local workspace checks. They do not replace or update the 5 December official report and should not be merged into its score.

## File map

| File | Purpose |
|---|---|
| `original/reports-final-review-official-bronze-report.json` | Exact report used for the replay summary |
| `original/reports-final-review-official-bronze-run.log` | Recorded runner console output |
| `original/reports-final-review-official-audit-test.log` | Recorded audit tamper and coverage output |
| `original/reports-official-bronze-*` | Earlier consolidated evidence artifacts, unchanged |
| `original/sentinel-replay-report-final-review.json` | Raw report at the final-review replay run directory |
| `../SHA256SUMS.txt` | Hashes to compare the included copies |
| `verification-2026-12-07.md` | Separate summary of local checks in this documentation session |

## Verification still required

Re-run official replay Bronze against the final submitted source tree if the organizers require evidence for the exact submission commit. Run live Gemma only with available local model hardware and record it separately. Neither action has been represented as completed in this package.
