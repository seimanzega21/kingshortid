import http.server
import json
from pathlib import Path

SAVE_DIR = Path("D:/temp_scraper/batch_50_dumps")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

class BatchDumpHandler(http.server.BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_POST(self):
        content_len = int(self.headers.get('Content-Length', 0))
        post_body = self.rfile.read(content_len)
        data = json.loads(post_body.decode('utf-8'))
        slug = data.get('slug')
        episodes = data.get('episodes', [])

        file_path = SAVE_DIR / f"{slug}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(episodes, f, indent=2)

        print(f"[SAVED] {slug}: {len(episodes)} episodes -> {file_path}", flush=True)

        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    server = http.server.HTTPServer(('127.0.0.1', 28888), BatchDumpHandler)
    print("Receiver running on http://127.0.0.1:28888/save", flush=True)
    server.serve_forever()
