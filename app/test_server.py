from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
import socket
import unittest
from unittest.mock import patch

from server import Handler


class EndpointTest(unittest.TestCase):
    def get(self, path, version="v1", accept="*/*", html=False):
        # A local socket pair exercises HTTP parsing without binding a TCP port.
        client, server = socket.socketpair()
        with client, server, patch.dict(os.environ, PROJECT_VERSION=version), ThreadPoolExecutor(1) as pool:
            client.settimeout(4)
            server.settimeout(4)
            client.sendall(f"GET {path} HTTP/1.0\r\nAccept: {accept}\r\n\r\n".encode())
            handler = pool.submit(Handler, server, ("local", 0), None)
            response = http.client.HTTPResponse(client)
            response.begin()
            body = response.read()
            handler.result()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            if html:
                self.assertEqual(response.getheader("Content-Type"), "text/html; charset=utf-8")
                return response.status, body.decode()
            self.assertEqual(response.getheader("Content-Type"), "application/json")
            return response.status, json.loads(body)

    def test_revision(self):
        for version in ("v1", "v2"):
            self.assertEqual(self.get("/", version), (200, {"service": "infra-demo", "version": version}))

    def test_dashboard(self):
        for path, accept in [("/", "text/html,application/xhtml+xml"), ("/dashboard", "*/*")]:
            status, body = self.get(path, "v2", accept, html=True)
            self.assertEqual(status, 200)
            self.assertIn("Маршрут запроса", body)
            self.assertIn("/api/info", body)
        self.assertEqual(self.get("/", "v2", "application/json")[1]["version"], "v2")

    def test_pod_info(self):
        with patch.dict(os.environ, NODE_NAME="worker1", POD_NAME="infra-demo-abc"):
            status, info = self.get("/api/info", "v2")
        self.assertEqual(status, 200)
        self.assertEqual(info["node"], "worker1")
        self.assertEqual(info["pod"], "infra-demo-abc")
        self.assertEqual(info["version"], "v2")
        self.assertGreaterEqual(info["uptime"], 0)

    def test_health(self):
        self.assertEqual(self.get("/health"), (200, {"status": "ok"}))

    def test_unknown_route(self):
        self.assertEqual(self.get("/missing"), (404, {"error": "not found"}))
