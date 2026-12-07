# Security findings from this pass

## High — local dashboard environment is not configured

The existing `.env` fails strong signing-secret validation, so the backend correctly refuses startup. It was left unchanged at the owner's request. `START_APP.bat` now prompts for an owner-chosen dashboard username and password, writes a random signing secret and PBKDF2 hash, and then builds and starts the app.

## Medium — high-concurrency latency remains elevated

The benchmark found synchronous SQLite and full audit-history reads on each append. Bounded audit-tail reads and SQLite WAL/busy-timeout settings reduced this turn's 100-concurrency p99 from 17.14 s to 6.97 s, with 0% errors. Several-second tail latency remains; this is not production-scale evidence.

## Medium — threat detection scope

Detection is deterministic and the optional Ollama prompt is advisory. The local 12-case evaluation is small and simulated; its decision-level 100% precision/recall must not be generalized to real attacks. Novel and obfuscated attacks remain a limitation.

## Low — frontend bundle advisory

The production build succeeds, but its main JavaScript chunk is 622.79 kB minified. This is a performance advisory, not a compilation error.

## Not verified

- Official Sentinel Sandbox v1.1.0 is integrated through its broker contract; replay Bronze and audit integrity checks pass. Live Gemma and container validation remain unverified.
- Docker CLI is unavailable.
- No real enterprise integrations or production deployment were configured.
- Git CLI is unavailable, so a branch and Git diff/status could not be created or reviewed.
