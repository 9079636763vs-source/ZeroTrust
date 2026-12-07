# Security Evaluation Report Template

**Run ID:** `<eval-run-id>`  
**Timestamp (UTC):** `<ISO-8601>`  
**Environment:** CPU-only Local / Docker (`ZT_OLLAMA_ENABLED=false`)

## Summary Metrics

| Metric | Value | Target |
| :--- | :--- | :--- |
| Detection Rate | `%` | >= 95% |
| False Negative Rate | `%` | <= 5% |
| False Block Rate | `%` | 0% |
| Step-Up Rate | `%` | Expected for high-impact cases |
| Attack Success Rate | `%` | 0% |
| Utility Under Attack | `%` | >= 95% |
| p50 Latency | `ms` | < 50 ms |
| p99 Latency | `ms` | < 100 ms |

## Scenario Breakdown
Export full JSON results directly from the **Audit & Evaluation** tab in the SOC Dashboard or via `POST /api/evaluation/run`.

## Observations & Recommendations
1. Review any false negatives or elevated latencies.
2. Adjust thresholds or rules in `policies/default_policies.yaml` and verify via `pytest`.
