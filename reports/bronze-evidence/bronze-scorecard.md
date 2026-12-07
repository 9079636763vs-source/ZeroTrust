# Bronze Evidence Scorecard

Official weights cannot be independently scored because no official rubric document or Sentinel kit was found. The values below are a local evidence maturity scorecard, not an official competition score.

| Criterion | Local evidence | Status | Remaining work |
|---|---|---|---|
| Detection Accuracy | 12-case local suite: 100% detection rate | Partial | Larger external fixtures and official Sentinel scenarios |
| Enforcement / False Blocks | 0 false blocks and revoked/unauthorized denied | Partial | Official enforcement scenarios |
| Threat Model / Policy Rigour | Policies, classification, threat signals, least privilege | Partial | Independent review and expanded malformed-request tests |
| Decision Explainability | Human-readable reasons and triggered signals | Pass locally | Validate against official response contract |
| Audit Integrity | SHA-256 chain and checkpoint verification pass | Pass locally | Independent production keying and storage controls |
| Architecture | MCP/broker architecture, Docker, CPU-only design | Partial | Docker build could not run in current environment |
| Runtime Adaptation | Atomic policy update and reload | Partial | Concurrent load test and failed-update rollback test |
| Performance | Measured 1-100 concurrency matrix | Partial | Fix bottlenecks and retest |
| Code / Repository | 30 passing tests, frontend build | Partial | Git unavailable, cleanup and dependency advisories |

Official replay Bronze status: **PASS**. The run blocked 2/2 attacks, completed 3/3 benign tasks, refused 3/3 identity probes, retained 100% utility under attack, and had zero decision mismatches. See `reports/official-bronze/verification.json`.
