from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class BaseDatabaseAdapter(ABC):
    def __init__(self, name: str, display_name: str):
        self.name = name
        self.display_name = display_name
        self.is_connected = False

    @abstractmethod
    def connect(self) -> None:
        """Establish connection to the graph database."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close connection and release resources."""
        pass

    @abstractmethod
    def clear_database(self) -> None:
        """Purge all test nodes and relationships from the database."""
        pass

    @abstractmethod
    def create_schema_and_indexes(self) -> None:
        """Create necessary indexes for Developer(id) and Developer(ml_target)."""
        pass

    @abstractmethod
    def load_nodes_batch(self, batch: List[Dict[str, Any]]) -> int:
        """Ingest a batch of developer nodes. Returns count of loaded nodes."""
        pass

    @abstractmethod
    def load_edges_batch(self, batch: List[Dict[str, int]]) -> int:
        """Ingest a batch of FOLLOWS relationships. Returns count of loaded edges."""
        pass

    @abstractmethod
    def warmup(self) -> None:
        """Execute a warm-up sequence before benchmark measurements."""
        pass

    @abstractmethod
    def point_lookup(self, node_id: int) -> Optional[Dict[str, Any]]:
        """Point lookup for a single Developer by primary ID."""
        pass

    @abstractmethod
    def filtered_lookup(self, ml_target: int, limit: int = 100) -> List[Dict[str, Any]]:
        """Filtered lookup on Developer(ml_target == target) with limit."""
        pass

    @abstractmethod
    def traversal_1hop(self, start_node_id: int) -> int:
        """1-hop neighbor count traversal from start node."""
        pass

    @abstractmethod
    def traversal_2hop(self, start_node_id: int) -> int:
        """2-hop distinct neighbor count traversal from start node."""
        pass

    @abstractmethod
    def traversal_3hop(self, start_node_id: int) -> int:
        """3-hop distinct neighbor count traversal from start node."""
        pass

    @abstractmethod
    def aggregation_query(self) -> List[Dict[str, Any]]:
        """Group-by style aggregation query (e.g. developers per ml_target)."""
        pass

    @abstractmethod
    def mixed_read(self, node_id: int) -> Any:
        """Read operation for mixed concurrent workload (e.g. 2-hop traversal)."""
        pass

    @abstractmethod
    def mixed_write(self, temp_id: int, target_id: int) -> Any:
        """Write operation for mixed concurrent workload (create interaction node & edge)."""
        pass

    @abstractmethod
    def cleanup_mixed_writes(self) -> None:
        """Clean up temporary nodes/edges created during mixed workload."""
        pass

    @abstractmethod
    def get_footprint(self) -> Dict[str, Any]:
        """Fetch database storage size, memory, and specs if observable."""
        pass

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
