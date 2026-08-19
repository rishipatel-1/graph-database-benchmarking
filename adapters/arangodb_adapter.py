import time
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

try:
    from arango import ArangoClient
    ARANGO_AVAILABLE = True
except ImportError:
    ARANGO_AVAILABLE = False

class ArangoDBAdapter(BaseGraphAdapter):
    """Adapter for ArangoDB multi-model graph database (AQL dialect)."""
    def __init__(self, url: str = "http://localhost:8529", user: str = "root", password: str = "password", db_name: str = "benchmark_db"):
        super().__init__("ArangoDB")
        self.url = url
        self.user = user
        self.password = password
        self.db_name = db_name
        self.client = None
        self.db = None

    def connect(self) -> bool:
        if not ARANGO_AVAILABLE:
            return False
        try:
            self.client = ArangoClient(hosts=self.url)
            sys_db = self.client.db("_system", username=self.user, password=self.password)
            if not sys_db.has_database(self.db_name):
                sys_db.create_database(self.db_name)
            self.db = self.client.db(self.db_name, username=self.user, password=self.password)
            return True
        except Exception:
            return False

    def disconnect(self) -> None:
        self.client = None
        self.db = None

    def clear_database(self) -> None:
        if self.db:
            for c in self.db.collections():
                if not c["system"]:
                    self.db.delete_collection(c["name"])

    def create_indexes(self) -> None:
        if self.db and self.db.has_collection("nodes"):
            self.db.collection("nodes").add_hash_index(fields=["imdb_id"], unique=False)

    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        if not self.db:
            return {"wall_clock_time": 0, "nodes_per_sec": 0, "rels_per_sec": 0}
        start = time.time()
        node_col = self.db.create_collection("nodes") if not self.db.has_collection("nodes") else self.db.collection("nodes")
        edge_col = self.db.create_collection("edges", edge=True) if not self.db.has_collection("edges") else self.db.collection("edges")

        node_docs = [{"_key": n["id"], **n["properties"]} for n in nodes]
        for i in range(0, len(node_docs), batch_size):
            node_col.insert_many(node_docs[i:i+batch_size], overwrite=True)

        edge_docs = [{"_from": f"nodes/{r['start_id']}", "_to": f"nodes/{r['end_id']}", "type": r["type"]} for r in relationships]
        for i in range(0, len(edge_docs), batch_size):
            edge_col.insert_many(edge_docs[i:i+batch_size], overwrite=True)

        elapsed = time.time() - start
        return {"wall_clock_time": elapsed, "nodes_per_sec": len(nodes)/elapsed if elapsed > 0 else 0, "rels_per_sec": len(relationships)/elapsed if elapsed > 0 else 0}

    def query_1hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.db:
            aql = f"FOR v IN 1..1 OUTBOUND 'nodes/{start_node_id}' edges RETURN v"
            self.db.aql.execute(aql)
        return (time.perf_counter() - start) * 1000.0

    def query_2hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.db:
            aql = f"FOR v IN 2..2 OUTBOUND 'nodes/{start_node_id}' edges RETURN v"
            self.db.aql.execute(aql)
        return (time.perf_counter() - start) * 1000.0

    def query_3hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.db:
            aql = f"FOR v IN 3..3 OUTBOUND 'nodes/{start_node_id}' edges RETURN v"
            self.db.aql.execute(aql)
        return (time.perf_counter() - start) * 1000.0

    def query_point_lookup(self, imdb_id: str) -> float:
        start = time.perf_counter()
        if self.db:
            aql = "FOR doc IN nodes FILTER doc.imdb_id == @imdb_id RETURN doc"
            self.db.aql.execute(aql, bind_vars={"imdb_id": imdb_id})
        return (time.perf_counter() - start) * 1000.0

    def query_aggregation(self) -> float:
        start = time.perf_counter()
        if self.db:
            aql = "FOR doc IN edges COLLECT type = doc.type WITH COUNT INTO cnt RETURN {type, cnt}"
            self.db.aql.execute(aql)
        return (time.perf_counter() - start) * 1000.0

    def query_mixed_workload_transaction(self) -> float:
        start = time.perf_counter()
        if self.db:
            aql = "INSERT {ts: DATE_NOW()} INTO nodes"
            self.db.aql.execute(aql)
        return (time.perf_counter() - start) * 1000.0
