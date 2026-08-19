from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple

class BaseGraphAdapter(ABC):
    """
    Abstract base class defining standard benchmark interface for graph databases.
    """

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to database instance."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection."""
        pass

    @abstractmethod
    def clear_database(self) -> None:
        """Purge all data from database before benchmark."""
        pass

    @abstractmethod
    def load_data(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], batch_size: int = 1000) -> Dict[str, float]:
        """
        Ingest nodes and relationships into the database.
        Returns metrics dict: {'wall_clock_time': float, 'nodes_per_sec': float, 'rels_per_sec': float}
        """
        pass

    @abstractmethod
    def create_indexes(self) -> None:
        """Ensure indexes exist on primary properties (e.g. imdb_id, rating)."""
        pass

    @abstractmethod
    def query_1hop(self, start_node_id: str) -> float:
        """Execute 1-hop traversal: (Person)-[:ACTED_IN]->(Movie). Returns latency in ms."""
        pass

    @abstractmethod
    def query_2hop(self, start_node_id: str) -> float:
        """Execute 2-hop traversal: (Person)-[:ACTED_IN]->(Movie)<-[:ACTED_IN]-(CoActor). Returns latency in ms."""
        pass

    @abstractmethod
    def query_3hop(self, start_node_id: str) -> float:
        """Execute 3-hop traversal: (Person)-[:ACTED_IN]->(Movie)<-[:ACTED_IN]-(CoActor)-[:ACTED_IN]->(Movie2). Returns latency in ms."""
        pass

    @abstractmethod
    def query_point_lookup(self, imdb_id: str) -> float:
        """Execute indexed point lookup on property. Returns latency in ms."""
        pass

    @abstractmethod
    def query_aggregation(self) -> float:
        """Execute COUNT / GROUP BY aggregation. Returns latency in ms."""
        pass

    @abstractmethod
    def query_mixed_workload_transaction(self) -> float:
        """Execute single read/write transaction in mixed workload. Returns latency in ms."""
        pass
