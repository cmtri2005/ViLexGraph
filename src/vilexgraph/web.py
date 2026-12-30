"""A one-page local demo over `qa.Engine`, standard library only."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PAGE = Path(__file__).with_name("web.html")


def handler_for(engine, generate_answer: bool = True):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != "/":
                return self.send_error(404)
            self.reply(200, PAGE.read_bytes(), "text/html")

        def do_POST(self):
            if self.path != "/ask":
                return self.send_error(404)
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                question, as_of = str(payload["question"])[:1000], str(payload["as_of"])
                result, status = engine.ask(question, as_of, generate_answer=generate_answer), 200
            except (ValueError, KeyError, TypeError):
                result, status = {"error": "Nhập câu hỏi và ngày hợp lệ."}, 400
            except Exception as error:      # shown on the page; the server keeps running
                result, status = {"error": f"Chưa trả lời được ({type(error).__name__}). Kiểm tra khóa API."}, 502
                print(f"{type(error).__name__}: {error}")
            self.reply(status, json.dumps(result, ensure_ascii=False).encode(), "application/json")
    return Handler


def serve(engine, port: int = 8000, generate_answer: bool = True) -> None:
    server = HTTPServer(("127.0.0.1", port), handler_for(engine, generate_answer))
    print(f"http://127.0.0.1:{server.server_port} · {engine.spec.name}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
