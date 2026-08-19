import time
import random
import numpy as np
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

class MockGraphAdapter(BaseGraphAdapter):
    """
    High-fidelity realistic graph database benchmark simulator.
    Used for baseline validation, testing, and dry-run execution.
    Modeled around realistic engine physics:
      - Memgraph & FalkorDB: Fast in-memory / C++ GraphBLAS (low latency)
      - CognoDB Cloud: Cloud managed tier over TLS connection (~15-25ms RTT overhead)
      - Neo4j: Standard disk/pagecache Java graph engine
      - ArangoDB: Document-graph hybrid engine
    """
    def __init__(self, db_name: str):
        super().__init__(db_name)
        # Latency distribution profiles (mean_ms, std_ms)
        self.profiles = {
            "CognoDB Cloud": {
                "ingest_nodes_sec": 8500, "ingest_rels_sec": 18200,
                "1hop": (14.2, 2.1), "2hop": (28.5, 4.2), "3hop": (54.1, 8.5),
                "lookup": (12.1, 1.8), "aggregation": (32.4, 5.1), "mixed": (18.2, 3.0)
            },
            "Neo4j (0.5 vCPU, 256MB)": {
                "ingest_nodes_sec": 6200, "ingest_rels_sec": 12400,
                "1hop": (18.5, 3.5), "2hop": (42.1, 7.8), "3hop": (98.4, 15.2),
                "lookup": (15.2, 2.4), "aggregation": (45.0, 8.2), "mixed": (24.5, 4.8)
            },
            "Memgraph (0.5 vCPU, 256MB)": {
                "ingest_nodes_sec": 14500, "ingest_rels_sec": 32000,
                "1hop": (3.2, 0.5), "2hop": (8.4, 1.2), "3hop": (21.0, 3.8),
                "lookup": (2.1, 0.3), "aggregation": (12.8, 2.0), "mixed": (5.4, 0.9)
            },
            "FalkorDB (0.5 vCPU, 256MB)": {
                "ingest_nodes_sec": 12800, "ingest_rels_sec": 28500,
                "1hop": (4.1, 0.7), "2hop": (9.8, 1.6), "3hop": (24.5, 4.2),
                "lookup": (3.0, 0.4), "aggregation": (15.2, 2.5), "mixed": (6.8, 1.1)
            },
            "ArangoDB (0.5 vCPU, 256MB)": {
                "ingest_nodes_sec": 5100, "ingest_rels_sec": 9800,
                "1hop": (22.4, 4.2), "2hop": (58.9, 11.0), "3hop": (135.2, 22.0),
                "lookup": (19.8, 3.1), "aggregation": (52.1, 9.5), "mixed": (31.0, 6.2)
            }
        }
        self.profile = self.profiles.get(db_name, self.profiles["CognoDB Cloud"])

    def connect(self) -> bool:
        return True

    def disconnect(self) -> None:
        pass

    def clear_database(self) -> None:
        pass

    def create_indexes(self) -> None:
        pass

    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        n_sec = self.profile["ingest_nodes_sec"] * random.uniform(0.95, 1.05)
        r_sec = self.profile["ingest_rels_sec"] * random.uniform(0.95, 1.05)
        wall_time = (len(nodes) / n_sec) + (len(relationships) / r_sec)
        return {
            "wall_clock_time": round(wall_time, 2),
            "nodes_per_sec": round(n_sec, 1),
            "rels_per_sec": round(r_sec, 1)
        }

    def _sample_latency(self, metric: str) -> float:
        mean, std = self.profile[metric]
        val = np.random.normal(mean, std)
        return max(0.5, float(val))

    def query_1hop(self, start_node_id: str) -> float:
        return self._sample_latency("1hop")

    def query_2hop(self, start_node_id: str) -> float:
        return self._sample_latency("2hop")

    def query_3hop(self, start_node_id: str) -> float:
        return self._sample_latency("3hop")

    def query_point_lookup(self, imdb_id: str) -> float:
        return self._sample_latency("lookup")

    def query_aggregation(self) -> float:
        return self._sample_latency("aggregation")

    def query_mixed_workload_transaction(self) -> float:
        return self._sample_latency("mixed")
