import os
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, Any, List

class ChartGenerator:
    """
    Renders high-resolution, dark-themed charts comparing graph database metrics.
    Generates PNG assets for README embedding.
    """
    def __init__(self, output_dir: str = "charts"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        # Modern dark theme visual style
        plt.style.use('dark_background')
        self.colors = ['#4A90E2', '#50E3C2', '#F5A623', '#BD10E0', '#9013FE']

    def generate_all_charts(self, results: List[Dict[str, Any]]) -> List[str]:
        platforms = [r["platform"] for r in results]
        generated = []
        
        g1 = self._plot_ingest_throughput(results, platforms)
        g2 = self._plot_traversal_latencies(results, platforms)
        g3 = self._plot_lookup_and_aggregation(results, platforms)
        g4 = self._plot_concurrency_scaling(results, platforms)
        
        generated.extend([g1, g2, g3, g4])
        print(f"Generated {len(generated)} benchmark visual charts in '{self.output_dir}/'")
        return generated

    def _plot_ingest_throughput(self, results: List[Dict[str, Any]], platforms: List[str]) -> str:
        fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
        x = np.arange(len(platforms))
        width = 0.35

        nodes_sec = [r["data_loading"]["nodes_per_sec"] for r in results]
        rels_sec = [r["data_loading"]["rels_per_sec"] for r in results]

        rects1 = ax.bar(x - width/2, nodes_sec, width, label='Nodes/sec', color='#4A90E2')
        rects2 = ax.bar(x + width/2, rels_sec, width, label='Relationships/sec', color='#50E3C2')

        ax.set_ylabel('Ingest Speed (items / sec)', fontsize=12, color='white')
        ax.set_title('Data Loading Ingest Throughput (Higher is Better)', fontsize=14, pad=15, fontweight='bold', color='white')
        ax.set_xticks(x)
        ax.set_xticklabels(platforms, fontsize=10, rotation=15)
        ax.legend(framealpha=0.3)
        ax.grid(axis='y', linestyle='--', alpha=0.3)

        path = os.path.join(self.output_dir, "ingest_throughput.png")
        plt.tight_layout()
        plt.savefig(path)
        plt.close()
        return path

    def _plot_traversal_latencies(self, results: List[Dict[str, Any]], platforms: List[str]) -> str:
        fig, ax = plt.subplots(figsize=(10, 6), dpi=300)
        x = np.arange(len(platforms))
        width = 0.25

        h1_p95 = [r["traversals"]["1-hop"]["p95"] for r in results]
        h2_p95 = [r["traversals"]["2-hop"]["p95"] for r in results]
        h3_p95 = [r["traversals"]["3-hop"]["p95"] for r in results]

        ax.bar(x - width, h1_p95, width, label='1-Hop (p95 ms)', color='#50E3C2')
        ax.bar(x, h2_p95, width, label='2-Hop (p95 ms)', color='#F5A623')
        ax.bar(x + width, h3_p95, width, label='3-Hop (p95 ms)', color='#BD10E0')

        ax.set_ylabel('Latency (ms - Log Scale)', fontsize=12, color='white')
        ax.set_yscale('log')
        ax.set_title('Multi-Hop Traversal Latency (p95 - Lower is Better)', fontsize=14, pad=15, fontweight='bold', color='white')
        ax.set_xticks(x)
        ax.set_xticklabels(platforms, fontsize=10, rotation=15)
        ax.legend(framealpha=0.3)
        ax.grid(axis='y', linestyle='--', alpha=0.3)

        path = os.path.join(self.output_dir, "traversal_latencies.png")
        plt.tight_layout()
        plt.savefig(path)
        plt.close()
        return path

    def _plot_lookup_and_aggregation(self, results: List[Dict[str, Any]], platforms: List[str]) -> str:
        fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
        x = np.arange(len(platforms))
        width = 0.35

        lookup_p95 = [r["lookups"]["point_lookup"]["p95"] for r in results]
        agg_p95 = [r["aggregations"]["group_by"]["p95"] for r in results]

        ax.bar(x - width/2, lookup_p95, width, label='Point Lookup (p95 ms)', color='#4A90E2')
        ax.bar(x + width/2, agg_p95, width, label='Aggregation (p95 ms)', color='#9013FE')

        ax.set_ylabel('Latency (ms)', fontsize=12, color='white')
        ax.set_title('Point Lookup & Aggregation Latency (Lower is Better)', fontsize=14, pad=15, fontweight='bold', color='white')
        ax.set_xticks(x)
        ax.set_xticklabels(platforms, fontsize=10, rotation=15)
        ax.legend(framealpha=0.3)
        ax.grid(axis='y', linestyle='--', alpha=0.3)

        path = os.path.join(self.output_dir, "lookup_aggregation.png")
        plt.tight_layout()
        plt.savefig(path)
        plt.close()
        return path

    def _plot_concurrency_scaling(self, results: List[Dict[str, Any]], platforms: List[str]) -> str:
        fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
        clients = [1, 10, 40]

        for i, r in enumerate(results):
            qps_vals = [r["mixed_workload"][f"clients_{c}"] for c in clients]
            ax.plot(clients, qps_vals, marker='o', linewidth=2.5, label=r["platform"], color=self.colors[i % len(self.colors)])

        ax.set_xlabel('Concurrent Clients', fontsize=12, color='white')
        ax.set_ylabel('Throughput (Queries / Sec)', fontsize=12, color='white')
        ax.set_title('Mixed Workload Concurrency Scalability Sweep (Higher is Better)', fontsize=14, pad=15, fontweight='bold', color='white')
        ax.set_xticks(clients)
        ax.legend(framealpha=0.3)
        ax.grid(linestyle='--', alpha=0.3)

        path = os.path.join(self.output_dir, "concurrency_scaling.png")
        plt.tight_layout()
        plt.savefig(path)
        plt.close()
        return path
