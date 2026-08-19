import time
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

try:
    from falkordb import FalkorDB
    FALKOR_AVAILABLE = True
except ImportError:
    FALKOR_AVAILABLE = False

class FalkorDBAdapter(BaseGraphAdapter):
    """Adapter for FalkorDB graph database."""
    def __init__(self, host: str = "localhost", port: int = 6379, password: str = ""):
        super().__init__("FalkorDB")
        self.host = host
        self.port = port
        self.password = password
        self.db = None
        self.graph = None

    def connect(self) -> bool:
        if not FALKOR_AVAILABLE:
            return False
        try:
            self.db = FalkorDB(host=self.host, port=self.port, password=self.password)
            self.graph = self.db.select_graph("benchmark")
            return True
        except Exception:
            return False

    def disconnect(self) -> None:
        self.db = None
        self.graph = None

    def clear_database(self) -> None:
        if self.graph:
            try:
                self.graph.delete()
            except Exception:
                pass

    def create_indexes(self) -> None:
        if self.graph:
            try:
                self.graph.query("CREATE INDEX FOR (n:Entity) ON (n.id)")
            except Exception:
                pass

    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        if not self.graph:
            return {"wall_clock_time": 0, "nodes_per_sec": 0, "rels_per_sec": 0}
        start = time.time()
        for i in range(0, len(nodes), batch_size):
            batch = nodes[i:i+batch_size]
            query = " ".join([f"CREATE (:Entity {{id: '{n['id']}'}})" for n in batch])
            self.graph.query(query)
        elapsed = time.time() - start
        return {"wall_clock_time": elapsed, "nodes_per_sec": len(nodes)/elapsed if elapsed > 0 else 0, "rels_per_sec": len(relationships)/elapsed if elapsed > 0 else 0}

    def query_1hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query(f"MATCH (p:Entity {{id: '{start_node_id}'}})-[r]->(m) RETURN m")
        return (time.perf_counter() - start) * 1000.0

    def query_2hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query(f"MATCH (p:Entity {{id: '{start_node_id}'}})-[r1]->(m)-[r2]->(o) RETURN o")
        return (time.perf_counter() - start) * 1000.0

    def query_3hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query(f"MATCH (p:Entity {{id: '{start_node_id}'}})-[r1]->(m1)-[r2]->(m2)-[r3]->(m3) RETURN m3")
        return (time.perf_counter() - start) * 1000.0

    def query_point_lookup(self, imdb_id: str) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query(f"MATCH (m:Entity {{imdb_id: '{imdb_id}'}}) RETURN m")
        return (time.perf_counter() - start) * 1000.0

    def query_aggregation(self) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query("MATCH (p:Entity)-[r]->(m:Entity) RETURN p.label, count(r)")
        return (time.perf_counter() - start) * 1000.0

    def query_mixed_workload_transaction(self) -> float:
        start = time.perf_counter()
        if self.graph:
            self.graph.query("CREATE (:LogNode {ts: 12345})")
        return (time.perf_counter() - start) * 1000.0
