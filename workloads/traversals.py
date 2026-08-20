import time
import numpy as np
from typing import Dict, Any, List
from adapters.base import BaseDatabaseAdapter
from data.dataset_loader import DatasetLoader

def run_traversal_benchmark(
    adapter: BaseDatabaseAdapter,
    dataset: DatasetLoader,
    iterations: int = 100,
    warmup_count: int = 10
) -> Dict[str, Any]:
    """
    Executes 1-hop, 2-hop, and 3-hop graph traversal queries.
    Measures latency percentiles (p50, p95, p99, mean, stddev) over start nodes.
    """
    print(f"\n[{adapter.display_name}] Starting Multi-Hop Traversal Benchmark (iterations={iterations}, warmup={warmup_count})...")
    sample_nodes = dataset.get_sample_node_ids(n=iterations + warmup_count)
    warmup_nodes = sample_nodes[:warmup_count]
    test_nodes = sample_nodes[warmup_count:]

    results = {
        "platform": adapter.name,
        "display_name": adapter.display_name,
        "iterations": iterations,
        "hops": {}
    }

    hop_methods = [
        (1, adapter.traversal_1hop),
        (2, adapter.traversal_2hop),
        (3, adapter.traversal_3hop),
    ]

    for hop_depth, func in hop_methods:
        print(f"  [{adapter.display_name}] Running {hop_depth}-hop traversal warmup...")
        for node_id in warmup_nodes:
            try:
                func(node_id)
            except Exception as e:
                print(f"    Warmup error at node {node_id}: {e}")

        print(f"  [{adapter.display_name}] Measuring {hop_depth}-hop traversal ({iterations} runs)...")
        latencies_ms: List[float] = []
        counts: List[int] = []

        for node_id in test_nodes:
            t0 = time.perf_counter()
            try:
                cnt = func(node_id)
                t_elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies_ms.append(t_elapsed_ms)
                counts.append(cnt)
            except Exception as e:
                print(f"    Error querying node {node_id}: {e}")
                t_elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies_ms.append(t_elapsed_ms)

        lat_arr = np.array(latencies_ms)
        p50 = float(np.percentile(lat_arr, 50))
        p95 = float(np.percentile(lat_arr, 95))
        p99 = float(np.percentile(lat_arr, 99))
        mean = float(np.mean(lat_arr))
        std = float(np.std(lat_arr))
        min_val = float(np.min(lat_arr))
        max_val = float(np.max(lat_arr))

        results["hops"][f"{hop_depth}_hop"] = {
            "p50_ms": round(p50, 2),
            "p95_ms": round(p95, 2),
            "p99_ms": round(p99, 2),
            "mean_ms": round(mean, 2),
            "std_ms": round(std, 2),
            "min_ms": round(min_val, 2),
            "max_ms": round(max_val, 2),
            "raw_latencies": [round(x, 2) for x in latencies_ms]
        }
        print(f"    -> {hop_depth}-Hop Results: p50={p50:.2f}ms | p95={p95:.2f}ms | p99={p99:.2f}ms | Mean={mean:.2f}ms")

    return results
