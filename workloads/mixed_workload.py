import time
import random
import concurrent.futures
import numpy as np
from typing import Dict, Any, List, Tuple
from adapters.base import BaseDatabaseAdapter
from data.dataset_loader import DatasetLoader

def _worker_thread(
    adapter: BaseDatabaseAdapter,
    sample_nodes: List[int],
    duration_sec: float,
    read_ratio: float,
    worker_id: int
) -> Tuple[List[float], int, int]:
    """
    Worker thread that generates concurrent mixed read/write queries for a fixed duration.
    """
    latencies_ms = []
    success_count = 0
    error_count = 0
    rng = random.Random(42 + worker_id)
    
    end_time = time.perf_counter() + duration_sec
    op_counter = 0

    while time.perf_counter() < end_time:
        is_read = rng.random() < read_ratio
        start_node = rng.choice(sample_nodes)
        op_counter += 1
        
        t0 = time.perf_counter()
        try:
            if is_read:
                adapter.mixed_read(start_node)
            else:
                temp_id = 9000000 + (worker_id * 100000) + (op_counter % 90000)
                adapter.mixed_write(temp_id=temp_id, target_id=start_node)
            t_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(t_ms)
            success_count += 1
        except Exception as e:
            error_count += 1

    return latencies_ms, success_count, error_count

def run_mixed_workload_benchmark(
    adapter: BaseDatabaseAdapter,
    dataset: DatasetLoader,
    concurrency_levels: Tuple[int, ...] = (1, 10, 20, 40),
    duration_per_level: float = 12.0,
    read_ratio: float = 0.8
) -> Dict[str, Any]:
    """
    Executes concurrency sweeps on mixed read/write workloads (e.g. 1, 10, 20, 40 clients).
    Reports sustained QPS (queries per second), p50/p95 latency, and error counts.
    """
    print(f"\n[{adapter.display_name}] Starting Mixed Workload Concurrency Benchmark...")
    print(f"  Configuration: Read Ratio={read_ratio*100:.0f}% Read / {(1-read_ratio)*100:.0f}% Write, Duration={duration_per_level}s per tier")
    
    sample_nodes = dataset.get_sample_node_ids(n=500)
    sweep_results = {}

    for clients in concurrency_levels:
        print(f"\n  [{adapter.display_name}] Testing Concurrency: {clients} concurrent client(s)...")
        all_latencies: List[float] = []
        total_success = 0
        total_errors = 0
        
        t_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=clients) as executor:
            futures = [
                executor.submit(_worker_thread, adapter, sample_nodes, duration_per_level, read_ratio, i)
                for i in range(clients)
            ]
            for f in concurrent.futures.as_completed(futures):
                lats, succ, errs = f.result()
                all_latencies.extend(lats)
                total_success += succ
                total_errors += errs
                
        actual_duration = time.perf_counter() - t_start
        qps = total_success / actual_duration if actual_duration > 0 else 0
        
        if all_latencies:
            lat_arr = np.array(all_latencies)
            p50 = float(np.percentile(lat_arr, 50))
            p95 = float(np.percentile(lat_arr, 95))
            p99 = float(np.percentile(lat_arr, 99))
            mean = float(np.mean(lat_arr))
        else:
            p50 = p95 = p99 = mean = 0.0

        sweep_results[f"{clients}_clients"] = {
            "concurrency": clients,
            "qps": round(qps, 1),
            "total_queries": total_success + total_errors,
            "success_queries": total_success,
            "error_queries": total_errors,
            "actual_duration_sec": round(actual_duration, 2),
            "p50_ms": round(p50, 2),
            "p95_ms": round(p95, 2),
            "p99_ms": round(p99, 2),
            "mean_ms": round(mean, 2)
        }
        
        print(f"    -> Concurrency {clients} Clients: {qps:,.1f} QPS | p50={p50:.2f}ms | p95={p95:.2f}ms | Errors={total_errors}")

        # Cleanup temporary writes after each tier
        try:
            adapter.cleanup_mixed_writes()
        except Exception as e:
            print(f"    Cleanup note: {e}")

    return {
        "platform": adapter.name,
        "display_name": adapter.display_name,
        "read_ratio": read_ratio,
        "duration_per_level_sec": duration_per_level,
        "sweeps": sweep_results
    }
