import http.client
import json
import os
import socket
import unittest
from unittest.mock import patch

from server import Handler


class EndpointTest(unittest.TestCase):
    def get(self, path, version="v1"):
        # A local socket pair exercises HTTP parsing without binding a TCP port.
        client, server = socket.socketpair()
        with client, server, patch.dict(os.environ, PROJECT_VERSION=version):
            client.sendall(f"GET {path} HTTP/1.0\r\n\r\n".encode())
            Handler(server, ("local", 0), None)
            response = http.client.HTTPResponse(client)
            response.begin()
            self.assertEqual(response.getheader("Content-Type"), "application/json")
            return response.status, json.loads(response.read())

    def test_revision(self):
        for version in ("v1", "v2"):
            self.assertEqual(self.get("/", version), (200, {"service": "infra-demo", "version": version}))

    def test_health(self):
        self.assertEqual(self.get("/health"), (200, {"status": "ok"}))

    def test_unknown_route(self):
        self.assertEqual(self.get("/missing"), (404, {"error": "not found"}))
