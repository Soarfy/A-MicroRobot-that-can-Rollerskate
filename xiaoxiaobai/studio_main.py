# SPDX-License-Identifier: GPL-3.0-or-later
"""Run: .venv/Scripts/python.exe studio_main.py --open"""
import argparse
import ast
import json
import os
from pathlib import Path
import sys
import socket
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
# Tiny per-tick matrices are faster on one BLAS thread; keep CPU use predictable
# while an independent training queue is using the GPU.
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"
os.environ.setdefault("XIAOXIAOBAI_RECORD", "0")
sys.path.insert(0, str(ROOT / "src"))
from studio.engine import ProgramRunner, validate


def api_inventory():
    """Read public route metadata without initializing hardware or secrets."""
    tree = ast.parse((ROOT / "src/api/server.py").read_text(encoding="utf-8"))
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "R" and len(node.args) >= 6:
            try:
                method, path, name, group, summary = [ast.literal_eval(node.args[i]) for i in (0, 1, 3, 4, 5)]
                rows.append(dict(method=method, path=path, name=name, group=group, summary=summary))
            except (ValueError, TypeError):
                pass
    return rows


def make_handler(bridge, runner, port):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            if args and str(args[0]).startswith("POST"):
                super().log_message(format, *args)

        def json_response(self, payload, status=200):
            data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def translate_path(self, path):
            path = unquote(urlsplit(path).path)
            base = ROOT / "webui" if path.startswith("/assets/") else ROOT / "studio"
            relative = path[len("/assets/"):] if path.startswith("/assets/") else path.lstrip("/")
            target = (base / (relative or "index.html")).resolve()
            if not target.is_relative_to(base.resolve()):
                return str(base / "__missing__")
            return str(target)

        def list_directory(self, path):
            self.send_error(404)

        def do_GET(self):
            host = self.headers.get("Host", "")
            if host not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                return self.json_response({"error": "Invalid host"}, 403)
            if self.path == "/api/catalog":
                return self.json_response({"actions": bridge.catalog, "api": api_inventory(), "backend": "MuJoCo + BAM + ONNX"})
            if self.path == "/api/state":
                return self.json_response({"sim": bridge.snapshot(), "program": runner.snapshot(), "ready": bridge.ready()})
            if self.path.startswith("/api/"):
                return self.json_response({"error": "Unknown endpoint"}, 404)
            super().do_GET()

        def do_POST(self):
            try:
                host = self.headers.get("Host", "")
                if host not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                    return self.json_response({"error": "Invalid host"}, 403)
                origin = self.headers.get("Origin")
                if origin and origin != f"http://{host}":
                    return self.json_response({"error": "Invalid origin"}, 403)
                if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                    return self.json_response({"error": "JSON required"}, 415)
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 200000:
                    raise ValueError("程序大小超出限制")
                payload = json.loads(self.rfile.read(length))
                if self.path == "/api/run":
                    return self.json_response({"ok": True, "estimate": runner.start(payload)})
                if self.path == "/api/validate":
                    return self.json_response({"ok": True, "estimate": validate(payload, bridge.catalog)})
                if self.path == "/api/stop":
                    runner.stop()
                    return self.json_response({"ok": True})
                self.json_response({"error": "Unknown endpoint"}, 404)
            except (ValueError, TypeError, KeyError, RecursionError) as exc:
                self.json_response({"error": str(exc)}, 400)
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    logs = ROOT / "logs/studio"
    logs.mkdir(parents=True, exist_ok=True)
    import scheduler
    scheduler.STATUS_PATH = logs / "status.json"
    from studio.bridge import StudioBridge
    bridge = StudioBridge(logs)
    runner = ProgramRunner(bridge)
    class StudioServer(ThreadingHTTPServer):
        allow_reuse_address = False
        def server_bind(self):
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            super().server_bind()
    server = StudioServer(("127.0.0.1", args.port), make_handler(bridge, runner, args.port))
    (logs / "service.json").write_text(json.dumps({"pid": os.getpid(), "port": args.port}), encoding="utf-8")
    bridge.launch()
    url = f"http://127.0.0.1:{args.port}"
    print(f"Xiaoxiaobai Studio: {url}", flush=True)
    if args.open:
        threading.Timer(1, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        runner.stop()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
