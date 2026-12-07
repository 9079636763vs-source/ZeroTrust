# Remaining Issues

1. Official replay Bronze and audit checks pass; live Gemma evaluation and judging-container validation remain outstanding.
2. Docker executable and Docker Compose are unavailable in this environment, so images and health checks remain unverified here.
3. Dashboard demo passwords and signing secret are development defaults and must be replaced outside source control.
4. The benchmark shows substantial latency growth with concurrency on the current synchronous SQLite prototype.
5. The frontend npm audit reports development-dependency advisories when run normally; runtime npm audit reports 0 vulnerabilities.
6. The local 12-case evaluation is not evidence of real-world detection accuracy.
7. Git was unavailable as a repository checkout, so a `bronze-hardening` branch could not be created.
8. Agent token storage remains in-memory for demo fixtures rather than persistent enterprise credential storage.
9. The bundle exceeds 500 KB and may benefit from code splitting.
10. The project remains a functional prototype, not production-ready.
