import time
from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase, Driver
from .base import BaseDatabaseAdapter
from config import config

class Neo4jAdapter(BaseDatabaseAdapter):
    def __init__(self):
        super().__init__(name="neo4j", display_name="Neo4j AuraDB")
        self.uri = config.neo4j.uri
        self.user = config.neo4j.username
        self.password = config.neo4j.password
        self.database = config.neo4j.database
        self.driver: Optional[Driver] = None

    def connect(self) -> None:
        if not self.driver:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=100,
                connection_acquisition_timeout=30.0
            )
            self.driver.verify_connectivity()
            self.is_connected = True

    def close(self) -> None:
        if self.driver:
            self.driver.close()
            self.driver = None
            self.is_connected = False

    def _session(self):
        if self.database:
            return self.driver.session(database=self.database)
        return self.driver.session()

    def clear_database(self) -> None:
        with self._session() as session:
            # Batch delete to prevent memory limit issues on AuraDB
            session.run("MATCH (n:Developer) DETACH DELETE n")
            session.run("MATCH (t:TempInteraction) DETACH DELETE t")

    def create_schema_and_indexes(self) -> None:
        with self._session() as session:
            try:
                session.run("CREATE INDEX developer_id_idx IF NOT EXISTS FOR (d:Developer) ON (d.id)")
            except Exception as e:
                print(f"[Neo4j] Index (id) note: {e}")
            try:
                session.run("CREATE INDEX developer_target_idx IF NOT EXISTS FOR (d:Developer) ON (d.ml_target)")
            except Exception as e:
                print(f"[Neo4j] Index (ml_target) note: {e}")

    def load_nodes_batch(self, batch: List[Dict[str, Any]]) -> int:
        query = """
        UNWIND $batch AS row
        CREATE (d:Developer {id: row.id, name: row.name, ml_target: row.ml_target})
        """
        with self._session() as session:
            session.run(query, batch=batch)
        return len(batch)

    def load_edges_batch(self, batch: List[Dict[str, int]]) -> int:
        query = """
        UNWIND $batch AS row
        MATCH (src:Developer {id: row.src}), (dst:Developer {id: row.dst})
        CREATE (src)-[:FOLLOWS]->(dst)
        """
        with self._session() as session:
            session.run(query, batch=batch)
        return len(batch)

    def warmup(self) -> None:
        with self._session() as session:
            session.run("MATCH (d:Developer) RETURN d.id LIMIT 100").consume()
            session.run("MATCH (d:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(n) LIMIT 50").consume()

    def point_lookup(self, node_id: int) -> Optional[Dict[str, Any]]:
        query = "MATCH (d:Developer {id: $id}) RETURN d.id AS id, d.name AS name, d.ml_target AS ml_target"
        with self._session() as session:
            result = session.run(query, id=node_id)
            record = result.single()
            return dict(record) if record else None

    def filtered_lookup(self, ml_target: int, limit: int = 100) -> List[Dict[str, Any]]:
        query = "MATCH (d:Developer) WHERE d.ml_target = $ml_target RETURN d.id AS id, d.name AS name LIMIT $limit"
        with self._session() as session:
            result = session.run(query, ml_target=ml_target, limit=limit)
            return [dict(rec) for rec in result]

    def traversal_1hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(n:Developer) RETURN count(n) AS cnt"
        with self._session() as session:
            result = session.run(query, id=start_node_id)
            record = result.single()
            return record["cnt"] if record else 0

    def traversal_2hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        with self._session() as session:
            result = session.run(query, id=start_node_id)
            record = result.single()
            return record["cnt"] if record else 0

    def traversal_3hop(self, start_node_id: int) -> int:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->()-[:FOLLOWS]->()-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        with self._session() as session:
            result = session.run(query, id=start_node_id)
            record = result.single()
            return record["cnt"] if record else 0

    def aggregation_query(self) -> List[Dict[str, Any]]:
        query = "MATCH (d:Developer) RETURN d.ml_target AS category, count(d) AS total_developers"
        with self._session() as session:
            result = session.run(query)
            return [dict(rec) for rec in result]

    def mixed_read(self, node_id: int) -> Any:
        query = "MATCH (d:Developer {id: $id})-[:FOLLOWS]->(:Developer)-[:FOLLOWS]->(n:Developer) RETURN count(DISTINCT n) AS cnt"
        with self._session() as session:
            result = session.run(query, id=node_id)
            return result.single()

    def mixed_write(self, temp_id: int, target_id: int) -> Any:
        query = """
        CREATE (t:TempInteraction {id: $temp_id, ts: timestamp()})
        WITH t
        MATCH (d:Developer {id: $target_id})
        CREATE (t)-[:INTERACTED_WITH]->(d)
        """
        with self._session() as session:
            session.run(query, temp_id=temp_id, target_id=target_id)

    def cleanup_mixed_writes(self) -> None:
        with self._session() as session:
            session.run("MATCH (t:TempInteraction) DETACH DELETE t")

    def get_footprint(self) -> Dict[str, Any]:
        footprint = {
            "tier": "AuraDB Free",
            "advertised_specs": "1 vCPU, 1 GB RAM, 1 GB storage limit (max 200k nodes, 400k rels)",
            "memory_usage": "Not observable from client API",
            "stored_data_size": "Not observable directly"
        }
        try:
            with self._session() as session:
                rec_n = session.run("MATCH (d:Developer) RETURN count(d) AS count").single()
                footprint["node_count"] = rec_n["count"] if rec_n else 0
                rec_r = session.run("MATCH ()-[r:FOLLOWS]->() RETURN count(r) AS count").single()
                footprint["relationship_count"] = rec_r["count"] if rec_r else 0
        except Exception as e:
            footprint["error"] = str(e)
        return footprint
