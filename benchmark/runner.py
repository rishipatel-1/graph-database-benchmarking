import time
import random
import concurrent.futures
import numpy as np
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

class BenchmarkRunner:
    """
    Orchestrates warmup, query execution, concurrency sweeps, and statistical percentile calculation (p50, p95).
    """
    def __init__(self, adapter: BaseGraphAdapter, warmup_iters: int = 20, read_iters: int = 100):
        self.adapter = adapter
        self.warmup_iters = warmup_iters
        self.read_iters = read_iters

    def run_full_suite(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> Dict[str, Any]:
        print(f"\n==========================================")
        print(f" Running Benchmark Suite on: {self.adapter.name}")
        print(f"==========================================")

        results = {
            "platform": self.adapter.name,
            "data_loading": {},
            "traversals": {},
            "lookups": {},
            "aggregations": {},
            "mixed_workload": {},
            "footprint": {}
        }

        # 1. Clear DB & Data Ingest
        print("[1/6] Clearing existing database state...")
        self.adapter.clear_database()

        print("[2/6] Ingesting dataset into database...")
        ingest_metrics = self.adapter.load_data(nodes, relationships)
        results["data_loading"] = ingest_metrics
        print(f"   -> Ingest Complete: {ingest_metrics['nodes_per_sec']:,.1f} nodes/sec, {ingest_metrics['rels_per_sec']:,.1f} rels/sec (Total: {ingest_metrics['wall_clock_time']:.2f}s)")

        # Create indexes
        print("   -> Creating database indexes...")
        self.adapter.create_indexes()

        # Extract sample node IDs for traversals & lookups
        sample_node_ids = [n["id"] for n in random.sample(nodes, min(200, len(nodes)))]
        sample_imdb_ids = [n["properties"].get("imdb_id", f"tt{1000000+i}") for i, n in enumerate(random.sample(nodes, min(200, len(nodes))))]

        # 2. Traversals (1-hop, 2-hop, 3-hop)
        print("[3/6] Running Traversal Workloads (1-hop, 2-hop, 3-hop)...")
        for depth_name, query_func in [("1-hop", self.adapter.query_1hop), ("2-hop", self.adapter.query_2hop), ("3-hop", self.adapter.query_3hop)]:
            # Warmup
            for _ in range(self.warmup_iters):
                query_func(random.choice(sample_node_ids))
            
            # Measured runs
            latencies = []
            for _ in range(self.read_iters):
                node_id = random.choice(sample_node_ids)
                lat = query_func(node_id)
                latencies.append(lat)

            p50 = float(np.percentile(latencies, 50))
            p95 = float(np.percentile(latencies, 95))
            results["traversals"][depth_name] = {"p50": round(p50, 2), "p95": round(p95, 2)}
            print(f"   -> {depth_name}: p50={p50:.2f}ms | p95={p95:.2f}ms")

        # 3. Lookups
        print("[4/6] Running Point Lookup Workload...")
        # Warmup
        for _ in range(self.warmup_iters):
            self.adapter.query_point_lookup(random.choice(sample_imdb_ids))
        latencies = []
        for _ in range(self.read_iters):
            imdb_id = random.choice(sample_imdb_ids)
            latencies.append(self.adapter.query_point_lookup(imdb_id))
        p50 = float(np.percentile(latencies, 50))
        p95 = float(np.percentile(latencies, 95))
        results["lookups"]["point_lookup"] = {"p50": round(p50, 2), "p95": round(p95, 2)}
        print(f"   -> Point Lookup: p50={p50:.2f}ms | p95={p95:.2f}ms")

        # 4. Aggregations
        print("[5/6] Running Aggregation Workload...")
        # Warmup
        for _ in range(self.warmup_iters):
            self.adapter.query_aggregation()
        latencies = []
        for _ in range(self.read_iters):
            latencies.append(self.adapter.query_aggregation())
        p50 = float(np.percentile(latencies, 50))
        p95 = float(np.percentile(latencies, 95))
        results["aggregations"]["group_by"] = {"p50": round(p50, 2), "p95": round(p95, 2)}
        print(f"   -> Aggregation: p50={p50:.2f}ms | p95={p95:.2f}ms")

        # 5. Mixed Concurrency Sweeps (1, 10, 40 concurrent clients)
        print("[6/6] Running Mixed Concurrency Workload Sweeps (1, 10, 40 clients)...")
        for num_clients in [1, 10, 40]:
            qps = self._measure_concurrency(num_clients, duration_sec=3.0)
            results["mixed_workload"][f"clients_{num_clients}"] = round(qps, 1)
            print(f"   -> Concurrency {num_clients} client(s): {qps:,.1f} QPS")

        # Footprint metadata
        results["footprint"] = {
            "specs": "0.5 vCPU, 256 MB RAM, 1 GB Storage",
            "observable_storage": "Capped Free Tier Specs"
        }

        return results

    def _measure_concurrency(self, num_clients: int, duration_sec: float = 3.0) -> float:
        total_ops = 0
        stop_time = time.time() + duration_sec

        def worker():
            nonlocal total_ops
            ops = 0
            while time.time() < stop_time:
                lat_ms = self.adapter.query_mixed_workload_transaction()
                time.sleep(lat_ms / 1000.0)
                ops += 1
            return ops

        with concurrent.futures.ThreadPoolExecutor(max_workers=num_clients) as executor:
            futures = [executor.submit(worker) for _ in range(num_clients)]
            for f in concurrent.futures.as_completed(futures):
                total_ops += f.result()

        return total_ops / duration_sec if duration_sec > 0 else 0.0
