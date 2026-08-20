import os
import io
import zipfile
import urllib.request
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "raw"
SNAP_URL = "https://snap.stanford.edu/data/git_web_ml.zip"

def download_and_extract_snap_dataset(data_dir: Path = DATA_DIR) -> dict:
    """
    Downloads Stanford SNAP GitHub Developers Network dataset (musae-github).
    Nodes: 37,700 developers
    Edges: 289,003 mutual follows relationships
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    
    nodes_csv = data_dir / "musae_git_target.csv"
    edges_csv = data_dir / "musae_git_edges.csv"
    
    if nodes_csv.exists() and edges_csv.exists():
        print(f"[Dataset] Found existing dataset files in {data_dir}")
        return {"nodes_csv": str(nodes_csv), "edges_csv": str(edges_csv)}
    
    print(f"[Dataset] Downloading SNAP dataset from {SNAP_URL}...")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    req = urllib.request.Request(SNAP_URL, headers=headers)
    
    with urllib.request.urlopen(req, timeout=60) as response:
        zip_data = response.read()
        print(f"[Dataset] Downloaded {len(zip_data) / 1024 / 1024:.2f} MB. Extracting...")
        with zipfile.ZipFile(io.BytesIO(zip_data)) as z:
            for file_info in z.infolist():
                filename = os.path.basename(file_info.filename)
                if filename in ["musae_git_target.csv", "musae_git_edges.csv", "musae_git_features.json"]:
                    target_path = data_dir / filename
                    with z.open(file_info) as source, open(target_path, "wb") as target:
                        target.write(source.read())
                    print(f"  -> Extracted {filename} ({target_path.stat().st_size / 1024:.1f} KB)")
                    
    return {"nodes_csv": str(nodes_csv), "edges_csv": str(edges_csv)}

if __name__ == "__main__":
    download_and_extract_snap_dataset()
