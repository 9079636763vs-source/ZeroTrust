# Known Limitations and Verification Gaps

> Competition submission dossier · 7 December 2026

## Product scope

- This is a competition prototype. Agent identities and enterprise records are fixtures; all 26 local tools execute against mock data. There are no live enterprise identity, email, HR, finance, cloud, or security integrations.
- The browser dashboard, API authentication, mock tool executor, and local storage are demonstration components. The project is not production-ready and is not security-cleared for enterprise deployment.
- The local MCP JSON-RPC endpoint and official Sentinel streamable-HTTP bridge are different interfaces. The official bridge maps all 26 tool names to policy capabilities, but some are closest-capability authorization proxies and do not implement the official operation locally.

## Detection and policy

- The baseline threat detector uses explainable rules and patterns. It can miss unseen, paraphrased, context-dependent, or novel attacks and can flag benign content. Published tests do not prove coverage of the organizers' hidden attack set.
- Optional Ollama classification is disabled by default. No live Gemma evaluation was recorded; the official Bronze result uses replay.
- Adaptive trust is bounded and cannot add permissions, but its in-memory state and SQLite state are local and do not represent a distributed enterprise identity-risk service.
- YAML policy is project-specific and has not been evaluated against an external policy engine such as deployed OPA/Rego.

## Audit and storage

- SQLite and local files are single-host persistence. App and Sentinel audits have hash/HMAC controls, but a host administrator or compromised process able to access the keys can rewrite local files and checkpoints. A separately controlled append-only audit/checkpoint service is needed for that threat model.
- App audit migration from a legacy log is fail-closed if the existing SQLite checkpoint does not match. Manual recovery procedures may be needed for a mismatch.
- Synchronous SQLite and audit writes measured multi-second p99 latency at 100 concurrent benchmark workers. The recorded benchmark is a local microbenchmark, not a production capacity test.

## Evidence and verification

- The official Sentinel replay Bronze PASS is dated 5 December 2026 and was not rerun after the 7 December local broker/decision/evaluation changes. Run the official replay against the final submission tree before claiming validation for that exact tree.
- Live Gemma evaluation is **NOT VERIFIED**; valid model infrastructure and credentials were unavailable in the recorded final review.
- Docker build and startup are **NOT VERIFIED**; Docker was unavailable in the recorded review.
- A 7 December dashboard API smoke check passed, but authenticated browser end-to-end workflows remain **NOT VERIFIED**.
- The full recorded app suite (48 passed) and Sentinel suite (528 passed) predate the latest local code changes. Twelve focused app tests passed after those changes; the full suites should be rerun for final release.
- Current npm advisory status is **NOT VERIFIED**; the recorded registry advisory request failed. The Vite production build passed with a large-bundle advisory above its 500 kB guideline.
- Git history and historical secret exposure are **NOT VERIFIED**; the final review could not access Git metadata or the Git executable.
- Existing contest PDFs were inventoried. Their matching Markdown versions were available for content review; PDF text extraction was unavailable in the local tool environment. The source PDFs are copied unchanged as references, not quoted as independently parsed text.

## Suggested next verification

1. Re-run full app and Sentinel suites on the exact submission tree and preserve new logs separately.
2. Re-run official replay Bronze and official audit self-test on that tree; preserve the original 5 December evidence alongside any new run.
3. If hardware and policy permit, run and label live-model evaluation separately from replay.
4. Verify Docker build/start, authenticated browser flows, and the current npm advisory scan in a network-enabled clean environment.
5. Review Git history and rotate any real credential that may have been exposed.
6. For a product beyond the competition prototype, add managed identity/secrets, external policy management, hardened deployment, isolated audit anchoring, and load-tested persistent services.
