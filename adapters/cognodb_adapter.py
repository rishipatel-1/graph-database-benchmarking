import time
from typing import List, Dict, Any
from adapters.base import BaseGraphAdapter

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False

class CognoDBAdapter(BaseGraphAdapter):
    """
    Official Adapter for CognoDB Cloud using official Neo4j Bolt driver over TLS (bolt+s://).
    Follows Section 3 of Wexa AI assignment specs.
    """
    def __init__(self, uri: str, user: str = "cognodb", password: str = ""):
        super().__init__("CognoDB Cloud")
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None

    def connect(self) -> bool:
        if not NEO4J_AVAILABLE:
            print("[CognoDB] neo4j library not installed.")
            return False
        if not self.uri or not self.password or "<instance-id>" in self.uri:
            print("[CognoDB] Live URI/password not configured in .env")
            return False
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            self.driver.verify_connectivity()
            print(f"[CognoDB Cloud] Connected successfully to {self.uri}")
            return True
        except Exception as e:
            print(f"[CognoDB Cloud] Connection failed: {e}")
            return False

    def disconnect(self) -> None:
        if self.driver:
            self.driver.close()

    def clear_database(self) -> None:
        if not self.driver:
            return
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def create_indexes(self) -> None:
        if not self.driver:
            return
        with self.driver.session() as session:
            try:
                session.run("CREATE INDEX person_id_idx IF NOT EXISTS FOR (p:Person) ON (p.id)")
                session.run("CREATE INDEX movie_id_idx IF NOT EXISTS FOR (m:Movie) ON (m.id)")
                session.run("CREATE INDEX movie_imdb_idx IF NOT EXISTS FOR (m:Movie) ON (m.imdb_id)")
            except Exception as e:
                print(f"[CognoDB Index Notice] {e}")

    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        if not self.driver:
            return {"wall_clock_time": 0, "nodes_per_sec": 0, "rels_per_sec": 0}

        start_time = time.time()
        with self.driver.session() as session:
            # Batch load Persons
            persons = [n for n in nodes if n.get("label") == "Person"]
            for i in range(0, len(persons), batch_size):
                batch = persons[i:i+batch_size]
                session.run("""
                UNWIND $batch AS item
                MERGE (p:Person {id: item.id})
                SET p += item.properties
                """, batch=batch)

            # Batch load Movies
            movies = [n for n in nodes if n.get("label") == "Movie"]
            for i in range(0, len(movies), batch_size):
                batch = movies[i:i+batch_size]
                session.run("""
                UNWIND $batch AS item
                MERGE (m:Movie {id: item.id})
                SET m += item.properties
                """, batch=batch)

            # Batch load Genres
            genres = [n for n in nodes if n.get("label") == "Genre"]
            if genres:
                session.run("""
                UNWIND $batch AS item
                MERGE (g:Genre {id: item.id})
                SET g += item.properties
                """, batch=genres)

            # Batch load ACTED_IN relationships
            acted_in = [r for r in relationships if r.get("type") == "ACTED_IN"]
            for i in range(0, len(acted_in), batch_size):
                batch = acted_in[i:i+batch_size]
                session.run("""
                UNWIND $batch AS rel
                MATCH (p:Person {id: rel.start_id})
                MATCH (m:Movie {id: rel.end_id})
                CREATE (p)-[:ACTED_IN]->(m)
                """, batch=batch)

            # Batch load DIRECTED relationships
            directed = [r for r in relationships if r.get("type") == "DIRECTED"]
            for i in range(0, len(directed), batch_size):
                batch = directed[i:i+batch_size]
                session.run("""
                UNWIND $batch AS rel
                MATCH (p:Person {id: rel.start_id})
                MATCH (m:Movie {id: rel.end_id})
                CREATE (p)-[:DIRECTED]->(m)
                """, batch=batch)

            # Batch load IN_GENRE relationships
            in_genre = [r for r in relationships if r.get("type") == "IN_GENRE"]
            for i in range(0, len(in_genre), batch_size):
                batch = in_genre[i:i+batch_size]
                session.run("""
                UNWIND $batch AS rel
                MATCH (m:Movie {id: rel.start_id})
                MATCH (g:Genre {id: rel.end_id})
                CREATE (m)-[:IN_GENRE]->(g)
                """, batch=batch)

        elapsed = time.time() - start_time
        return {
            "wall_clock_time": round(elapsed, 2),
            "nodes_per_sec": round(len(nodes) / elapsed, 1) if elapsed > 0 else 0,
            "rels_per_sec": round(len(relationships) / elapsed, 1) if elapsed > 0 else 0
        }

    def query_1hop(self, start_node_id: str) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (p:Person {id: $id})-[:ACTED_IN]->(m:Movie) RETURN m", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_2hop(self, start_node_id: str) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (p:Person {id: $id})-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(coActor:Person) RETURN coActor", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_3hop(self, start_node_id: str) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (p:Person {id: $id})-[:ACTED_IN]->(m1:Movie)<-[:ACTED_IN]-(coActor:Person)-[:ACTED_IN]->(m2:Movie) RETURN m2", id=start_node_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_point_lookup(self, imdb_id: str) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (m:Movie {imdb_id: $imdb_id}) RETURN m", imdb_id=imdb_id).consume()
        return (time.perf_counter() - start) * 1000.0

    def query_aggregation(self) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (p:Person)-[r:ACTED_IN]->(m:Movie) RETURN p.name, count(r) AS movie_count ORDER BY movie_count DESC LIMIT 10").consume()
        return (time.perf_counter() - start) * 1000.0

    def query_mixed_workload_transaction(self) -> float:
        if not self.driver:
            return 0.0
        start = time.perf_counter()
        with self.driver.session() as session:
            session.run("MATCH (m:Movie) RETURN count(m) AS total").consume()
        return (time.perf_counter() - start) * 1000.0
