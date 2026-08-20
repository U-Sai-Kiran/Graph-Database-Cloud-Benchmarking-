import time
from typing import List, Dict, Any, Optional
from arango import ArangoClient
from arango.database import StandardDatabase
from .base import BaseDatabaseAdapter
from config import config

class ArangoDBAdapter(BaseDatabaseAdapter):
    def __init__(self):
        super().__init__(name="arangodb", display_name="ArangoDB Oasis")
        self.endpoint = config.arangodb.endpoint
        self.username = config.arangodb.username
        self.password = config.arangodb.password
        self.db_name = config.arangodb.database
        self.client: Optional[ArangoClient] = None
        self.db: Optional[StandardDatabase] = None
        self.v_col_name = config.arangodb.vertex_collection
        self.e_col_name = config.arangodb.edge_collection

    def connect(self) -> None:
        if not self.client:
            self.client = ArangoClient(hosts=self.endpoint)
            sys_db = self.client.db('_system', username=self.username, password=self.password)
            if not sys_db.has_database(self.db_name):
                sys_db.create_database(self.db_name)
            self.db = self.client.db(self.db_name, username=self.username, password=self.password)
            self.is_connected = True

    def close(self) -> None:
        if self.client:
            self.client = None
            self.db = None
            self.is_connected = False

    def clear_database(self) -> None:
        if self.db.has_collection(self.v_col_name):
            self.db.delete_collection(self.v_col_name)
        if self.db.has_collection(self.e_col_name):
            self.db.delete_collection(self.e_col_name)
        if self.db.has_collection("TempInteraction"):
            self.db.delete_collection("TempInteraction")
        if self.db.has_collection("INTERACTED_WITH"):
            self.db.delete_collection("INTERACTED_WITH")
            
        self.db.create_collection(self.v_col_name)
        self.db.create_collection(self.e_col_name, edge=True)
        self.db.create_collection("TempInteraction")
        self.db.create_collection("INTERACTED_WITH", edge=True)

    def create_schema_and_indexes(self) -> None:
        v_col = self.db.collection(self.v_col_name)
        try:
            v_col.add_persistent_index(fields=["id"], unique=True)
        except Exception as e:
            try:
                v_col.add_index(details={"type": "persistent", "fields": ["id"], "unique": True})
            except Exception as e2:
                print(f"[ArangoDB] Index (id) note: {e2}")
        try:
            v_col.add_persistent_index(fields=["ml_target"])
        except Exception as e:
            try:
                v_col.add_index(details={"type": "persistent", "fields": ["ml_target"]})
            except Exception as e2:
                print(f"[ArangoDB] Index (ml_target) note: {e2}")

    def load_nodes_batch(self, batch: List[Dict[str, Any]]) -> int:
        v_col = self.db.collection(self.v_col_name)
        docs = [
            {"_key": str(item["id"]), "id": item["id"], "name": item["name"], "ml_target": item["ml_target"]}
            for item in batch
        ]
        v_col.insert_many(docs, overwrite=True)
        return len(batch)

    def load_edges_batch(self, batch: List[Dict[str, int]]) -> int:
        e_col = self.db.collection(self.e_col_name)
        docs = [
            {"_from": f"{self.v_col_name}/{item['src']}", "_to": f"{self.v_col_name}/{item['dst']}"}
            for item in batch
        ]
        e_col.insert_many(docs, overwrite=True)
        return len(batch)

    def warmup(self) -> None:
        self.db.aql.execute(f"FOR d IN {self.v_col_name} LIMIT 100 RETURN d.id")
        self.db.aql.execute(f"WITH {self.v_col_name} FOR v IN 1..1 OUTBOUND '{self.v_col_name}/1' {self.e_col_name} RETURN v")

    def point_lookup(self, node_id: int) -> Optional[Dict[str, Any]]:
        # Fast direct key lookup or AQL
        v_col = self.db.collection(self.v_col_name)
        doc = v_col.get(str(node_id))
        if doc:
            return {"id": doc["id"], "name": doc["name"], "ml_target": doc["ml_target"]}
        return None

    def filtered_lookup(self, ml_target: int, limit: int = 100) -> List[Dict[str, Any]]:
        query = f"FOR d IN {self.v_col_name} FILTER d.ml_target == @target LIMIT @limit RETURN {{id: d.id, name: d.name}}"
        cursor = self.db.aql.execute(query, bind_vars={"target": ml_target, "limit": limit})
        return [doc for doc in cursor]

    def traversal_1hop(self, start_node_id: int) -> int:
        query = f"WITH {self.v_col_name} FOR v IN 1..1 OUTBOUND CONCAT('{self.v_col_name}/', @id) {self.e_col_name} COLLECT WITH COUNT INTO cnt RETURN cnt"
        cursor = self.db.aql.execute(query, bind_vars={"id": start_node_id})
        res = [doc for doc in cursor]
        return res[0] if res else 0

    def traversal_2hop(self, start_node_id: int) -> int:
        query = f"WITH {self.v_col_name} FOR v IN 2..2 OUTBOUND CONCAT('{self.v_col_name}/', @id) {self.e_col_name} RETURN DISTINCT v._key"
        cursor = self.db.aql.execute(query, bind_vars={"id": start_node_id})
        return len([doc for doc in cursor])

    def traversal_3hop(self, start_node_id: int) -> int:
        query = f"WITH {self.v_col_name} FOR v IN 3..3 OUTBOUND CONCAT('{self.v_col_name}/', @id) {self.e_col_name} RETURN DISTINCT v._key"
        cursor = self.db.aql.execute(query, bind_vars={"id": start_node_id})
        return len([doc for doc in cursor])

    def aggregation_query(self) -> List[Dict[str, Any]]:
        query = f"FOR d IN {self.v_col_name} COLLECT target = d.ml_target WITH COUNT INTO total RETURN {{category: target, total_developers: total}}"
        cursor = self.db.aql.execute(query)
        return [doc for doc in cursor]

    def mixed_read(self, node_id: int) -> Any:
        query = f"WITH {self.v_col_name} FOR v IN 2..2 OUTBOUND CONCAT('{self.v_col_name}/', @id) {self.e_col_name} RETURN DISTINCT v._key"
        cursor = self.db.aql.execute(query, bind_vars={"id": node_id})
        return [doc for doc in cursor]

    def mixed_write(self, temp_id: int, target_id: int) -> Any:
        t_col = self.db.collection("TempInteraction")
        i_col = self.db.collection("INTERACTED_WITH")
        t_col.insert({"_key": str(temp_id), "id": temp_id, "ts": time.time()})
        i_col.insert({"_from": f"TempInteraction/{temp_id}", "_to": f"{self.v_col_name}/{target_id}"})

    def cleanup_mixed_writes(self) -> None:
        if self.db.has_collection("TempInteraction"):
            self.db.collection("TempInteraction").truncate()
        if self.db.has_collection("INTERACTED_WITH"):
            self.db.collection("INTERACTED_WITH").truncate()

    def get_footprint(self) -> Dict[str, Any]:
        footprint = {
            "tier": "ArangoGraph Oasis Cloud Free Tier",
            "advertised_specs": "Multi-Model NoSQL Graph Engine, 1 vCPU, 1 GB RAM, 5 GB Storage",
            "memory_usage": "Not observable via client API",
            "stored_data_size": "Not directly observable via client API"
        }
        try:
            footprint["node_count"] = self.db.collection(self.v_col_name).count()
            footprint["relationship_count"] = self.db.collection(self.e_col_name).count()
        except Exception as e:
            footprint["error"] = str(e)
        return footprint
