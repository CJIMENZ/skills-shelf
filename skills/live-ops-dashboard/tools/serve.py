#!/usr/bin/env python3
"""Show a dashboard folder on this computer only. Read-only: it answers GET, never writes, and cannot be
reached from the network.

  serve.py SITE [--port 8990]        prints the address to open; stops with Ctrl-C

Served: plain files directly inside SITE ending in .html .css .js .json .jsonl .svg .png .jpg. Never
subfolders, links, dot files or dashboard.json. A port in use is skipped for the next free one.
"""
import argparse, os, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
KIND = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".jsonl": "text/plain", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg"}


def make(site, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            code, kind, body = 404, "text/plain", b"Not found."
            name = self.path.split("?")[0][1:]
            own = [f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")]
            if self.headers.get("Host") not in own or self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin"):
                code, body = 403, b"This page is for this computer only."
            elif re.fullmatch(r"[A-Za-z0-9][\w.-]*", name) and name != "dashboard.json" and os.path.splitext(name)[1] in KIND:
                p = os.path.join(site, name)
                if os.path.isfile(p) and not os.path.islink(p):
                    with open(p, "rb") as f: code, kind, body = 200, KIND[os.path.splitext(name)[1]], f.read()
            self.send_response(code)
            for k, v in (("Content-Type", kind + ("" if kind.startswith("image/") else "; charset=utf-8")), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY")): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)

        def log_message(self, *a): pass
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler); s.daemon_threads = True
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site"); ap.add_argument("--port", type=int, default=8990); a = ap.parse_args()
    site = os.path.abspath(a.site)
    if not os.path.isdir(site): ap.error("no such folder: " + site)
    for port in range(a.port, a.port + 20):
        try: s = make(site, port)
        except OSError: continue
        for n in sorted(x for x in os.listdir(site) if x.endswith(".html")): print(f"Open http://127.0.0.1:{port}/{n}", flush=True)
        try: s.serve_forever()
        except KeyboardInterrupt: return 0
    sys.exit("No free port found.")


if __name__ == "__main__": sys.exit(main())
