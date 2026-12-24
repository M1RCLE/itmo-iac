"""HTTP endpoint for identifying the infrastructure revision behind a Service."""
import json
import os
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


START = time.monotonic()
DASHBOARD = Path(__file__).with_name("index.html").read_bytes()


def response(path, version):
    path = urlsplit(path).path
    if path == "/api/info":
        return 200, {
            "service": "infra-demo",
            "version": version,
            "node": os.getenv("NODE_NAME", "local"),
            "pod": os.getenv("POD_NAME", "local"),
            "uptime": int(time.monotonic() - START),
        }
    if path == "/health":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {"service": "infra-demo", "version": version}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/dashboard" or (path == "/" and "text/html" in self.headers.get("Accept", "")):
            self.reply(200, DASHBOARD, "text/html; charset=utf-8")
            return
        status, payload = response(self.path, os.getenv("PROJECT_VERSION", "local"))
        self.reply(status, json.dumps(payload).encode(), "application/json")

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Vary", "Accept")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
