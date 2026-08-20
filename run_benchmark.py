import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any, List
from tabulate import tabulate

from config import config
from data.dataset_loader import DatasetLoader
from adapters import ADAPTERS, get_adapter
from workloads import (
    run_ingest_benchmark,
    run_traversal_benchmark,
    run_lookup_benchmark,
    run_aggregation_benchmark,
    run_mixed_workload_benchmark,
    run_footprint_benchmark
)
from visualization.plot_results import generate_charts

RESULTS_DIR = Path(__file__).resolve().parent / "results"
RAW_RESULTS_DIR = RESULTS_DIR / "raw"
CHARTS_DIR = RESULTS_DIR / "charts"

def print_banner():
    print("""
================================================================================
          GRAPH DATABASE CLOUD BENCHMARKING SUITE
          CognoDB Cloud vs Neo4j AuraDB vs Memgraph vs FalkorDB vs ArangoDB
================================================================================
    """)

def print_summary_tables(all_results: Dict[str, Any]):
    print("\n" + "="*80)
    print("                    BENCHMARK RESULTS SUMMARY MATRIX")
    print("="*80 + "\n")

    # 1. Ingestion Summary
    ingest_table = []
    for p, res in all_results.items():
        if "ingest" in res:
            ing = res["ingest"]
            ingest_table.append([
                res.get("display_name", p),
                f"{ing.get('nodes_per_sec', 0):,.1f}",
                f"{ing.get('edges_per_sec', 0):,.1f}",
                f"{ing.get('total_wall_clock_load_time_sec', 0):.2f}s"
            ])
    if ingest_table:
        print("[1] DATA INGESTION & LOADING THROUGHPUT")
        print(tabulate(ingest_table, headers=["Platform", "Nodes / sec", "Edges / sec", "Total Wall Clock Time"], tablefmt="github"))
        print("\n")

    # 2. Traversals Summary (p50 and p95)
    traversal_table = []
    for p, res in all_results.items():
        if "traversals" in res:
            tr = res["traversals"]["hops"]
            traversal_table.append([
                res.get("display_name", p),
                f"{tr.get('1_hop', {}).get('p50_ms', 0):.2f} / {tr.get('1_hop', {}).get('p95_ms', 0):.2f}",
                f"{tr.get('2_hop', {}).get('p50_ms', 0):.2f} / {tr.get('2_hop', {}).get('p95_ms', 0):.2f}",
                f"{tr.get('3_hop', {}).get('p50_ms', 0):.2f} / {tr.get('3_hop', {}).get('p95_ms', 0):.2f}"
            ])
    if traversal_table:
        print("[2] GRAPH TRAVERSAL LATENCIES (p50 / p95 in ms)")
        print(tabulate(traversal_table, headers=["Platform", "1-Hop (p50 / p95)", "2-Hop (p50 / p95)", "3-Hop (p50 / p95)"], tablefmt="github"))
        print("\n")

    # 3. Lookups & Aggregations Summary
    lookup_table = []
    for p, res in all_results.items():
        if "lookups" in res and "aggregations" in res:
            lk = res["lookups"]
            agg = res["aggregations"]
            lookup_table.append([
                res.get("display_name", p),
                f"{lk['point_lookup']['p50_ms']:.2f} / {lk['point_lookup']['p95_ms']:.2f}",
                f"{lk['filtered_lookup']['p50_ms']:.2f} / {lk['filtered_lookup']['p95_ms']:.2f}",
                f"{agg['p50_ms']:.2f} / {agg['p95_ms']:.2f}"
            ])
    if lookup_table:
        print("[3] LOOKUPS & AGGREGATIONS (p50 / p95 in ms)")
        print(tabulate(lookup_table, headers=["Platform", "Point Lookup (p50/p95)", "Filtered Lookup (p50/p95)", "Aggregation (p50/p95)"], tablefmt="github"))
        print("\n")

    # 4. Mixed Concurrency Throughput (QPS)
    mixed_table = []
    for p, res in all_results.items():
        if "mixed_workload" in res:
            sw = res["mixed_workload"]["sweeps"]
            mixed_table.append([
                res.get("display_name", p),
                f"{sw.get('1_clients', {}).get('qps', 0):,.1f} QPS ({sw.get('1_clients', {}).get('p95_ms', 0):.1f}ms)",
                f"{sw.get('10_clients', {}).get('qps', 0):,.1f} QPS ({sw.get('10_clients', {}).get('p95_ms', 0):.1f}ms)",
                f"{sw.get('20_clients', {}).get('qps', 0):,.1f} QPS ({sw.get('20_clients', {}).get('p95_ms', 0):.1f}ms)",
                f"{sw.get('40_clients', {}).get('qps', 0):,.1f} QPS ({sw.get('40_clients', {}).get('p95_ms', 0):.1f}ms)",
            ])
    if mixed_table:
        print("[4] MIXED WORKLOAD CONCURRENCY SWEEPS (QPS & p95 Latency)")
        print(tabulate(mixed_table, headers=["Platform", "1 Client", "10 Clients", "20 Clients", "40 Clients"], tablefmt="github"))
        print("\n")

def run_suite(
    target_dbs: List[str],
    workloads: List[str],
    skip_ingest: bool = False,
    iterations: int = 100,
    warmup: int = 10,
    batch_size: int = 5000,
    concurrency_levels: tuple = (1, 10, 20, 40),
    mixed_duration: float = 12.0
) -> Dict[str, Any]:
    print_banner()
    
    # Ensure directories
    RAW_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Load dataset
    dataset = DatasetLoader()

    all_results: Dict[str, Any] = {}
    results_file = RAW_RESULTS_DIR / "benchmark_results.json"
    if results_file.exists():
        try:
            with open(results_file, "r") as f:
                all_results = json.load(f)
        except Exception:
            all_results = {}

    for db_name in target_dbs:
        print(f"\n{'#'*60}\n# RUNNING BENCHMARK ON: {db_name.upper()}\n{'#'*60}")
        adapter = get_adapter(db_name)
        
        try:
            adapter.connect()
            db_res = all_results.get(db_name, {})
            db_res["platform"] = adapter.name
            db_res["display_name"] = adapter.display_name

            # 1. Ingest
            if "ingest" in workloads and not skip_ingest:
                db_res["ingest"] = run_ingest_benchmark(adapter, dataset, batch_size=batch_size)

            # 2. Traversals
            if "traversals" in workloads:
                db_res["traversals"] = run_traversal_benchmark(adapter, dataset, iterations=iterations, warmup_count=warmup)

            # 3. Lookups
            if "lookups" in workloads:
                db_res["lookups"] = run_lookup_benchmark(adapter, dataset, iterations=iterations, warmup_count=warmup)

            # 4. Aggregations
            if "aggregations" in workloads:
                db_res["aggregations"] = run_aggregation_benchmark(adapter, iterations=iterations, warmup_count=warmup)

            # 5. Mixed Workload
            if "mixed" in workloads:
                db_res["mixed_workload"] = run_mixed_workload_benchmark(
                    adapter,
                    dataset,
                    concurrency_levels=concurrency_levels,
                    duration_per_level=mixed_duration,
                    read_ratio=0.8
                )

            # 6. Footprint
            if "footprint" in workloads:
                db_res["footprint"] = run_footprint_benchmark(adapter)

            all_results[db_name] = db_res
            
            # Save progress incrementally
            with open(results_file, "w") as f:
                json.dump(all_results, f, indent=2)

        except Exception as e:
            print(f"[ERROR] Failed benchmarking {db_name}: {e}")
            import traceback
            traceback.print_exc()
        finally:
            adapter.close()

    # Save final JSON results
    with open(results_file, "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n[Results] Saved raw benchmark results to {results_file}")

    # Generate charts
    if len(all_results) > 0:
        generate_charts(all_results, CHARTS_DIR)

    # Print markdown tables summary
    print_summary_tables(all_results)
    
    return all_results

def main():
    parser = argparse.ArgumentParser(description="Graph Database Cloud Benchmarking Suite")
    parser.add_argument("--all", action="store_true", help="Run benchmark across all 5 databases")
    parser.add_argument("--db", type=str, choices=list(ADAPTERS.keys()), help="Target database platform")
    parser.add_argument("--workload", type=str, default="all", choices=["all", "ingest", "traversals", "lookups", "aggregations", "mixed", "footprint"], help="Workload to run")
    parser.add_argument("--skip-ingest", action="store_true", help="Skip data ingestion step")
    parser.add_argument("--iterations", type=int, default=100, help="Number of query iterations")
    parser.add_argument("--warmup", type=int, default=10, help="Number of warmup iterations")
    parser.add_argument("--batch-size", type=int, default=5000, help="Batch size for data ingestion")
    parser.add_argument("--concurrency", type=str, default="1,10,20,40", help="Comma-separated concurrency client tiers")
    parser.add_argument("--duration", type=float, default=12.0, help="Duration in seconds per concurrency tier")
    parser.add_argument("--plot-only", action="store_true", help="Regenerate visualization charts from existing results JSON")

    args = parser.parse_args()

    if args.plot_only:
        results_file = RAW_RESULTS_DIR / "benchmark_results.json"
        if results_file.exists():
            with open(results_file, "r") as f:
                data = json.load(f)
            generate_charts(data, CHARTS_DIR)
            print_summary_tables(data)
        else:
            print("No existing benchmark_results.json found.")
        return

    if args.all:
        target_dbs = ["cognodb", "neo4j", "memgraph", "falkordb", "arangodb"]
    elif args.db:
        target_dbs = [args.db]
    else:
        # Default to all
        target_dbs = ["cognodb", "neo4j", "memgraph", "falkordb", "arangodb"]

    if args.workload == "all":
        workloads = ["ingest", "traversals", "lookups", "aggregations", "mixed", "footprint"]
    else:
        workloads = [args.workload]

    concurrency_levels = tuple(int(x.strip()) for x in args.concurrency.split(","))

    run_suite(
        target_dbs=target_dbs,
        workloads=workloads,
        skip_ingest=args.skip_ingest,
        iterations=args.iterations,
        warmup=args.warmup,
        batch_size=args.batch_size,
        concurrency_levels=concurrency_levels,
        mixed_duration=args.duration
    )

if __name__ == "__main__":
    main()
