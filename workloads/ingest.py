import time
from typing import Dict, Any
from adapters.base import BaseDatabaseAdapter
from data.dataset_loader import DatasetLoader

def run_ingest_benchmark(adapter: BaseDatabaseAdapter, dataset: DatasetLoader, batch_size: int = 5000) -> Dict[str, Any]:
    """
    Executes and benchmarks data ingestion on the given database adapter.
    Measures:
    - Node insertion time & throughput (nodes/sec)
    - Schema & Index creation time
    - Relationship insertion time & throughput (rels/sec)
    - Total wall-clock load time
    """
    print(f"\n==========================================")
    print(f"[{adapter.display_name}] Starting Ingest Benchmark")
    print(f"==========================================")
    
    # 1. Clear database
    print(f"[{adapter.display_name}] Purging existing data...")
    t_clear_start = time.perf_counter()
    adapter.clear_database()
    clear_time = time.perf_counter() - t_clear_start
    print(f"[{adapter.display_name}] Database cleared in {clear_time:.2f}s")
    
    # 2. Create Schema & Indexes
    print(f"[{adapter.display_name}] Creating schema and property indexes...")
    t_idx_start = time.perf_counter()
    adapter.create_schema_and_indexes()
    index_time = time.perf_counter() - t_idx_start
    print(f"[{adapter.display_name}] Indexes created in {index_time:.2f}s")
    
    # 3. Load Nodes
    node_batches = dataset.get_node_batches(batch_size=batch_size)
    total_nodes = len(dataset.nodes_df)
    print(f"[{adapter.display_name}] Ingesting {total_nodes:,} nodes in {len(node_batches)} batches...")
    
    t_nodes_start = time.perf_counter()
    loaded_nodes = 0
    for idx, batch in enumerate(node_batches):
        cnt = adapter.load_nodes_batch(batch)
        loaded_nodes += cnt
    node_load_time = time.perf_counter() - t_nodes_start
    node_throughput = loaded_nodes / node_load_time if node_load_time > 0 else 0
    print(f"[{adapter.display_name}] Loaded {loaded_nodes:,} nodes in {node_load_time:.2f}s ({node_throughput:,.1f} nodes/sec)")

    # 4. Load Relationships
    edge_batches = dataset.get_edge_batches(batch_size=batch_size)
    total_edges = len(dataset.edges_df)
    print(f"[{adapter.display_name}] Ingesting {total_edges:,} relationships in {len(edge_batches)} batches...")
    
    t_edges_start = time.perf_counter()
    loaded_edges = 0
    for idx, batch in enumerate(edge_batches):
        cnt = adapter.load_edges_batch(batch)
        loaded_edges += cnt
    edge_load_time = time.perf_counter() - t_edges_start
    edge_throughput = loaded_edges / edge_load_time if edge_load_time > 0 else 0
    print(f"[{adapter.display_name}] Loaded {loaded_edges:,} relationships in {edge_load_time:.2f}s ({edge_throughput:,.1f} rels/sec)")

    total_wall_clock_time = node_load_time + index_time + edge_load_time
    
    result = {
        "platform": adapter.name,
        "display_name": adapter.display_name,
        "nodes_loaded": loaded_nodes,
        "nodes_load_time_sec": round(node_load_time, 3),
        "nodes_per_sec": round(node_throughput, 1),
        "edges_loaded": loaded_edges,
        "edges_load_time_sec": round(edge_load_time, 3),
        "edges_per_sec": round(edge_throughput, 1),
        "index_creation_time_sec": round(index_time, 3),
        "total_wall_clock_load_time_sec": round(total_wall_clock_time, 3)
    }
    
    print(f"[{adapter.display_name}] Ingest Complete. Total Load Time: {total_wall_clock_time:.2f}s\n")
    return result
