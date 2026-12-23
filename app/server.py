"""HTTP endpoint for identifying the infrastructure revision behind a Service."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def response(path, version):
    path = urlsplit(path).path
    if path == "/health":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {"service": "infra-demo", "version": version}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, payload = response(self.path, os.getenv("PROJECT_VERSION", "local"))
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
