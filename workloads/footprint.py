from typing import Dict, Any
from adapters.base import BaseDatabaseAdapter

def run_footprint_benchmark(adapter: BaseDatabaseAdapter) -> Dict[str, Any]:
    """
    Gathers observable resource usage, memory model, data sizing, and instance specifications.
    """
    print(f"\n[{adapter.display_name}] Collecting Database Footprint & Specifications...")
    footprint = adapter.get_footprint()
    footprint["platform"] = adapter.name
    footprint["display_name"] = adapter.display_name
    print(f"  -> Resource Details: {footprint}")
    return footprint
