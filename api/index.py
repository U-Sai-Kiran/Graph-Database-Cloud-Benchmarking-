import json
import os
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path.rstrip('/')
        query_params = parse_qs(parsed_url.query)

        # Allow CORS
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

        # Locate benchmark_results.json relative to this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        possible_paths = [
            os.path.join(current_dir, '..', 'public', 'results', 'raw', 'benchmark_results.json'),
            os.path.join(current_dir, '..', 'results', 'raw', 'benchmark_results.json'),
            os.path.join(current_dir, 'results', 'raw', 'benchmark_results.json'),
            os.path.join(os.getcwd(), 'public', 'results', 'raw', 'benchmark_results.json'),
            os.path.join(os.getcwd(), 'results', 'raw', 'benchmark_results.json'),
        ]
        
        benchmark_data = None
        for p in possible_paths:
            if os.path.exists(p):
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        benchmark_data = json.load(f)
                    break
                except Exception:
                    continue

        if path.endswith('/health') or path == '/api/health':
            response = {
                "status": "healthy",
                "service": "Graph Database Benchmark API",
                "version": "1.0.0",
                "data_available": benchmark_data is not None
            }
        elif path.endswith('/platforms') or path == '/api/platforms':
            if benchmark_data:
                platforms = [
                    {
                        "id": key,
                        "display_name": val.get("display_name", key),
                        "tier": val.get("footprint", {}).get("tier", "Standard"),
                        "specs": val.get("footprint", {}).get("advertised_specs", "N/A")
                    }
                    for key, val in benchmark_data.items()
                ]
                response = {"platforms": platforms}
            else:
                response = {"error": "Benchmark data not loaded"}
        else:
            # Default /api/results or /api
            if benchmark_data:
                response = benchmark_data
            else:
                response = {
                    "error": "benchmark_results.json not found",
                    "message": "Please run the benchmark suite to generate results."
                }

        self.wfile.write(json.dumps(response, indent=2).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
