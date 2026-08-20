import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class CognoDBConfig:
    uri: str = os.getenv("COGNODB_URI", "")
    user: str = os.getenv("COGNODB_USER", "cognodb")
    password: str = os.getenv("COGNODB_PASSWORD", "")
    database: Optional[str] = None

@dataclass
class Neo4jConfig:
    uri: str = os.getenv("NEO4J_URI", "")
    username: str = os.getenv("NEO4J_USERNAME", "neo4j")
    password: str = os.getenv("NEO4J_PASSWORD", "")
    database: Optional[str] = os.getenv("NEO4J_DATABASE", None)

@dataclass
class MemgraphConfig:
    host: str = os.getenv("MEMGRAPH_HOST", "localhost")
    port: int = int(os.getenv("MEMGRAPH_PORT", "7687"))
    username: str = os.getenv("MEMGRAPH_USERNAME", "")
    password: str = os.getenv("MEMGRAPH_PASSWORD", "")
    use_ssl: bool = True
    
    @property
    def bolt_uri(self) -> str:
        # Memgraph cloud instances typically use SSL with self-signed certificate
        if self.use_ssl:
            return f"bolt+ssc://{self.host}:{self.port}"
        return f"bolt://{self.host}:{self.port}"

@dataclass
class FalkorDBConfig:
    host: str = os.getenv("FALKORDB_HOST", "localhost")
    port: int = int(os.getenv("FALKORDB_PORT", "6379"))
    username: str = os.getenv("FALKORDB_USERNAME", "falkordb")
    password: str = os.getenv("FALKORDB_PASSWORD", "")
    graph_name: str = os.getenv("FALKORDB_GRAPH", "benchmark_graph")

@dataclass
class ArangoDBConfig:
    endpoint: str = os.getenv("ARANGODB_ENDPOINT", "http://localhost:8529")
    username: str = os.getenv("ARANGODB_USERNAME", "root")
    password: str = os.getenv("ARANGODB_PASSWORD", "")
    database: str = os.getenv("ARANGODB_DATABASE", "benchmark_db")
    vertex_collection: str = "Developer"
    edge_collection: str = "FOLLOWS"
    graph_name: str = "github_graph"

@dataclass
class BenchmarkConfig:
    cogno: CognoDBConfig = field(default_factory=CognoDBConfig)
    neo4j: Neo4jConfig = field(default_factory=Neo4jConfig)
    memgraph: MemgraphConfig = field(default_factory=MemgraphConfig)
    falkordb: FalkorDBConfig = field(default_factory=FalkorDBConfig)
    arangodb: ArangoDBConfig = field(default_factory=ArangoDBConfig)
    
    # Workload parameters
    warmup_iterations: int = 10
    query_iterations: int = 100
    batch_size: int = 5000
    concurrency_levels: tuple = (1, 10, 20, 40)
    mixed_workload_duration: int = 15  # seconds per concurrency level
    mixed_read_ratio: float = 0.8       # 80% read, 20% write

config = BenchmarkConfig()
