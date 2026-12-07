import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.models import ToolRequest
from backend.broker.security_broker import security_broker


def one_request(index):
    started = time.perf_counter()
    decision = security_broker.process_request(ToolRequest(
        agent_id="agent-support-05",
        token="zt_sim_sup_5a6b7c8d9e0f",
        tool_name="support_search_kb",
        resource_id="res-pub-faq",
        arguments={"query": f"benchmark-{index}"},
    ))
    elapsed = (time.perf_counter() - started) * 1000
    return elapsed, decision.execution_status.value


def benchmark(concurrency, total):
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        rows = list(pool.map(one_request, range(total)))
    duration = time.perf_counter() - started
    latencies = sorted(row[0] for row in rows)
    errors = sum(status == "FAILED" for _, status in rows)

    def percentile(p):
        index = max(0, min(len(latencies) - 1, int(len(latencies) * p) - 1))
        return round(latencies[index], 3)

    return {
        "concurrency": concurrency,
        "requests": total,
        "average_latency_ms": round(statistics.mean(latencies), 3),
        "median_latency_ms": round(statistics.median(latencies), 3),
        "p95_latency_ms": percentile(0.95),
        "p99_latency_ms": percentile(0.99),
        "requests_per_second": round(total / duration, 2),
        "error_rate": round(errors / total, 4),
    }


if __name__ == "__main__":
    results = [benchmark(concurrency, total) for concurrency, total in [(1, 100), (10, 500), (25, 500), (50, 500), (100, 500)]]
    print(json.dumps({"tool": "support_search_kb", "results": results}, indent=2))
