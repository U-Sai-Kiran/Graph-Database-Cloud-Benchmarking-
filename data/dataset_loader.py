import csv
import random
import pandas as pd
from pathlib import Path
from typing import List, Dict, Tuple, Any
from .download_dataset import download_and_extract_snap_dataset

class DatasetLoader:
    def __init__(self, data_dir: Path = None, seed: int = 42, max_edges: int = None):
        self.data_paths = download_and_extract_snap_dataset()
        self.seed = seed
        self.max_edges = max_edges
        random.seed(seed)
        
        self.nodes_df = None
        self.edges_df = None
        self._load()
        
    def _load(self):
        print("[DatasetLoader] Loading CSVs into memory...")
        self.nodes_df = pd.read_csv(self.data_paths["nodes_csv"])
        self.edges_df = pd.read_csv(self.data_paths["edges_csv"])
        
        # Ensure correct column types
        self.nodes_df["id"] = self.nodes_df["id"].astype(int)
        self.nodes_df["ml_target"] = self.nodes_df["ml_target"].astype(int)
        self.nodes_df["name"] = self.nodes_df["name"].fillna("dev_" + self.nodes_df["id"].astype(str))
        
        self.edges_df["id_1"] = self.edges_df["id_1"].astype(int)
        self.edges_df["id_2"] = self.edges_df["id_2"].astype(int)
        
        if self.max_edges and len(self.edges_df) > self.max_edges:
            print(f"[DatasetLoader] Subsampling relationships to {self.max_edges}...")
            self.edges_df = self.edges_df.sample(n=self.max_edges, random_state=self.seed).reset_index(drop=True)
            
        print(f"[DatasetLoader] Loaded {len(self.nodes_df):,} Nodes and {len(self.edges_df):,} Relationships.")

    def get_nodes_list(self) -> List[Dict[str, Any]]:
        """Returns list of node dicts: {'id': int, 'name': str, 'ml_target': int}"""
        return self.nodes_df.to_dict(orient="records")

    def get_edges_list(self) -> List[Dict[str, int]]:
        """Returns list of edge dicts: {'src': int, 'dst': int}"""
        return [{"src": row.id_1, "dst": row.id_2} for row in self.edges_df.itertuples()]

    def get_node_batches(self, batch_size: int = 5000) -> List[List[Dict[str, Any]]]:
        nodes = self.get_nodes_list()
        return [nodes[i:i + batch_size] for i in range(0, len(nodes), batch_size)]

    def get_edge_batches(self, batch_size: int = 5000) -> List[List[Dict[str, int]]]:
        edges = self.get_edges_list()
        return [edges[i:i + batch_size] for i in range(0, len(edges), batch_size)]

    def get_sample_node_ids(self, n: int = 100) -> List[int]:
        """Returns a deterministic reproducible sample of node IDs for traversal and lookup queries."""
        all_ids = self.nodes_df["id"].tolist()
        rng = random.Random(self.seed)
        return rng.sample(all_ids, min(n, len(all_ids)))

    def get_high_degree_node_ids(self, n: int = 50) -> List[int]:
        """Returns top connected nodes for stress-testing deep traversals."""
        degree_series = pd.concat([self.edges_df["id_1"], self.edges_df["id_2"]]).value_counts()
        return degree_series.head(n).index.tolist()

if __name__ == "__main__":
    loader = DatasetLoader()
    print("Sample node:", loader.get_nodes_list()[0])
    print("Sample edge:", loader.get_edges_list()[0])
    print("Sample node IDs for traversal:", loader.get_sample_node_ids(5))
