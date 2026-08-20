import time
import numpy as np
from typing import Dict, Any, List
from adapters.base import BaseDatabaseAdapter

def run_aggregation_benchmark(
    adapter: BaseDatabaseAdapter,
    iterations: int = 100,
    warmup_count: int = 10
) -> Dict[str, Any]:
    """
    Executes Group-by / Count aggregation queries across the entire graph.
    Measures latency percentiles (p50, p95, p99, mean).
    """
    print(f"\n[{adapter.display_name}] Starting Aggregation Benchmark (iterations={iterations})...")
    
    # Warmup
    for _ in range(warmup_count):
        adapter.aggregation_query()

    latencies_ms: List[float] = []
    sample_result = None

    for _ in range(iterations):
        t0 = time.perf_counter()
        res = adapter.aggregation_query()
        t_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(t_ms)
        if sample_result is None:
            sample_result = res

    lat_arr = np.array(latencies_ms)
    p50 = float(np.percentile(lat_arr, 50))
    p95 = float(np.percentile(lat_arr, 95))
    p99 = float(np.percentile(lat_arr, 99))
    mean = float(np.mean(lat_arr))

    print(f"    -> Aggregation: p50={p50:.2f}ms | p95={p95:.2f}ms | Mean={mean:.2f}ms")
    print(f"    -> Sample Aggregation Output: {sample_result}")

    return {
        "platform": adapter.name,
        "display_name": adapter.display_name,
        "aggregation_type": "Group-by developer category (ml_target) count",
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
        "mean_ms": round(mean, 2),
        "sample_output": sample_result,
        "raw_latencies": [round(x, 2) for x in latencies_ms]
    }
