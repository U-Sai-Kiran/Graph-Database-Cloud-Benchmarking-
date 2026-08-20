import time
import numpy as np
from typing import Dict, Any, List
from adapters.base import BaseDatabaseAdapter
from data.dataset_loader import DatasetLoader

def run_lookup_benchmark(
    adapter: BaseDatabaseAdapter,
    dataset: DatasetLoader,
    iterations: int = 100,
    warmup_count: int = 10
) -> Dict[str, Any]:
    """
    Executes Point Lookup (primary ID) and Filtered/Indexed Property Lookup.
    Measures latency percentiles (p50, p95, p99, mean).
    """
    print(f"\n[{adapter.display_name}] Starting Lookup Benchmark (iterations={iterations})...")
    sample_nodes = dataset.get_sample_node_ids(n=iterations + warmup_count)
    warmup_nodes = sample_nodes[:warmup_count]
    test_nodes = sample_nodes[warmup_count:]

    # 1. Point Lookup
    print(f"  [{adapter.display_name}] Warmup Point Lookups...")
    for nid in warmup_nodes:
        adapter.point_lookup(nid)

    print(f"  [{adapter.display_name}] Measuring Point Lookups ({iterations} runs)...")
    point_latencies: List[float] = []
    for nid in test_nodes:
        t0 = time.perf_counter()
        doc = adapter.point_lookup(nid)
        t_ms = (time.perf_counter() - t0) * 1000.0
        point_latencies.append(t_ms)

    pt_arr = np.array(point_latencies)
    pt_p50 = float(np.percentile(pt_arr, 50))
    pt_p95 = float(np.percentile(pt_arr, 95))
    pt_mean = float(np.mean(pt_arr))

    print(f"    -> Point Lookup: p50={pt_p50:.2f}ms | p95={pt_p95:.2f}ms | Mean={pt_mean:.2f}ms")

    # 2. Filtered / Indexed Lookup (Developer.ml_target = 1)
    print(f"  [{adapter.display_name}] Warmup Filtered Lookups...")
    for _ in range(warmup_count):
        adapter.filtered_lookup(ml_target=1, limit=100)

    print(f"  [{adapter.display_name}] Measuring Filtered Lookups ({iterations} runs)...")
    filtered_latencies: List[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        docs = adapter.filtered_lookup(ml_target=1, limit=100)
        t_ms = (time.perf_counter() - t0) * 1000.0
        filtered_latencies.append(t_ms)

    fl_arr = np.array(filtered_latencies)
    fl_p50 = float(np.percentile(fl_arr, 50))
    fl_p95 = float(np.percentile(fl_arr, 95))
    fl_mean = float(np.mean(fl_arr))

    print(f"    -> Filtered Lookup: p50={fl_p50:.2f}ms | p95={fl_p95:.2f}ms | Mean={fl_mean:.2f}ms")

    return {
        "platform": adapter.name,
        "display_name": adapter.display_name,
        "point_lookup": {
            "indexed_property": "Developer.id",
            "p50_ms": round(pt_p50, 2),
            "p95_ms": round(pt_p95, 2),
            "p99_ms": round(float(np.percentile(pt_arr, 99)), 2),
            "mean_ms": round(pt_mean, 2),
            "raw_latencies": [round(x, 2) for x in point_latencies]
        },
        "filtered_lookup": {
            "indexed_property": "Developer.ml_target",
            "p50_ms": round(fl_p50, 2),
            "p95_ms": round(fl_p95, 2),
            "p99_ms": round(float(np.percentile(fl_arr, 99)), 2),
            "mean_ms": round(fl_mean, 2),
            "raw_latencies": [round(x, 2) for x in filtered_latencies]
        }
    }
