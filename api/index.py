import json
import os
import mimetypes
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)
        raw_path = parsed_url.path.strip('/')

        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(current_dir, '..'))

        # Check for API routes
        if raw_path == 'api' or raw_path.startswith('api/'):
            self.handle_api(raw_path, current_dir, project_root)
            return

        # Serve index.html for root path
        if not raw_path or raw_path == 'index.html':
            index_paths = [
                os.path.join(project_root, 'index.html'),
                os.path.join(project_root, 'public', 'index.html'),
                os.path.join(current_dir, 'index.html')
            ]
            for p in index_paths:
                if os.path.isfile(p):
                    self.serve_file(p, 'text/html; charset=utf-8')
                    return

        # Check for static file requests (e.g. style.css, app.js, results/charts/...)
        candidate_paths = [
            os.path.join(project_root, raw_path),
            os.path.join(project_root, 'public', raw_path),
            os.path.join(current_dir, raw_path),
        ]

        for p in candidate_paths:
            if os.path.isfile(p):
                mime, _ = mimetypes.guess_type(p)
                if not mime:
                    if p.endswith('.css'):
                        mime = 'text/css'
                    elif p.endswith('.js'):
                        mime = 'application/javascript'
                    elif p.endswith('.json'):
                        mime = 'application/json'
                    elif p.endswith('.png'):
                        mime = 'image/png'
                    else:
                        mime = 'application/octet-stream'
                self.serve_file(p, mime)
                return

        # If not found, fallback to index.html or 404
        index_file = os.path.join(project_root, 'index.html')
        if os.path.isfile(index_file):
            self.serve_file(index_file, 'text/html; charset=utf-8')
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b"404 Not Found")

    def serve_file(self, file_path, mime_type):
        is_binary = mime_type.startswith(('image/', 'video/', 'audio/', 'application/octet-stream'))
        self.send_response(200)
        self.send_header('Content-Type', mime_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        if is_binary:
            with open(file_path, 'rb') as f:
                self.wfile.write(f.read())
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                self.wfile.write(f.read().encode('utf-8'))

    def handle_api(self, raw_path, current_dir, project_root):
        possible_paths = [
            os.path.join(project_root, 'results', 'raw', 'benchmark_results.json'),
            os.path.join(project_root, 'public', 'results', 'raw', 'benchmark_results.json'),
            os.path.join(current_dir, '..', 'results', 'raw', 'benchmark_results.json'),
            os.path.join(current_dir, 'results', 'raw', 'benchmark_results.json'),
        ]

        benchmark_data = None
        for p in possible_paths:
            if os.path.isfile(p):
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        benchmark_data = json.load(f)
                    break
                except Exception:
                    continue

        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

        if raw_path.endswith('health'):
            response = {
                "status": "healthy",
                "service": "Graph Database Benchmark API",
                "version": "1.0.0",
                "data_available": benchmark_data is not None
            }
        elif raw_path.endswith('platforms'):
            if benchmark_data:
                platforms = [
                    {
                        "id": k,
                        "display_name": v.get("display_name", k),
                        "tier": v.get("footprint", {}).get("tier", "Standard"),
                        "specs": v.get("footprint", {}).get("advertised_specs", "N/A")
                    }
                    for k, v in benchmark_data.items()
                ]
                response = {"platforms": platforms}
            else:
                response = {"error": "Benchmark data not loaded"}
        else:
            if benchmark_data:
                response = benchmark_data
            else:
                response = {
                    "error": "benchmark_results.json not found",
                    "message": "Please ensure results/raw/benchmark_results.json exists."
                }

        self.wfile.write(json.dumps(response, indent=2).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
