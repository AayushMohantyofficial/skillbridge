"""Loopback-only HTTP adapter for the desktop app and API."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .documents import LIMIT, extract
from .engine import compare

WEB = Path(__file__).with_name("web")
ASSETS = {"index.html": "text/html", "style.css": "text/css",
          "app.js": "text/javascript", "bridge.svg": "image/svg+xml",
          "logo.svg": "image/svg+xml", "example.json": "application/json"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # No request paths or document details in the local console.

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def allowed(self):
        port = self.server.server_port
        host = self.headers.get("Host", "")
        return (host in {f"127.0.0.1:{port}", f"localhost:{port}"}
                and self.headers.get("Origin", "http://" + host) == "http://" + host)

    def send(self, body, status=200, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.send({"error": "Local access only."}, 403)
        name = urlsplit(self.path).path[1:] or "index.html"
        if name == "api/health":
            return self.send({"status": "ok"})
        if name not in ASSETS:
            return self.send({"error": "Not found."}, 404)
        self.send((WEB / name).read_bytes(), kind=ASSETS[name])

    def do_POST(self):
        if not self.allowed():
            return self.send({"error": "Local access only."}, 403)
        if self.path not in {"/api/analyze", "/api/extract"}:
            return self.send({"error": "Not found."}, 404)
        analysis = self.path == "/api/analyze"
        expected = "application/json" if analysis else "application/octet-stream"
        if self.headers.get_content_type() != expected:
            return self.send({"error": "Unsupported content type."}, 415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= (1_200_000 if analysis else LIMIT):
                return self.send({"error": "Empty request or size limit exceeded."}, 413)
            body = self.rfile.read(size)
            if analysis:
                data = compare(json.loads(body.decode("utf-8")))
            else:
                data = {"text": extract(self.headers.get("X-File-Type", ""), body)}
        except (UnicodeError, json.JSONDecodeError, RecursionError):
            return self.send({"error": "Invalid request encoding."}, 400)
        except ValueError as exc:
            return self.send({"error": str(exc)}, 422)
        self.send(data)


def make_server(port=8765):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
