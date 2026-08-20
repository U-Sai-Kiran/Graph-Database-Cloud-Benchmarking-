from .base import BaseDatabaseAdapter
from .cognodb_adapter import CognoDBAdapter
from .neo4j_adapter import Neo4jAdapter
from .memgraph_adapter import MemgraphAdapter
from .falkordb_adapter import FalkorDBAdapter
from .arangodb_adapter import ArangoDBAdapter

ADAPTERS = {
    "cognodb": CognoDBAdapter,
    "neo4j": Neo4jAdapter,
    "memgraph": MemgraphAdapter,
    "falkordb": FalkorDBAdapter,
    "arangodb": ArangoDBAdapter,
}

def get_adapter(name: str) -> BaseDatabaseAdapter:
    name_lower = name.lower()
    if name_lower not in ADAPTERS:
        raise ValueError(f"Unknown database: {name}. Available: {list(ADAPTERS.keys())}")
    return ADAPTERS[name_lower]()

__all__ = [
    "BaseDatabaseAdapter",
    "CognoDBAdapter",
    "Neo4jAdapter",
    "MemgraphAdapter",
    "FalkorDBAdapter",
    "ArangoDBAdapter",
    "ADAPTERS",
    "get_adapter",
]
