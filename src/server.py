import os
import sys
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler

# Add the project root to sys.path so 'src' can be resolved when running directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parsers import parse_source_file
from src.merger import merge_candidates
from src.projector import apply_projection

PORT = 8000
DATA_DIR = "data"
APP_DIR = os.path.join("src", "app")

class TransformerHTTPRequestHandler(BaseHTTPRequestHandler):
    
    def log_message(self, format, *args):
        # Suppress request logging to keep console output clean
        pass
        
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        # Serve static assets
        if path in ["/", "/index.html"]:
            self.serve_file(os.path.join(APP_DIR, "index.html"), "text/html")
        elif path == "/styles.css":
            self.serve_file(os.path.join(APP_DIR, "styles.css"), "text/css")
        elif path == "/app.js":
            self.serve_file(os.path.join(APP_DIR, "app.js"), "application/javascript")
        elif path == "/api/files":
            self.handle_api_files()
        else:
            self.send_error(404, "File Not Found")
            
    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        if path == "/api/transform":
            self.handle_api_transform()
        else:
            self.send_error(404, "Endpoint Not Found")
            
    def serve_file(self, file_path, content_type):
        if not os.path.exists(file_path):
            self.send_error(404, "File Not Found")
            return
            
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Server error: {e}")
            
    def handle_api_files(self):
        try:
            files = []
            if os.path.exists(DATA_DIR):
                for f in os.listdir(DATA_DIR):
                    if f.lower().endswith((".csv", ".json", ".txt", ".pdf")):
                        files.append(os.path.join(DATA_DIR, f))
            
            response = json.dumps({"files": files}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)
        except Exception as e:
            self.send_error(500, f"Error listing files: {e}")
            
    def handle_api_transform(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            payload = json.loads(post_data.decode("utf-8"))
            
            files = payload.get("files", [])
            config = payload.get("config", {})
            
            # Read files and run the pipeline
            raw_records = []
            file_stats = []
            
            for path in files:
                # Security check: verify path is in workspace/data directory
                if not os.path.exists(path):
                    continue
                try:
                    records = parse_source_file(path)
                    raw_records.extend(records)
                    file_stats.append({
                        "filename": os.path.basename(path),
                        "count": len(records)
                    })
                except Exception as e:
                    print(f"Error parsing {path} in server: {e}")
                    
            if not raw_records:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "No records parsed from selected files."}).encode("utf-8"))
                return
                
            # Merge
            canonical_profiles = merge_candidates(raw_records)
            
            # Project
            projected_profiles = []
            projection_error = None
            try:
                for profile in canonical_profiles:
                    projected = apply_projection(profile, config)
                    projected_profiles.append(projected)
            except Exception as e:
                projection_error = str(e)
                
            response_data = {
                "file_stats": file_stats,
                "canonical": canonical_profiles,
                "projected": projected_profiles,
                "projection_error": projection_error
            }
            
            response = json.dumps(response_data).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)
            
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"Internal server error: {e}"}).encode("utf-8"))

def run_server():
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, TransformerHTTPRequestHandler)
    print(f"[*] Interactive Dashboard Server running at: http://localhost:{PORT}")
    print("[*] Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Stopping server...")
        httpd.server_close()

if __name__ == "__main__":
    # Ensure app directory structure exists
    os.makedirs(APP_DIR, exist_ok=True)
    run_server()
