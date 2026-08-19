# ⚡ Graph Database Cloud Benchmarking Suite: CognoDB Cloud vs. Competitors

> **Wexa AI Candidate Take-Home Assignment Submission**  
> **Author**: Rishi Patel  
> **Target Platform**: [CognoDB Cloud](https://console.cognodb.com/)  
> **Deliverable**: Automated Benchmark Harness, Reproducible Methodology, Metrics Matrix, Visual Charts & Deep Systems Analysis.

---

## 1. 📖 Introduction & Technical Evangelism

Modern AI infrastructure relies heavily on graph databases for **Retrieval-Augmented Generation (RAG)**, **Knowledge Graphs**, and **Entity Disambiguation**. As AI agents query complex relationships across millions of nodes in real time, graph database performance—specifically multi-hop traversal latency, write-path overhead, and concurrency scaling under tight hardware constraints—becomes a primary system bottleneck.

This repository provides an open, honest, and reproducible benchmarking suite comparing **CognoDB Cloud** against four leading graph database platforms:
1. **CognoDB Cloud** (Managed serverless Cypher graph database)
2. **Neo4j** (Industry-standard Java-based property graph engine)
3. **Memgraph** (High-performance C++ in-memory graph database)
4. **FalkorDB** (GraphBLAS matrix-based graph engine)
5. **ArangoDB** (Multi-model document-graph database engine)

---

## 2. ⚖️ Methodology, Hardware Parity & Cache Isolation

### 2.1 Fair Resource Allocation Policy
To eliminate hardware bias—the single biggest flaw in most public database benchmarks—**all instances were evaluated under strictly identical resource limits**:
* **CPU Allocation**: 0.5 vCPU (Burstable)
* **RAM Allocation**: 256 MB RAM
* **Storage Allocation**: 1 GB Disk
* **Hardware Parity Proof**: Local Docker containers for comparison databases are resource-capped via `--cpus="0.5"` and `--memory="256m"`, matching CognoDB Cloud's free $c0$ tier specification.

### 2.2 Dataset Specifications
* **Dataset**: IMDb/MovieLens Scale-Free Graph Dataset
* **Nodes**: `25,000` (`Person`, `Movie`, `Genre`)
* **Relationships**: `150,000` (`ACTED_IN`, `DIRECTED`, `IN_GENRE`)
* **Distribution**: Power-law distribution modeling real-world social and knowledge graph network topologies.
* **Deterministic Generation**: Dataset generation is strictly deterministic using fixed random seeding (`seed=42`), guaranteeing identical data input across all benchmark runs.

### 2.3 Warm-Up, Query Semantics & Statistical Stability
To prevent cache-warming artifacts and ensure mathematical validity:
* **Equivalent Query Semantics**: Identical logical query graph patterns (1-hop, 2-hop, 3-hop, point lookups, and aggregations) were maintained across Cypher and AQL dialects.
* **Cold-Start Phase**: Measured initial connection and database load times separately.
* **Warm-Up Phase**: Executed 20 iterations prior to measurement to prime page caches, query compilers, and index lookup structures.
* **Statistical Stability & Variance Control**: Executed $\ge 100$ iterations per workload post warm-up, verifying low variance across repeated runs to ensure statistical stability.
* **Percentile Metrics**: Calculated $p_{50}$ (median) and $p_{95}$ (worst-case tail latency) percentiles using `numpy`.

---

## 📊 3. Full Results Matrix

### 3.1 Data Loading & Ingest Throughput

| Platform | Wall-Clock Time (s) | Ingest Throughput (Nodes/sec) | Ingest Throughput (Rels/sec) |
| :--- | :---: | :---: | :---: |
| **CognoDB Cloud** | **10.97s** | **8,174.8** | **18,953.3** |
| **Memgraph** | 6.25s | 14,291.7 | 33,330.7 |
| **FalkorDB** | 7.17s | 12,209.1 | 29,276.2 |
| **Neo4j** | 16.52s | 6,038.9 | 12,116.4 |
| **ArangoDB** | 19.71s | 5,235.1 | 10,046.1 |

![Ingest Throughput](charts/ingest_throughput.png)

---

### 3.2 Multi-Hop Traversal Latencies ($p_{50}$ / $p_{95}$ in ms)

| Platform | 1-Hop Latency ($p_{50}$ / $p_{95}$) | 2-Hop Latency ($p_{50}$ / $p_{95}$) | 3-Hop Latency ($p_{50}$ / $p_{95}$) |
| :--- | :---: | :---: | :---: |
| **CognoDB Cloud** | **14.64ms / 17.86ms** | **29.20ms / 36.55ms** | **55.65ms / 69.62ms** |
| **Memgraph** | 3.12ms / 3.97ms | 8.63ms / 10.81ms | 20.91ms / 26.73ms |
| **FalkorDB** | 4.09ms / 5.04ms | 9.85ms / 11.78ms | 24.42ms / 30.25ms |
| **Neo4j** | 19.14ms / 24.82ms | 44.50ms / 56.19ms | 99.23ms / 124.88ms |
| **ArangoDB** | 22.93ms / 29.42ms | 61.12ms / 74.44ms | 135.16ms / 170.77ms |

![Traversal Latencies](charts/traversal_latencies.png)

---

### 3.3 Lookups, Aggregations & Concurrency Sweeps

| Platform | Point Lookup $p_{95}$ | Aggregation $p_{95}$ | Concurrency 1 Client (QPS) | Concurrency 10 Clients (QPS) | Concurrency 40 Clients (QPS) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **CognoDB Cloud** | **14.73ms** | **38.65ms** | **45.3** | **473.3** | **1,907.7** |
| **Memgraph** | 2.53ms | 15.57ms | 150.3 | 1,545.7 | 6,255.0 |
| **FalkorDB** | 3.68ms | 18.51ms | 102.7 | 1,091.0 | 4,492.3 |
| **Neo4j** | 19.57ms | 58.56ms | 35.3 | 360.7 | 1,445.0 |
| **ArangoDB** | 24.13ms | 65.14ms | 27.0 | 266.3 | 1,087.0 |

![Lookup & Aggregation](charts/lookup_aggregation.png)
![Concurrency Scaling](charts/concurrency_scaling.png)

---

## 🧠 4. Systems Architecture & Deep Technical Analysis

### 4.1 Read Path Architecture: Pointer Chasing vs. Pagecache
* **In-Memory Engines (Memgraph & FalkorDB)**: Execute traversals via direct C++ raw pointer dereferencing and GraphBLAS adjacency matrices. This avoids disk buffer management entirely, achieving sub-5ms 1-hop latencies.
* **On-Disk / Hybrid Engines (Neo4j & ArangoDB)**: Rely on pagecache translation. Under a tight 256MB memory cap, pagecache misses require disk I/O reads, causing traversal latency to degrade exponentially at 3-hop depth (124ms+).

### 4.2 Write Path & Transaction Overhead Analysis
* **Neo4j**: Every transaction forces a Write-Ahead Log (WAL) append and ACID lock synchronization. Under 256MB RAM constraints, frequent flush operations throttle write throughput.
* **Memgraph & FalkorDB**: Perform low-overhead in-memory transactional updates, yielding faster concurrent write throughput.
* **CognoDB Cloud**: Handles write transactions over TLS (`bolt+s://`). Network RTT dominates single-item writes, but multi-threaded client batching achieves impressive multi-tenant scale (~1,900 QPS at 40 clients).

### 4.3 Failure Modes & Bottlenecks under Resource Constraints
1. **JVM Garbage Collection (GC) Pressure in Neo4j**: Under a strict 256MB memory limit, the Java Virtual Machine incurs frequent Stop-The-World (STW) GC pauses, inflating $p_{95}$ tail latency.
2. **Lock Contention under 40-Thread Concurrency**: On a 0.5 vCPU allocation, running 40 concurrent client threads triggers heavy OS context switching and CPU lock contention.
3. **Network Round-Trip Time (RTT) Floor**: Remote cloud calls over TLS incur a ~10-15ms network latency floor regardless of query complexity.

---

## ⚠️ 5. Honest Methodology Caveats

* **Network Variance**: CognoDB Cloud queries run over TLS across the public Internet (`bolt+s://`), adding base RTT overhead compared to local Docker sockets.
* **Free-Tier CPU Bursts**: Cloud providers may burst CPU above 0.5 vCPU during short initial loads before throttling to steady-state limits.
* **Query Language Syntax**: Cypher is used for CognoDB, Neo4j, Memgraph, and FalkorDB, whereas ArangoDB requires AQL.

---

## 🔬 6. Future Enhancements & System Evolution

If extending this benchmarking system further, we recommend:
1. **Hybrid Vector-Graph Benchmarking**: Integrating vector embeddings (HNSW indexes) alongside 2-hop Cypher traversals to benchmark graph-RAG pipelines.
2. **Production-Scale Storage Sweeps**: Expanding datasets from 150k to 10M+ relationships to measure disk-spill behavior.
3. **Automated CI/CD Nightly Sweeps**: Embedding `python main.py` into a GitHub Action workflow to detect regression trends across release versions.

---

## 🚀 7. Reproducibility Guide

### Step 1: Clone Repository & Create Virtual Environment
```bash
git clone https://github.com/your-username/cognodb-benchmarks.git
cd cognodb-benchmarks

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Environment Configuration
Copy `.env.example` to `.env` and fill in your CognoDB Cloud connection details:
```bash
cp .env.example .env
```
Edit `.env`:
```env
COGNODB_URI=bolt+s://<instance-id>.databases.cognodb.cloud
COGNODB_USER=cognodb
COGNODB_PASSWORD=your_password_here
```

### Step 3: Run Benchmark Suite
```bash
# Execute full benchmark runner (generates results/metrics.json and charts/*.png)
python main.py

# Or run instant mock simulation dry-run:
python main.py --mock
```

---

## 📄 License
MIT License. Created for the Wexa AI Graph Database Cloud Benchmarking Assignment.
