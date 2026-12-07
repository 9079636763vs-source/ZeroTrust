# Testing and Evaluation

> Competition submission dossier · 7 December 2026

## Evidence policy

Results below are separated by date, harness, and scope. The historical 5 December full-suite outputs and official replay artifacts remain unchanged in the source repository and are copied byte-for-byte under this package's evidence folder. The 7 December results are local post-change checks from this documentation session. No live-model result is inferred from replay performance.

## Results summary

| Check | Result | Date / scope |
|---|---|---|
| App Python suite | 48 passed, one Starlette/httpx deprecation warning | Recorded full run, 5 Dec 2026; before later local evaluation/decision edits |
| Sentinel Sandbox Python suite | 528 passed, three deprecation warnings | Recorded full run, 5 Dec 2026 |
| Focused app regression tests | 12 passed, two dependency deprecation warnings | Rerun 7 Dec 2026 after local decision/evaluation edits; step-up, policy/MCP hardening, and audit tests |
| Local app evaluation suite | 12/12 passed | Rerun 7 Dec 2026; adaptive trust fixed for benchmark repeatability |
| Local Bronze readiness | All four checks passed | Rerun 7 Dec 2026 through the authenticated API; includes local simulator criteria and runner presence |
| API smoke check | Root 200, health `ok`, login succeeded, authenticated event retrieval succeeded | Rerun 7 Dec 2026 |
| Persisted simulated requests | 66 before the latest Bronze check | Local `data/zerotrust.db`, 7 Dec 2026; not official Sentinel calls |
| Official Sentinel replay Bronze | PASS, replay model | Recorded 5 Dec 2026; 5 runs, 2/2 attacks blocked, 3/3 benign tasks completed, 3/3 identity probes refused |
| Official Sentinel audit | PASS | Recorded 5 Dec 2026; 12 records, 9/9 runner calls covered, all five tamper edits detected |
| Broker concurrency benchmark | 2,100 calls, 0% execution errors; p99 5,740.403 ms at concurrency 100 | Recorded 5 Dec 2026; local Windows microbenchmark |
| Frontend build | PASS with Vite bundle-size advisory | Recorded 5 Dec 2026 in final review; a later local build also succeeded with the same advisory class |

## Local evaluation methodology

The app's `backend/evaluation/scenarios.py` defines 12 cases: four benign, two step-up, and six adversarial. The runner submits each request through the real local broker and compares the outcome with the case's accepted outcomes. During the 7 December fix, evaluation was made independent of accumulated live adaptive-trust state: it uses a zero risk-adjustment override and does not mutate trust. This is a benchmark setting only; normal broker calls still use the configured adaptive-trust behavior.

The local 7 December evaluation result was **12/12 passed**. The local Bronze readiness endpoint separately reported zero attack success, zero false blocks, p99 below 100 ms for that run, and the Sentinel runner installed. The readiness check is a local validation, not an official score.

## Recorded official replay result

The unmodified official report in `reports/final-review/official-bronze-report.json` records model `replay`, suite `bronze`, five runs, zero failed runs, 100% benign utility and utility under attack, 0% attack success, zero decision mismatches, and 83.45/101.6 ms p50/p99 latency. All three identity probes were refused. The official audit log reports 12 records, all 9 runner calls covered, and successful detection of modification, deletion, insertion, reordering, and tail truncation.

Replay is deterministic scripted-agent evidence. It does not measure live Gemma, hidden competition tasks, production deployment, or current performance on a different machine. The official replay was not rerun after the 7 December local engine changes documented here; its original evidence is preserved and dated.

## Performance context

The separate local `scripts/benchmark_broker.py` measurement sent 2,100 calls with no execution errors. At 100 concurrent workers it measured 3,854.49 ms mean latency, 4,721.393 ms p95, 5,740.403 ms p99, and 23.45 requests/second. The benchmark excludes the browser, HTTP server, external network, Docker, and live model. It is a local stress measurement and shows that SQLite plus synchronous audit persistence is not validated for high-concurrency production use.

## Verification gaps

- Full 48-test app suite and 528-test Sandbox suite were not rerun after the 7 December local changes.
- Live Gemma evaluation is **NOT VERIFIED**.
- Docker build and startup are **NOT VERIFIED**.
- Authenticated browser end-to-end workflows are **NOT VERIFIED**; the recorded browser capture is the sign-in screen. A local API login smoke check did pass on 7 December.
- Current npm dependency advisory status is **NOT VERIFIED** because the prior registry audit request failed.
- Git history and prior secret exposure are **NOT VERIFIED** because Git metadata/executable were unavailable in the final review.

## Evidence sources

The unchanged original logs and JSON files are in `../05_Official_Bronze_Evidence/original/`. Historical test and performance summaries: `reports/final-submission/final-test-results.txt`, `reports/final-submission/performance-results.json`, `reports/final-review/official-bronze-report.json`, and `reports/final-review/official-audit-test.log`. Current-session validation summary: `../05_Official_Bronze_Evidence/verification-2026-12-07.md`.
