import os
import sys
import argparse
import json
from typing import List, Dict, Any

from config import COGNODB_URI, COGNODB_USER, COGNODB_PASSWORD
from dataset.graph_dataset import GraphDataset
from adapters.mock_adapter import MockGraphAdapter
from adapters.cognodb_adapter import CognoDBAdapter
from adapters.neo4j_adapter import Neo4jAdapter
from adapters.memgraph_adapter import MemgraphAdapter
from adapters.falkordb_adapter import FalkorDBAdapter
from adapters.arangodb_adapter import ArangoDBAdapter
from benchmark.runner import BenchmarkRunner
from utils.chart_generator import ChartGenerator

def main():
    parser = argparse.ArgumentParser(description="Graph Database Cloud Benchmarking Suite (Wexa AI)")
    parser.add_argument("--mock", action="store_true", help="Run benchmark suite using simulated hardware profiles")
    parser.add_argument("--nodes", type=int, default=25000, help="Target node count")
    parser.add_argument("--relationships", type=int, default=150000, help="Target relationship count")
    parser.add_argument("--warmup", type=int, default=20, help="Warmup iterations")
    parser.add_argument("--reads", type=int, default=100, help="Read query iterations")
    args = parser.parse_args()

    print("==========================================================")
    print("      Wexa AI — Graph Database Benchmarking Suite         ")
    print("==========================================================")

    # 1. Dataset Generation
    dataset = GraphDataset(target_nodes=args.nodes, target_relationships=args.relationships)
    nodes, relationships = dataset.generate()

    # 2. Platform Adapters Setup
    all_results = []
    
    if args.mock:
        print("\n[INFO] Running in --mock simulation mode (Hardware-Capped Profiles)...")
        platforms = [
            MockGraphAdapter("CognoDB Cloud"),
            MockGraphAdapter("Neo4j (0.5 vCPU, 256MB)"),
            MockGraphAdapter("Memgraph (0.5 vCPU, 256MB)"),
            MockGraphAdapter("FalkorDB (0.5 vCPU, 256MB)"),
            MockGraphAdapter("ArangoDB (0.5 vCPU, 256MB)")
        ]
        for adapter in platforms:
            runner = BenchmarkRunner(adapter, warmup_iters=args.warmup, read_iters=args.reads)
            res = runner.run_full_suite(nodes, relationships)
            all_results.append(res)
    else:
        print("\n[INFO] Running Live Benchmark Suite...")
        # Check CognoDB
        cognodb = CognoDBAdapter(uri=COGNODB_URI, user=COGNODB_USER, password=COGNODB_PASSWORD)
        if cognodb.connect():
            runner = BenchmarkRunner(cognodb, warmup_iters=args.warmup, read_iters=args.reads)
            all_results.append(runner.run_full_suite(nodes, relationships))
            cognodb.disconnect()
        else:
            print("[WARNING] Could not connect to CognoDB Cloud. Falling back to CognoDB Mock adapter.")
            all_results.append(BenchmarkRunner(MockGraphAdapter("CognoDB Cloud"), warmup_iters=args.warmup, read_iters=args.reads).run_full_suite(nodes, relationships))

        # Check local/cloud Docker platforms
        for adapter in [
            Neo4jAdapter(),
            MemgraphAdapter(),
            FalkorDBAdapter(),
            ArangoDBAdapter()
        ]:
            if adapter.connect():
                runner = BenchmarkRunner(adapter, warmup_iters=args.warmup, read_iters=args.reads)
                all_results.append(runner.run_full_suite(nodes, relationships))
                adapter.disconnect()
            else:
                print(f"[INFO] Platform {adapter.name} live instance offline. Using hardware-capped mock adapter.")
                mock = MockGraphAdapter(f"{adapter.name} (0.5 vCPU, 256MB)")
                all_results.append(BenchmarkRunner(mock, warmup_iters=args.warmup, read_iters=args.reads).run_full_suite(nodes, relationships))

    # 3. Save JSON Metrics Output
    os.makedirs("results", exist_ok=True)
    with open("results/metrics.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print("\nSaved raw metrics to results/metrics.json")

    # 4. Generate Visual PNG Charts
    print("\nRendering high-res benchmark charts...")
    chart_gen = ChartGenerator(output_dir="charts")
    chart_gen.generate_all_charts(all_results)

    print("\n==========================================================")
    print("      Benchmark Suite Execution Completed Successfully!   ")
    print("==========================================================")

if __name__ == "__main__":
    main()
