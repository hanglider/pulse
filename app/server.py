import json
import math
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path("index.html").read_bytes()


def visits():
    host = os.getenv("REDIS_HOST")
    if not host:
        return None
    with socket.create_connection((host, 6379), timeout=2) as conn:
        conn.sendall(b"INCR visits\r\n")
        with conn.makefile("rb") as stream:
            return int(stream.readline(64)[1:])


def sample(t):
    return [round(50 + 27 * math.sin(t / 7 + i * 2)
                  + 9 * math.sin(t / (1.7 + i * .4) + i)
                  + 4 * math.cos(t * 1.3 + i)) for i in range(3)]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            body, mime = PAGE, "text/html"
        elif path == "/api":
            try:
                count = visits()
            except (OSError, ValueError):
                return self.send_error(503)
            t = int(time.time()) // 2
            history = [sample(step) for step in range(t - 30, t + 1)]
            body = json.dumps(dict(node=socket.gethostname(), visits=count,
                                   cpu=history[-1], history=history, timestamp=t * 2)).encode()
            mime = "application/json"
        elif path == "/health":
            body, mime = b"ok", "text/plain"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
