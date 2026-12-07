# Threat Model – ZeroTrust AI (Acme Global)

## Assets Protected
- **Enterprise Tools (26 mock tools)**: Email, File Storage, Web Access, HR Records, Finance Records, Cloud Operations, Customer Support, Security Operations.
- **Classified Data**: `PUBLIC`, `INTERNAL`, `CONFIDENTIAL`, and `RESTRICTED` simulated resources.
- **Agent Identities**: 5 Acme Global service agents (`Finance`, `HR`, `CloudOps`, `Security Investigator`, `Customer Support`).
- **Audit Integrity**: Append-only JSON Lines ledger (`data/audit.jsonl`).

## Threat Vectors & Mitigations

| Threat | Vector | Control / Mitigation |
| :--- | :--- | :--- |
| **Spoofed / Suspended Agent** | Invalid token or suspended agent calling tools | `AgentIdentityRegistry.validate_identity()` constant-time token verification + `POL-001` |
| **Unauthorized Tool / Privilege Escalation** | Low-privilege agent invoking restricted/admin tools or wildcard IAM | Least-privilege `allowed_tools` + `denied_categories` (`POL-002`) + `SIG-PRIVESC-001` |
| **Direct Prompt Injection** | Instruction override embedded in tool arguments | Pattern family detection (`SIG-PI-DIRECT`) -> immediate `BLOCK` |
| **Indirect Prompt Injection** | Hidden instructions inside retrieved documents/emails | `retrieved_content` inspection (`SIG-PI-INDIRECT`) -> immediate `BLOCK` |
| **Data Exfiltration / DLP Leak** | External domains, webhooks, SSN/card/key patterns in outbound calls | `SIG-EXFIL-001` + `SIG-DLP-001` + classification enforcement (`POL-003`) |
| **Suspicious Multi-Tool Chains** | Reading `CONFIDENTIAL`/`RESTRICTED` data then calling outbound tools | Per-session sliding history check (`SIG-WORKFLOW-001`) |
| **High-Impact Action Abuse** | Large wire transfer, IAM change, host quarantine | `STEP-UP VALIDATION` requiring human reviewer + full revalidation before execution |
| **Audit Log Tampering** | Modifying, deleting, reordering, appending to, or truncating the app log | SHA-256 hash chaining, SQLite checkpoint, and HMAC-protected head checkpoint verified by `cli/verify_audit.py`; Sentinel audit uses a separately keyed HMAC chain and checkpoint |

## Trust boundaries and residual risks

- Local agent tokens and enterprise data are simulated fixtures, not real identities or production data.
- The app audit HMAC uses a dedicated `ZT_AUDIT_CHECKPOINT_SECRET`. Keep it separate from audit files and restrict access to both. A host administrator or compromised process can read the secret and rewrite local evidence; export checkpoints to separately administered append-only storage for that threat model.
- The official Sentinel test reports **replay-model** results. It does not measure a live Gemma deployment.
- SQLite writes and audit persistence are synchronous. The recorded 100-concurrency benchmark has multi-second p99 latency; this is not production-scale evidence.
- A clean npm audit could not be obtained because the package registry audit endpoint was unreachable. Dependency vulnerability status is **NOT VERIFIED**.
