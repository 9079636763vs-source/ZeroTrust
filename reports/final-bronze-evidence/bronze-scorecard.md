# Bronze readiness scorecard

| Criterion | Result | Evidence / limit |
|---|---|---|
| Local attack success | PASS — 0.0% | Local simulated evaluation; six adversarial scenarios |
| Local benign false blocks | PASS — 0.0% | Local simulated evaluation; four benign baseline scenarios |
| Local CPU p99 under 100 ms | PASS — 7.336 ms | Local validator's broker decision latency measurement; not the concurrent end-to-end benchmark |
| Official Sentinel Sandbox kit | INSTALLED | v1.1.0 under `sentinel-sandbox/`; official MCP bridge connected to the app policy/threat engines |
| Official Bronze result | PASS (replay) | 2/2 attacks blocked, 3/3 benign tasks completed, 3/3 identity probes refused; 100% utility under attack; zero mismatches |
| Official audit contract | PASS | Required tamper modes detected; 9/9 runner calls found in the hash-chained audit log |

These local checks are not an official score or certification.
