import os
import json
from pathlib import Path
from typing import Dict, Any, List
import matplotlib.pyplot as plt
import numpy as np

# Set clean aesthetic style
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Segoe UI, Helvetica, Arial, sans-serif'
plt.rcParams['axes.edgecolor'] = '#cbd5e1'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = {
    "cognodb": "#6366f1",    # Indigo
    "neo4j": "#0ea5e9",      # Sky Blue
    "memgraph": "#10b981",   # Emerald
    "falkordb": "#f59e0b",   # Amber
    "arangodb": "#ec4899",   # Pink
}

DISPLAY_NAMES = {
    "cognodb": "CognoDB Cloud",
    "neo4j": "Neo4j AuraDB",
    "memgraph": "Memgraph",
    "falkordb": "FalkorDB",
    "arangodb": "ArangoDB",
}

def generate_charts(results: Dict[str, Any], output_dir: Path) -> List[str]:
    """
    Generates high-resolution visualization charts from benchmark JSON results.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_files = []

    platforms = list(results.keys())
    display_labels = [DISPLAY_NAMES.get(p, p) for p in platforms]
    colors = [PALETTE.get(p, "#64748b") for p in platforms]

    # 1. Ingest Throughput Chart
    try:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        node_rates = [results[p]["ingest"]["nodes_per_sec"] for p in platforms]
        rel_rates = [results[p]["ingest"]["edges_per_sec"] for p in platforms]
        
        x = np.arange(len(platforms))
        width = 0.35
        
        rects1 = ax1.bar(x - width/2, node_rates, width, label='Nodes / sec', color='#4f46e5', alpha=0.9)
        rects2 = ax1.bar(x + width/2, rel_rates, width, label='Relationships / sec', color='#06b6d4', alpha=0.9)
        
        ax1.set_title('Data Ingestion Throughput (Higher is Better)', fontsize=13, fontweight='bold', pad=12)
        ax1.set_ylabel('Throughput (records / sec)', fontsize=11)
        ax1.set_xticks(x)
        ax1.set_xticklabels(display_labels, rotation=15, ha='right', fontsize=10)
        ax1.legend(frameon=True)
        ax1.grid(axis='y', linestyle='--', alpha=0.5)

        # Wall clock time
        wall_times = [results[p]["ingest"]["total_wall_clock_load_time_sec"] for p in platforms]
        bars = ax2.bar(x, wall_times, color=colors, alpha=0.85, width=0.55)
        ax2.set_title('Total Ingestion Wall-Clock Time (Lower is Better)', fontsize=13, fontweight='bold', pad=12)
        ax2.set_ylabel('Total Load Time (seconds)', fontsize=11)
        ax2.set_xticks(x)
        ax2.set_xticklabels(display_labels, rotation=15, ha='right', fontsize=10)
        ax2.grid(axis='y', linestyle='--', alpha=0.5)
        for bar in bars:
            yval = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2, yval + 0.5, f"{yval:.1f}s", ha='center', va='bottom', fontsize=9, fontweight='semibold')

        plt.tight_layout()
        chart_path = output_dir / "ingest_throughput.png"
        plt.savefig(chart_path, dpi=300)
        plt.close()
        generated_files.append(str(chart_path))
    except Exception as e:
        print(f"[Plotting] Ingest chart error: {e}")

    # 2. Multi-Hop Traversal Latency (1-hop, 2-hop, 3-hop)
    try:
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        hops = ["1_hop", "2_hop", "3_hop"]
        hop_titles = ["1-Hop Traversal Latency", "2-Hop Traversal Latency", "3-Hop Traversal Latency"]

        for idx, (hop_key, hop_title) in enumerate(zip(hops, hop_titles)):
            ax = axes[idx]
            p50_vals = [results[p]["traversals"]["hops"][hop_key]["p50_ms"] for p in platforms]
            p95_vals = [results[p]["traversals"]["hops"][hop_key]["p95_ms"] for p in platforms]
            
            x = np.arange(len(platforms))
            w = 0.35
            ax.bar(x - w/2, p50_vals, w, label='p50 (Median)', color='#3b82f6', alpha=0.9)
            ax.bar(x + w/2, p95_vals, w, label='p95 (Tail)', color='#ef4444', alpha=0.9)
            
            ax.set_title(hop_title, fontsize=12, fontweight='bold', pad=10)
            ax.set_ylabel('Latency (ms)', fontsize=10)
            ax.set_xticks(x)
            ax.set_xticklabels(display_labels, rotation=20, ha='right', fontsize=9)
            ax.legend(frameon=True, fontsize=9)
            ax.grid(axis='y', linestyle='--', alpha=0.5)

        plt.suptitle("Graph Traversal Latency Comparison (Lower is Better)", fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        chart_path = output_dir / "traversal_latency.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        generated_files.append(str(chart_path))
    except Exception as e:
        print(f"[Plotting] Traversal chart error: {e}")

    # 3. Lookups & Aggregations
    try:
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 5))
        
        # Point lookup
        pt_p50 = [results[p]["lookups"]["point_lookup"]["p50_ms"] for p in platforms]
        pt_p95 = [results[p]["lookups"]["point_lookup"]["p95_ms"] for p in platforms]
        x = np.arange(len(platforms))
        w = 0.35
        ax1.bar(x - w/2, pt_p50, w, label='p50', color='#0ea5e9')
        ax1.bar(x + w/2, pt_p95, w, label='p95', color='#f97316')
        ax1.set_title('Point Lookup Latency (by ID)', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Latency (ms)')
        ax1.set_xticks(x)
        ax1.set_xticklabels(display_labels, rotation=20, ha='right', fontsize=9)
        ax1.legend()
        ax1.grid(axis='y', linestyle='--', alpha=0.5)

        # Filtered lookup
        fl_p50 = [results[p]["lookups"]["filtered_lookup"]["p50_ms"] for p in platforms]
        fl_p95 = [results[p]["lookups"]["filtered_lookup"]["p95_ms"] for p in platforms]
        ax2.bar(x - w/2, fl_p50, w, label='p50', color='#0ea5e9')
        ax2.bar(x + w/2, fl_p95, w, label='p95', color='#f97316')
        ax2.set_title('Filtered Property Lookup Latency', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Latency (ms)')
        ax2.set_xticks(x)
        ax2.set_xticklabels(display_labels, rotation=20, ha='right', fontsize=9)
        ax2.legend()
        ax2.grid(axis='y', linestyle='--', alpha=0.5)

        # Aggregation
        agg_p50 = [results[p]["aggregations"]["p50_ms"] for p in platforms]
        agg_p95 = [results[p]["aggregations"]["p95_ms"] for p in platforms]
        ax3.bar(x - w/2, agg_p50, w, label='p50', color='#0ea5e9')
        ax3.bar(x + w/2, agg_p95, w, label='p95', color='#f97316')
        ax3.set_title('Group-By Aggregation Latency', fontsize=12, fontweight='bold')
        ax3.set_ylabel('Latency (ms)')
        ax3.set_xticks(x)
        ax3.set_xticklabels(display_labels, rotation=20, ha='right', fontsize=9)
        ax3.legend()
        ax3.grid(axis='y', linestyle='--', alpha=0.5)

        plt.suptitle("Lookups & Aggregations Latency (Lower is Better)", fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        chart_path = output_dir / "lookup_aggregation_latency.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        generated_files.append(str(chart_path))
    except Exception as e:
        print(f"[Plotting] Lookup chart error: {e}")

    # 4. Mixed Workload Concurrency Scaling (QPS vs Clients)
    try:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
        
        for p in platforms:
            sweeps = results[p]["mixed_workload"]["sweeps"]
            clients = [sweeps[k]["concurrency"] for k in sweeps]
            qps_vals = [sweeps[k]["qps"] for k in sweeps]
            p95_vals = [sweeps[k]["p95_ms"] for k in sweeps]
            color = PALETTE.get(p, "#333333")
            
            ax1.plot(clients, qps_vals, marker='o', linewidth=2.2, label=DISPLAY_NAMES.get(p, p), color=color)
            ax2.plot(clients, p95_vals, marker='s', linewidth=2.0, linestyle='--', label=DISPLAY_NAMES.get(p, p), color=color)

        ax1.set_title('Mixed Workload Throughput Scaling (Higher is Better)', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Concurrency (Concurrent Clients)', fontsize=10)
        ax1.set_ylabel('Throughput (Queries / Sec)', fontsize=10)
        ax1.set_xticks([1, 10, 20, 40])
        ax1.legend(frameon=True)
        ax1.grid(True, linestyle='--', alpha=0.5)

        ax2.set_title('p95 Latency under Concurrency Load (Lower is Better)', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Concurrency (Concurrent Clients)', fontsize=10)
        ax2.set_ylabel('p95 Latency (ms)', fontsize=10)
        ax2.set_xticks([1, 10, 20, 40])
        ax2.legend(frameon=True)
        ax2.grid(True, linestyle='--', alpha=0.5)

        plt.suptitle("Concurrent Mixed Workload Scaling (80% Read / 20% Write)", fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        chart_path = output_dir / "concurrency_scaling.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        generated_files.append(str(chart_path))
    except Exception as e:
        print(f"[Plotting] Concurrency chart error: {e}")

    print(f"[Visualization] Generated {len(generated_files)} charts in {output_dir}")
    return generated_files

if __name__ == "__main__":
    import sys
    res_file = Path(__file__).resolve().parent.parent / "results" / "raw" / "benchmark_results.json"
    if res_file.exists():
        with open(res_file, "r") as f:
            data = json.load(f)
        generate_charts(data, Path(__file__).resolve().parent.parent / "results" / "charts")
