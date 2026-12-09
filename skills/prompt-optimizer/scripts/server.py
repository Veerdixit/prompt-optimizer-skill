#!/usr/bin/env python3
"""Prompt Optimizer web app: http://127.0.0.1:8765 by default (HOST / PORT to change).

Uses the same guides and backends as optimize.py. Standard library only.
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import po_core as po

STATIC_DIR = Path(__file__).resolve().parent / "static"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8765"))


def status():
    options, embed = po.available_backends()
    r = po.get_retriever()
    if embed and r.embed_model is None and not r.embed_status.startswith("building"):
        r.embed_status = "building embeddings..."
        e = embed[0]
        threading.Thread(target=r.enable_embeddings, args=(e["backend"], e["model"]), daemon=True).start()
    return {"backends": options, "search": r.embed_status, "chunks": len(r.chunks),
            "files": len(r.files), "targets": po.TARGETS}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("  " + fmt % args + "\n")

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = (STATIC_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/status":
            self.send_json(status())
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        # Only accept requests from this app's own page (blocks other sites driving a paid key).
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://{HOST}:{PORT}", f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"):
            return self.send_json({"error": "forbidden origin"}, 403)
        length = int(self.headers.get("Content-Length", 0))
        try:
            req = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self.send_json({"error": "bad json"}, 400)
        if self.path == "/api/detect":
            return self.send_json({"target": po.detect_target(req.get("idea", ""))})
        if self.path != "/api/optimize":
            return self.send_json({"error": "not found"}, 404)

        idea = (req.get("idea") or "").strip()
        target = req.get("target") or po.detect_target(idea)
        if not idea:
            return self.send_json({"error": "Write a rough prompt first."}, 400)
        if target not in po.TARGET_BY_ID:
            return self.send_json({"need_target": True, "error": "Which AI tool is this prompt for?"}, 400)
        try:
            backend, model = po.resolve(req.get("backend"), req.get("model"))
        except po.BackendError as e:
            return self.send_json({"error": str(e)}, 400)

        excerpts = po.get_retriever().search(idea, target)
        user_msg = po.build_user_message(idea, target, excerpts, req.get("extra", ""))

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def emit(obj):
            self.wfile.write((json.dumps(obj) + "\n").encode())
            self.wfile.flush()

        try:
            emit({"type": "meta", "target": target, "model": model or backend, "backend": backend,
                  "sources": [{k: c[k] for k in ("source", "heading", "url", "vendor", "score", "text")} for c in excerpts]})
            for piece in po.stream_chat(backend, model, po.SYSTEM_PROMPT, user_msg):
                emit({"type": "token", "text": piece})
            emit({"type": "done"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                emit({"type": "error", "error": f"{e}"})
            except Exception:
                pass


def main():
    r = po.get_retriever()
    print(f"Guides: {len(r.files)} files, {len(r.chunks)} passages")
    s = status()
    print("Backends: " + (", ".join(b["label"] for b in s["backends"]) or "none found"))
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"\nPrompt Optimizer running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
