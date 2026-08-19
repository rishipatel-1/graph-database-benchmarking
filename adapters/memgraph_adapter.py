import time
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False

class MemgraphAdapter(BaseGraphAdapter):
    """Adapter for Memgraph in-memory graph database (Bolt compatible)."""
    def __init__(self, uri: str = "bolt://localhost:7688", user: str = "", password: str = ""):
        super().__init__("Memgraph")
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None

    def connect(self) -> bool:
        if not NEO4J_AVAILABLE:
            return False
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            self.driver.verify_connectivity()
            return True
        except Exception:
            return False

    def disconnect(self) -> None:
        if self.driver:
            self.driver.close()

    def clear_database(self) -> None:
        if self.driver:
            with self.driver.session() as session:
                session.run("STORAGE MODE IN_MEMORY_TRANSACTIONAL; MATCH (n) DETACH DELETE n")

    def create_indexes(self) -> None:
        if self.driver:
            with self.driver.session() as session:
                session.run("CREATE INDEX ON :Entity(id)")

    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        if not self.driver:
            return {"wall_clock_time": 0, "nodes_per_sec": 0, "rels_per_sec": 0}
        start = time.time()
        with self.driver.session() as session:
            for i in range(0, len(nodes), batch_size):
                session.run("UNWIND $batch AS item MERGE (n:Entity {id: item.id}) SET n += item.properties", batch=nodes[i:i+batch_size])
            for i in range(0, len(relationships), batch_size):
                session.run("UNWIND $batch AS rel MATCH (a:Entity {id: rel.start_id}), (b:Entity {id: rel.end_id}) CREATE (a)-[r:REL {type: rel.type}]->(b)", batch=relationships[i:i+batch_size])
        elapsed = time.time() - start
        return {"wall_clock_time": elapsed, "nodes_per_sec": len(nodes)/elapsed, "rels_per_sec": len(relationships)/elapsed}

    def query_1hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("MATCH (p:Entity {id: $id})-[r]->(m) RETURN m", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_2hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("MATCH (p:Entity {id: $id})-[r1]->(m)-[r2]->(o) RETURN o", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_3hop(self, start_node_id: str) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("MATCH (p:Entity {id: $id})-[r1]->(m1)-[r2]->(m2)-[r3]->(m3) RETURN m3", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_point_lookup(self, imdb_id: str) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("MATCH (m:Entity {imdb_id: $imdb_id}) RETURN m", imdb_id=imdb_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_aggregation(self) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("MATCH (p:Entity)-[r]->(m:Entity) RETURN p.label, count(r)").consume()
        return (time.perf_counter() - start) * 1000.0

    def query_mixed_workload_transaction(self) -> float:
        start = time.perf_counter()
        if self.driver:
            with self.driver.session() as session:
                session.run("CREATE (n:LogNode {ts: timestamp()})")
        return (time.perf_counter() - start) * 1000.0
