# Security Test Matrix

| Area | Test | Actual result | Evidence |
|---|---|---|---|
| Authentication | Missing dashboard session | 401 | `test_auth_and_identity_hardening.py` |
| Authorization | Viewer cannot update policy | 403 | `test_auth_and_identity_hardening.py` |
| Authorization | Analyst cannot change agent status | 403 | `test_auth_and_identity_hardening.py` |
| Agent identity | Missing/invalid/suspended/revoked denied | PASS | `test_agent_token_lifecycle.py` |
| Token lifecycle | Old token denied after rotation | PASS | `test_agent_token_lifecycle.py` |
| Broker | Unauthorized and permission violation blocked | PASS | MCP and threat tests |
| Step-up | Replay denied | PASS | `test_step_up_revalidation_hardening.py` |
| Step-up | Expiry denied | PASS | `test_step_up_revalidation_hardening.py` |
| Step-up | Rotated credential denied | PASS | `test_step_up_revalidation_hardening.py` |
| Audit | Modify/delete/reorder/malformed/append detected | PASS | `test_audit_tamper_matrix.py` |
| Policy | Invalid policy rejected without mutation | PASS | `test_policy_runtime_and_mcp_hardening.py` |
| MCP | Unsupported method, missing identity, unauthorized call | PASS | `test_policy_runtime_and_mcp_hardening.py` |
| Evaluation | 12 cases, 12 passed | PASS | `evaluation-results.json` |
