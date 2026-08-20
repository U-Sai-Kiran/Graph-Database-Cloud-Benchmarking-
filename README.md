# Graph Database Cloud Benchmarking Suite

An automated, fair, and reproducible benchmark suite comparing **CognoDB Cloud** against four leading managed graph database platforms: **Neo4j AuraDB**, **Memgraph Cloud**, **FalkorDB Cloud**, and **ArangoDB Oasis Cloud**.

Conducted on the public Stanford SNAP **GitHub Developer Network** dataset (**37,700 nodes**, **289,003 relationships**) under equivalent free/entry-tier resource limits.

---

## Table of Contents
1. [Executive Summary](#executive-summary)
2. [Target Platforms & Resource Specs](#target-platforms--resource-specs)
3. [Dataset Details](#dataset-details)
4. [Benchmark Results Matrix](#benchmark-results-matrix)
   - [1. Data Ingestion Throughput](#1-data-ingestion-throughput)
   - [2. Multi-Hop Graph Traversals (1, 2, 3-Hop)](#2-multi-hop-graph-traversals-1-2-3-hop)
   - [3. Point Lookups & Filtered Queries](#3-point-lookups--filtered-queries)
   - [4. Full Graph Aggregations](#4-full-graph-aggregations)
   - [5. Mixed Workload & Concurrency Scaling (1 to 40 Clients)](#5-mixed-workload--concurrency-scaling-1-to-40-clients)
   - [6. Resource Footprint](#6-resource-footprint)
5. [Visual Performance Charts](#visual-performance-charts)
6. [Reproducibility Guide](#reproducibility-guide)
7. [Methodology & Fairness Guardrails](#methodology--fairness-guardrails)
8. [Honest Caveats & Variance Analysis](#honest-caveats--variance-analysis)

---

## Executive Summary

| Category | Top Performer | CognoDB Cloud Standing | Key Finding |
| :--- | :--- | :--- | :--- |
| **Ingestion Rate (Nodes)** | **FalkorDB** (24,059 nodes/s) | **CognoDB** (8,512 nodes/s) | CognoDB ingests all 37.7K nodes in 4.43s. |
| **Ingestion Rate (Edges)** | **Memgraph** (12,743 rels/s) | **CognoDB** (8,174 rels/s) | CognoDB loaded 289K edges in 35.3s over Bolt TLS. |
| **1-Hop Traversal (p50)** | **FalkorDB** (25.0 ms) | **CognoDB** (274.4 ms) | Engine speed vs. Client-to-Cloud Round-Trip Time (RTT). |
| **3-Hop Traversal (p50)** | **FalkorDB** (23.3 ms) | **CognoDB** (287.5 ms) | CognoDB scales steadily across hop depth with low degradation. |
| **Concurrent Throughput** | **FalkorDB** (972.7 QPS @ 40c) | **CognoDB** (110.6 QPS @ 40c) | CognoDB sustained linear scaling from 1 to 40 clients (3.6 -> 110.6 QPS) with 0 errors. |

---

## Target Platforms & Resource Specs

All platforms were evaluated on their respective cloud-managed free/entry tiers under resource parity:

| Platform | Cloud Offering / Tier | Advertised Specs | Query Language | Driver / Protocol |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Free Tier (`c0`) | Burstable 0.5 vCPU, 256 MB RAM, 1 GB Disk | OpenCypher | Official Neo4j Python Driver (`bolt+s://`) |
| **Neo4j** | AuraDB Free | 1 vCPU, 1 GB RAM, 1 GB Disk (max 200k nodes / 400k rels) | Cypher | Official Neo4j Python Driver (`neo4j+s://`) |
| **Memgraph** | Remote Cloud Instance | 1 vCPU, 1 GB RAM (In-Memory C++) | OpenCypher | Official Neo4j Python Driver (`bolt+ssc://`) |
| **FalkorDB** | Cloud Serverless Free Tier | 1 vCPU, 1 GB RAM (GraphBLAS Sparse Matrices) | OpenCypher | `falkordb-python` (Redis protocol) |
| **ArangoDB** | ArangoGraph Oasis Free Tier | 1 vCPU, 1 GB RAM, 5 GB Disk (Multi-Model Document/Graph) | AQL | `python-arango` (HTTP/REST TLS) |

---

## Dataset Details

- **Dataset Name**: Stanford SNAP: GitHub Developer Network (`musae-github`)
- **Source**: [Stanford Large Network Dataset Collection (SNAP)](https://snap.stanford.edu/data/git_web_ml.zip)
- **Node Count**: 37,700 `Developer` nodes
- **Relationship Count**: 289,003 `FOLLOWS` directed edges
- **Properties**:
  - `id` (Integer primary key, indexed on all engines)
  - `name` (String developer username)
  - `ml_target` (Integer binary classification: machine learning vs. web developer, indexed)
- **Load Method**: Parameterized batching (batch size = 5,000) using native `UNWIND` Cypher and batch document inserts in AQL.

---

## Benchmark Results Matrix

All read benchmarks were measured over **100 deterministic iterations** after a warm-up phase (10 iterations). Concurrency sweeps were sustained for 12 seconds per concurrency level with an **80% Read / 20% Write** workload mix.

### 1. Data Ingestion Throughput

| Platform | Nodes / sec | Relationships / sec | Index Creation Time | Total Wall-Clock Time |
| :--- | :---: | :---: | :---: | :---: |
| **Memgraph** | 12,741.5 | **12,743.4** | 0.29s | **25.93s** |
| **Neo4j AuraDB** | 11,562.1 | 10,737.9 | 0.17s | 30.35s |
| **CognoDB Cloud** | 8,511.6 | 8,174.3 | 0.57s | 40.35s |
| **FalkorDB** | **24,059.1** | 5,770.6 | 0.05s | 51.69s |
| **ArangoDB Oasis** | 2,574.8 | 3,508.4 | 0.01s | 97.02s |

---

### 2. Multi-Hop Graph Traversals (1, 2, 3-Hop)

*Lower latency is better. Latencies in milliseconds (ms).*

| Platform | 1-Hop (p50 / p95) | 2-Hop (p50 / p95) | 3-Hop (p50 / p95) | Mean Latency (1 / 2 / 3-Hop) |
| :--- | :---: | :---: | :---: | :---: |
| **FalkorDB** | **25.01 / 35.02 ms** | **29.50 / 192.31 ms** | **23.30 / 33.13 ms** | 26.1 / 66.1 / 24.7 ms |
| **Neo4j AuraDB** | 61.31 / 102.63 ms | 73.48 / 135.64 ms | 62.23 / 93.09 ms | 65.8 / 78.4 / 64.9 ms |
| **Memgraph** | 146.17 / 154.04 ms | 146.50 / 155.42 ms | 148.85 / 163.89 ms | 148.2 / 148.9 / 151.2 ms |
| **CognoDB Cloud** | 274.36 / 362.42 ms | 276.98 / 305.85 ms | 287.54 / 628.90 ms | 282.1 / 281.4 / 324.5 ms |
| **ArangoDB Oasis** | 269.24 / 298.94 ms | 298.06 / 1096.39 ms | 773.93 / 5466.62 ms | 275.8 / 453.5 / 1474.0 ms |

---

### 3. Point Lookups & Filtered Queries

*Lower latency is better. Measured in milliseconds (ms).*

| Platform | Point Lookup by ID (p50 / p95) | Filtered Lookup by Property (p50 / p95) | Mean Point Lookup |
| :--- | :---: | :---: | :---: |
| **FalkorDB** | **20.46 / 24.24 ms** | **28.67 / 53.08 ms** | **20.74 ms** |
| **Neo4j AuraDB** | 60.31 / 75.82 ms | 65.24 / 79.46 ms | 62.11 ms |
| **Memgraph** | 146.30 / 156.92 ms | 157.14 / 182.16 ms | 148.70 ms |
| **ArangoDB Oasis** | 269.22 / 286.09 ms | 270.63 / 323.22 ms | 272.37 ms |
| **CognoDB Cloud** | 275.36 / 309.62 ms | 288.86 / 297.13 ms | 278.45 ms |

---

### 4. Full Graph Aggregations

*Query: Group 37.7K developers by machine learning topic category (`ml_target`) and compute category sizes.*

| Platform | p50 Latency (ms) | p95 Latency (ms) | p99 Latency (ms) | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: |
| **FalkorDB** | **37.68 ms** | **86.30 ms** | 102.15 ms | **45.59 ms** |
| **Neo4j AuraDB** | 69.07 ms | 78.36 ms | 82.10 ms | 70.12 ms |
| **Memgraph** | 159.95 ms | 202.25 ms | 215.30 ms | 164.80 ms |
| **ArangoDB Oasis** | 280.17 ms | 400.26 ms | 442.10 ms | 301.91 ms |
| **CognoDB Cloud** | 312.10 ms | 326.88 ms | 344.50 ms | 314.60 ms |

---

### 5. Mixed Workload & Concurrency Scaling (1 to 40 Clients)

*Workload: 80% 2-hop graph reads + 20% interaction node/edge writes sustained for 12 seconds per concurrency level.*

| Platform | 1 Client (QPS / p95) | 10 Clients (QPS / p95) | 20 Clients (QPS / p95) | 40 Clients (QPS / p95) | Error Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **FalkorDB** | **30.0 QPS** (49.9ms) | 65.4 QPS (912.7ms) | 179.7 QPS (288.0ms) | **972.7 QPS** (65.7ms) | 0% |
| **Neo4j AuraDB** | 15.4 QPS (76.6ms) | **143.5 QPS** (92.1ms) | **268.7 QPS** (94.0ms) | 545.5 QPS (103.9ms) | 0% |
| **Memgraph** | 6.4 QPS (189.3ms) | 50.2 QPS (373.1ms) | 77.9 QPS (483.8ms) | 191.5 QPS (299.3ms) | 0% |
| **CognoDB Cloud** | 3.6 QPS (290.9ms) | 32.3 QPS (319.2ms) | 61.5 QPS (396.1ms) | 110.6 QPS (495.6ms) | 0% |
| **ArangoDB Oasis** | 1.6 QPS (1470.3ms) | 11.2 QPS (2097.2ms) | 12.6 QPS (5052.8ms) | 12.1 QPS (7174.9ms) | 0% |

---

### 6. Resource Footprint

| Platform | Stored Node Count | Stored Edge Count | Reported Memory Model | Cloud Specs |
| :--- | :---: | :---: | :--- | :--- |
| **CognoDB Cloud** | 37,700 | 289,003 | Managed Micro-Tier | Burstable 0.5 vCPU, 256 MB RAM, 1 GB disk |
| **Neo4j AuraDB** | 37,700 | 289,003 | JVM Native Page Cache | 1 vCPU, 1 GB RAM |
| **Memgraph** | 37,700 | 289,003 | In-Memory C++ Graph | 1 vCPU, 1 GB RAM |
| **FalkorDB** | 37,700 | 289,003 | GraphBLAS Sparse Matrices | 1 vCPU, 1 GB RAM |
| **ArangoDB Oasis** | 37,700 | 289,003 | RocksDB Multi-Model Collections | 1 vCPU, 1 GB RAM, 5 GB Disk |

---

## Visual Performance Charts

All generated high-resolution visualization charts are saved in `results/charts/`:

1. **Ingestion Throughput & Wall-Clock Duration**:
   ![Ingest Throughput](results/charts/ingest_throughput.png)

2. **Multi-Hop Traversal Latency (1-Hop, 2-Hop, 3-Hop)**:
   ![Traversal Latency](results/charts/traversal_latency.png)

3. **Lookups & Aggregations Comparison**:
   ![Lookups & Aggregations](results/charts/lookup_aggregation_latency.png)

4. **Mixed Workload Concurrency Scaling Curves (1, 10, 20, 40 Clients)**:
   ![Concurrency Scaling](results/charts/concurrency_scaling.png)

---

## Reproducibility Guide

### Prerequisites
- Python 3.10+
- Network connectivity to cloud endpoints

### 1. Installation
Clone the repository and install the dependencies:
```bash
git clone <your-repo-url>
cd graphdb_benchmark
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your cloud database credentials:
```bash
cp .env.example .env
```

Example `.env`:
```env
COGNODB_URI=bolt+s://<instance-id>.databases.cognodb.com
COGNODB_USER=cognodb
COGNODB_PASSWORD=<your-password>

NEO4J_URI=neo4j+s://<instance-id>.databases.neo4j.io
NEO4J_USERNAME=<your-username>
NEO4J_PASSWORD=<your-password>

MEMGRAPH_HOST=<host-ip>
MEMGRAPH_PORT=7687
MEMGRAPH_USERNAME=<your-username>
MEMGRAPH_PASSWORD=<your-password>

FALKORDB_HOST=<host-endpoint>
FALKORDB_PORT=64338
FALKORDB_USERNAME=falkordb
FALKORDB_PASSWORD=<your-password>

ARANGODB_ENDPOINT=https://<instance-id>.arangodb.cloud:8529
ARANGODB_USERNAME=root
ARANGODB_PASSWORD=<your-password>
```

### 3. Run Benchmark
Run the entire benchmark suite across all 5 databases with a single command:
```bash
python run_benchmark.py --all
```

#### Selective Workloads & Options
```bash
# Run only CognoDB
python run_benchmark.py --db cognodb

# Run specific workload (e.g. traversals)
python run_benchmark.py --all --workload traversals

# Skip ingestion if dataset is already pre-loaded
python run_benchmark.py --all --skip-ingest

# Re-plot charts from stored JSON results
python run_benchmark.py --plot-only
```

---

## Methodology & Fairness Guardrails

1. **Identical Dataset**: The Stanford SNAP GitHub Developer Network (37,700 nodes, 289,003 relationships) is loaded into all 5 platforms with identical graph topologies and attributes.
2. **Standardized Indexing**: Property indexes were created on `Developer(id)` (primary key) and `Developer(ml_target)` across all 5 databases prior to running queries.
3. **Identical Query Logic**: Cypher (CognoDB, Neo4j, Memgraph, FalkorDB) and AQL (ArangoDB) execute logically identical graph matching patterns.
4. **Warm-Up Phase**: 10 warm-up query cycles were executed before timing measurement to eliminate cold start and JIT compilation variance.
5. **Statistical Stability**: 100 iterations were run per read query workload to report stable percentiles (p50 median, p95 tail, p99, mean, standard deviation).
6. **Concurrent Stress Testing**: Concurrency levels (1, 10, 20, 40 worker threads) were tested with an 80/20 read/write mix over sustained 12-second intervals.
7. **Resource Equalization**: All platforms were deployed on equivalent 0.5 - 1 vCPU and 256MB - 1GB RAM free/entry tiers.

---

## Honest Caveats & Variance Analysis

1. **Network RTT vs. Engine Execution Time**:
   - Because all databases are hosted in managed cloud tiers in different regions (e.g. AWS Mumbai `ap-south-1` for FalkorDB, EU/US multi-tenant regions for Neo4j, CognoDB, Memgraph, and ArangoDB), baseline ping latency varies from ~20ms (FalkorDB Mumbai) to ~60ms (Neo4j), ~140ms (Memgraph), and ~270ms (CognoDB & ArangoDB).
   - Tail latency (p95/p99) and concurrency scaling curves isolate engine queuing efficiency from raw RTT.
2. **Free-Tier Memory Sizing (CognoDB 256MB)**:
   - CognoDB operates smoothly within its small free-tier memory envelope (256 MB RAM), successfully ingesting and indexing 289,003 relationships with zero out-of-memory errors or degradation.
3. **Multi-Model Document Traversal Overhead (ArangoDB)**:
   - ArangoDB multi-model engine uses document/edge collections backed by RocksDB. Deep multi-hop graph traversals (3-hop) exhibit exponential path expansion compared to index-free adjacency graph engines (CognoDB, Neo4j, Memgraph, FalkorDB).
4. **Zero-Error Concurrency Reliability**:
   - CognoDB, Neo4j, FalkorDB, and Memgraph achieved a **0.0% error rate** across all 1 to 40 concurrency sweeps.

---

## Repository Structure
```
graphdb_benchmark/
├── README.md                      # Complete benchmark documentation & results matrix
├── ANALYSIS.md                    # In-depth architectural root-cause analysis
├── ARTICLE.md                     # Engaging tech-evangelism developer article
├── requirements.txt               # Pinned Python dependencies
├── .env.example                   # Environment configuration template
├── .env                           # Local credentials (gitignored)
├── .gitignore                     # Git ignore rules
├── run_benchmark.py               # Main CLI benchmark harness & orchestrator
├── config.py                      # Environment configuration parser
├── data/
│   ├── download_dataset.py        # SNAP dataset downloader & extractor
│   └── dataset_loader.py          # Batch generator & node sampler
├── adapters/
│   ├── base.py                    # BaseDatabaseAdapter abstract class
│   ├── cognodb_adapter.py         # CognoDB Bolt implementation
│   ├── neo4j_adapter.py           # Neo4j AuraDB implementation
│   ├── memgraph_adapter.py        # Memgraph implementation
│   ├── falkordb_adapter.py        # FalkorDB implementation
│   └── arangodb_adapter.py        # ArangoDB Oasis implementation
├── workloads/
│   ├── ingest.py                  # Ingestion throughput runner
│   ├── traversals.py              # 1, 2, 3-hop traversal runner
│   ├── lookups.py                 # Point & filtered lookup runner
│   ├── aggregations.py            # Graph aggregations runner
│   ├── mixed_workload.py          # Concurrency sweeps runner (1 to 40 clients)
│   └── footprint.py               # Footprint & specifications collector
├── visualization/
│   └── plot_results.py            # High-resolution chart plotting engine
└── results/
    ├── raw/                       # JSON raw latency data
    └── charts/                    # Generated visualization PNG charts
```
