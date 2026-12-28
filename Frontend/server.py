"""Stub backend (Python standard library only). Run: python server.py
It returns 'unverified' for everything. Put your real checks in check()."""
import json, time, uuid
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

JOBS = {}
ORIGIN = "*"  # local testing only; set your site's address in production
MAX_BYTES = 26 * 1024 * 1024

def check(job):
    # TODO: cache lookup, ASR/OCR, provenance, evidence search
    return {"id": job["id"], "demo": False, "verdict": "unverified", "confidence": None,
            "claim": job["claim"], "explanation": "Stub server: no checks are connected yet.",
            "sources": [], "audioUrl": None}

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", ORIGIN)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/v1/verifications":
            return self.reply(404, {"error": "not found"})
        size = int(self.headers.get("Content-Length", 0))
        if not 0 < size <= MAX_BYTES:
            return self.reply(413, {"error": "bad size"})
        head = f"Content-Type: {self.headers.get('Content-Type')}\r\n\r\n".encode()
        msg = BytesParser(policy=policy.default).parsebytes(head + self.rfile.read(size))
        if not msg.is_multipart():
            return self.reply(400, {"error": "expected multipart/form-data"})
        parts = {p.get_param("name", header="content-disposition"): p for p in msg.iter_parts()}
        part = parts.get("content") or parts.get("file")
        if part is None:
            return self.reply(400, {"error": "content or file required"})
        claim = part.get_filename() or part.get_payload(decode=True).decode("utf-8", "replace")
        job_id = uuid.uuid4().hex
        JOBS[job_id] = {"id": job_id, "claim": claim[:5000], "start": time.time()}
        self.reply(202, {"id": job_id})

    def do_GET(self):
        job = JOBS.get(urlparse(self.path).path.removeprefix("/api/v1/verifications/"))
        if not job:
            return self.reply(404, {"error": "not found"})
        stage = int(time.time() - job["start"])
        if stage < 3:
            return self.reply(200, {"status": "processing", "stage": stage})
        self.reply(200, {"status": "done", "stage": 3, "result": check(job)})

if __name__ == "__main__":
    print("API on http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
