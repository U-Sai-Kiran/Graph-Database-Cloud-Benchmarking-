import time
from typing import List, Dict, Any, Optional
from falkordb import FalkorDB
import redis
from .base import BaseDatabaseAdapter
from config import config

class FalkorDBAdapter(BaseDatabaseAdapter):
    def __init__(self):
        super().__init__(name="falkordb", display_name="FalkorDB")
        self.host = config.falkordb.host
        self.port = config.falkordb.port
        self.username = config.falkordb.username
        self.password = config.falkordb.password
        self.graph_name = config.falkordb.graph_name
        self.client: Optional[FalkorDB] = None
        self.graph = None

    def connect(self) -> None:
        if not self.client:
            self.client = FalkorDB(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password
            )
            self.graph = self.client.select_graph(self.graph_name)
            self.is_connected = True

    def close(self) -> None:
        if self.client:
            self.client = None
            self.graph = None
            self.is_connected = False

    def clear_database(self) -> None:
        try:
            self.graph.delete()
        except Exception:
            pass
        # Re-select graph after deletion
        self.graph = self.client.select_graph(self.graph_name)

    def create_schema_and_indexes(self) -> None:
        try:
            self.graph.query("CREATE INDEX FOR (d:Developer) ON (d.id)")
        except Exception as e:
            print(f"[FalkorDB] Index (id) note: {e}")
        try:
            self.graph.query("CREATE INDEX FOR (d:Developer) ON (d.ml_target)")
        except Exception as e:
            print(f"[FalkorDB] Index (ml_target) note: {e}")

    def load_nodes_batch(self, batch: List[Dict[str, Any]]) -> int:
        query = """
        UNWIND $batch AS row
        CREATE (d:Developer {id: row.id, name: row.name, ml_target: row.ml_target})
        """
        self.graph.query(query, {"batch": batch})
        return len(batch)

    def load_edges_batch(self, batch: List[Dict[str, int]]) -> int:
        query = """
        UNWIND $batch AS row
        MATCH (src:Developer {id: row.src}), (dst:Developer {id: row.dst})
        CREATE (src)-[:FOLLOWS]->(dst)
        """
        self.graph.query(query, {"batch": batch})
        return len(batch)

    def warmup(self) -> None:
        self.graph.query("MATCH (d:Developer) RETURN d.id LIMIT 100")
        self.graph.query("MATCH (d:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(n) LIMIT 50")

    def point_lookup(self, node_id: int) -> Optional[Dict[str, Any]]:
        query = "MATCH (d:Developer {id: $id}) RETURN d.id AS id, d.name AS name, d.ml_target AS ml_target"
        res = self.graph.query(query, {"id": node_id})
        if res.result_set:
            row = res.result_set[0]
            return {"id": row[0], "name": row[1], "ml_target": row[2]}
        return None

    def filtered_lookup(self, ml_target: int, limit: int = 100) -> List[Dict[str, Any]]:
        query = "MATCH (d:Developer) WHERE d.ml_target = $ml_target RETURN d.id AS id, d.name AS name LIMIT 100"
        res = self.graph.query(query, {"ml_target": ml_target})
        return [{"id": row[0], "name": row[1]} for row in res.result_set]

    def traversal_1hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(n:Developer) RETURN count(n) AS cnt"
        res = self.graph.query(query, {"id": start_node_id})
        if res.result_set:
            return res.result_set[0][0]
        return 0

    def traversal_2hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        res = self.graph.query(query, {"id": start_node_id})
        if res.result_set:
            return res.result_set[0][0]
        return 0

    def traversal_3hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->()-[:FOLLOWS]->()-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        res = self.graph.query(query, {"id": start_node_id})
        if res.result_set:
            return res.result_set[0][0]
        return 0

    def aggregation_query(self) -> List[Dict[str, Any]]:
        query = "MATCH (d:Developer) RETURN d.ml_target AS category, count(d) AS total_developers"
        res = self.graph.query(query)
        return [{"category": row[0], "total_developers": row[1]} for row in res.result_set]

    def mixed_read(self, node_id: int) -> Any:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        return self.graph.query(query, {"id": node_id})

    def mixed_write(self, temp_id: int, target_id: int) -> Any:
        query = """
        CREATE (t:TempInteraction {id: $temp_id, ts: timestamp()})
        WITH t
        MATCH (d:Developer {id: $target_id})
        CREATE (t)-[:INTERACTED_WITH]->(d)
        """
        self.graph.query(query, {"temp_id": temp_id, "target_id": target_id})

    def cleanup_mixed_writes(self) -> None:
        try:
            self.graph.query("MATCH (t:TempInteraction) DELETE t")
        except Exception:
            pass

    def get_footprint(self) -> Dict[str, Any]:
        footprint = {
            "tier": "FalkorDB Cloud / Serverless Free Tier",
            "advertised_specs": "Redis-based In-Memory GraphBLAS Engine, 1 vCPU, 1 GB RAM",
            "memory_usage": "In-Memory GraphBLAS sparse matrices",
            "stored_data_size": "In-Memory GraphBLAS"
        }
        try:
            res_n = self.graph.query("MATCH (d:Developer) RETURN count(d) AS count")
            footprint["node_count"] = res_n.result_set[0][0] if res_n.result_set else 0
            res_r = self.graph.query("MATCH ()-[r:FOLLOWS]->() RETURN count(r) AS count")
            footprint["relationship_count"] = res_r.result_set[0][0] if res_r.result_set else 0
        except Exception as e:
            footprint["error"] = str(e)
        return footprint
