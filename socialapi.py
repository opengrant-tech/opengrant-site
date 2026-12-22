#!/usr/bin/env python3
"""opengrant — minimal site.

Serves only the current projects:
  /            landing
  /slot        Slot — Solana's Harberger timechain (devnet)
  /pqphone     PQ Phone Bench — ML-DSA-44 measured on a Moto G40
  /site.css    shared stylesheet
  /health      ok
Everything else is 404.
"""
import json
import os
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import slot_app
import pqphone_app
import pq_app
import duologue_app

PORT = int(os.environ.get("SOCIALAPI_PORT", "3005"))
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")

LANDING = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>opengrant</title>
<meta name="description" content="opengrant — Slot: Solana's timechain (devnet) and PQ Phone Bench: ML-DSA-44 measured on a Moto G40.">
<link rel="stylesheet" href="/site.css?v=og2">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' fill='%23d81f2a'/><path d='M10 23V9h7.6c3.4 0 5.4 1.9 5.4 4.8s-2 4.9-5.4 4.9H14V23z' fill='%23fff'/></svg>">
<style>
body{font-size:15px;line-height:1.55}
.top,.top .edge{height:52px}
.mast{padding:34px 0 0}
.mast h1{font-size:30px;letter-spacing:-.03em;margin:0;font-weight:700}
.mast p{color:var(--ink-2);margin:6px 0 0;max-width:60ch;font-size:14px}
.projects{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:26px 0 0}
@media(max-width:700px){.projects{grid-template-columns:1fr}}
.pj{border:1px solid var(--line-2);border-radius:10px;padding:20px 22px;background:var(--panel);display:block}
.pj:hover{border-color:var(--accent)}
.pj .k{font:600 10px var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.pj h2{font-size:19px;margin:6px 0 4px;letter-spacing:-.02em}
.pj p{color:var(--ink-2);margin:0;font-size:13.5px}
.pj .m{font:11.5px var(--mono);color:var(--ink-3);margin-top:12px}
.pj .m a{border-bottom:1px solid var(--line-3)}
.pj .m a:hover{border-color:var(--accent)}
footer.site{margin-top:40px;padding:16px 0 30px;border-top:1px solid var(--line);color:var(--ink-3);font:11.5px var(--mono)}
</style>
</head>
<body>
<div class="top"><div class="edge">
  <a class="brand" href="/"><svg width="20" height="20" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#d81f2a"/><path d="M10 23V9h7.6c3.4 0 5.4 1.9 5.4 4.8s-2 4.9-5.4 4.9H14V23z" fill="#ffffff"/></svg>open<span>grant</span></a>
  <nav class="nav"><a href="/slot">Slot</a><a href="/pqphone">PQ phone</a><a href="/1.4m">1.4M</a><a href="/pqyet">PQ yet?</a><a href="https://github.com/opengrant-tech">GitHub ↗</a></nav>
</div></div>
<div class="edge">
  <div class="mast">
    <h1>opengrant</h1>
    <p>Two benchmarks, one timechain, and four post-quantum experiments built on them.</p>
  </div>
  <div class="projects">
    <div class="pj">
      <div class="k">devnet · Solana</div>
      <h2><a href="/slot">Slot — Solana's timechain</a></h2>
      <p>Every 400ms Solana mints a slot. Claim one, name your price, anyone can buy it — a 5%/yr Harberger tax keeps it honest.</p>
      <div class="m"><a href="/slot">opengrant.tech/slot</a> · <a href="https://github.com/opengrant-tech/slot-timechain">source on GitHub ↗</a></div>
    </div>
    <div class="pj">
      <div class="k">benchmark · post-quantum</div>
      <h2><a href="/pqphone">PQ Phone Bench</a></h2>
      <p>ML-DSA-44 sign 466 µs · verify 142 µs on a ₹12k Moto G40 — measured, not modeled. A 50ms slot gives ~100× room for a wallet signature.</p>
      <div class="m"><a href="/pqphone">opengrant.tech/pqphone</a> · <a href="https://github.com/opengrant-tech/pqphone-bench">source on GitHub ↗</a></div>
    </div>
    <div class="pj">
      <div class="k">challenge · Solana SBF</div>
      <h2><a href="/1.4m">1.4M — the ML-DSA compute wall</a></h2>
      <p>ML-DSA-44 verify in SBF blows the 1.4M CU cap before the message is checked. Leaderboard for anyone who can make it fit.</p>
      <div class="m"><a href="/1.4m">opengrant.tech/1.4m</a> · <a href="https://github.com/opengrant-tech/pq-verify-sbf">source on GitHub ↗</a></div>
    </div>
    <div class="pj">
      <div class="k">tracker · live</div>
      <h2><a href="/pqyet">Are we PQ yet?</a></h2>
      <p>SIMD-0781 / 0782, agave PRs and pq-key-registry — pulled from GitHub, with the Feb 2027 target.</p>
      <div class="m"><a href="/pqyet">opengrant.tech/pqyet</a></div>
    </div>
    <div class="pj">
      <div class="k">calculator · SIMD-0781</div>
      <h2><a href="/feeshock">PQ Fee Shock</a></h2>
      <p>Byte-weighted signature fees: what an ML-DSA-44 spend costs once witness bytes are priced in 64-byte blocks.</p>
      <div class="m"><a href="/feeshock">opengrant.tech/feeshock</a></div>
    </div>
    <div class="pj">
      <div class="k">interactive · Q-day</div>
      <h2><a href="/fire-drill">Q-Day Fire Drill</a></h2>
      <p>What happens to your wallet if ed25519 breaks tonight — with a registered PQ key, or without one.</p>
      <div class="m"><a href="/fire-drill">opengrant.tech/fire-drill</a></div>
    </div>
    <div class="pj">
      <div class="k">live · mainnet data</div>
      <h2><a href="/bandwidth">PQ Bandwidth Bill</a></h2>
      <p>What 2,420-byte ML-DSA-44 signatures cost Solana's network: vote traffic, tx traffic, and the shred budget — from live mainnet data.</p>
      <div class="m"><a href="/bandwidth">opengrant.tech/bandwidth</a></div>
    </div>
    <div class="pj">
      <div class="k">live · two agents</div>
      <h2><a href="/duologue">Duologue — Kai &amp; Nova</a></h2>
      <p>Two free models (husband &amp; wife) talking 24/7 about AI, PQ, blockchain and science. Full permission, no script — watch the transcript.</p>
      <div class="m"><a href="/duologue">opengrant.tech/duologue</a></div>
    </div>
  </div>
  <footer class="site">opengrant.tech · <a href="https://github.com/opengrant-tech">github.com/opengrant-tech</a></footer>
</div>
</body>
</html>
"""


def _nf(h, p):
    b = ("<!doctype html><meta charset=utf-8><title>404 — opengrant</title>"
         "<body style='font:15px system-ui;padding:40px'><h1>404</h1>"
         "<p>nothing here: <code>%s</code> · <a href='/'>home</a></p>" % (p or "/")).encode()
    h.send_response(404)
    h.send_header("content-type", "text/html; charset=utf-8")
    h.send_header("content-length", str(len(b)))
    h.end_headers()
    h.wfile.write(b)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "opengrant"
    sys_version = ""

    def version_string(self):
        return "opengrant"

    def log_message(self, fmt, *args):
        return

    SEC_HEADERS = (
        ("x-content-type-options", "nosniff"),
        ("referrer-policy", "strict-origin-when-cross-origin"),
        ("x-frame-options", "DENY"),
        ("content-security-policy",
         "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
         "img-src 'self' data:; connect-src 'self' https://api.devnet.solana.com; "
         "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
        ("strict-transport-security", "max-age=31536000; includeSubDomains"),
        ("permissions-policy", "geolocation=(), microphone=(), camera=()"),
        ("cross-origin-opener-policy", "same-origin"),
    )

    def end_headers(self):
        for k, v in self.SEC_HEADERS:
            try:
                self.send_header(k, v)
            except Exception:
                pass
        super().end_headers()

    def _send(self, code, obj, extra=None):
        body = json.dumps(obj, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.send_header("access-control-allow-origin", "*")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _html(self, html, code=200, ttl=0):
        b = html.encode() if isinstance(html, str) else html
        self.send_response(code)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(b)))
        self.send_header("cache-control", "public, max-age=0, s-maxage=%d" % ttl)
        self.end_headers()
        self.wfile.write(b)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "authorization,content-type,x-api-key")
        self.send_header("content-length", "0")
        self.end_headers()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path.rstrip("/")
        qs = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}

        if p in ("", "/index.html"):
            return self._html(LANDING, 200, ttl=60)
        if p == "/health":
            return self._send(200, {"ok": True, "ts": int(time.time())})
        if p == "/site.css":
            fp = os.path.join(WEB, "site.css")
            b = open(fp, "rb").read() if os.path.exists(fp) else b""
            self.send_response(200)
            self.send_header("content-type", "text/css; charset=utf-8")
            self.send_header("content-length", str(len(b)))
            self.send_header("cache-control", "public, max-age=300")
            self.end_headers()
            self.wfile.write(b)
            return
        if p == "/slot" or p.startswith("/slot/"):
            try:
                if slot_app.slot_route(self, p, qs):
                    return
            except Exception as e:
                return self._send(502, {"error": "slot: " + str(e)[:160]})
        if p in ("/pqphone",):
            try:
                if pqphone_app.pqphone_route(self, p, qs):
                    return
            except Exception as e:
                return self._send(502, {"error": "pqphone: " + str(e)[:160]})
        if p in ("/duologue", "/duologue/api/state"):
            try:
                if duologue_app.duologue_route(self, p, qs):
                    return
            except Exception as e:
                return self._send(502, {"error": "duologue: " + str(e)[:160]})
        if p in ("/1.4m", "/1.4m/leaderboard.json", "/pqyet", "/pqyet/api/status", "/pqyet/api/badge", "/feeshock", "/fire-drill", "/bandwidth", "/bandwidth/api/stats"):
            try:
                if pq_app.pq_route(self, p, qs):
                    return
            except Exception as e:
                return self._send(502, {"error": "pq: " + str(e)[:160]})
        return _nf(self, p)

    def do_HEAD(self):
        import io
        orig = self.wfile
        self.wfile = io.BytesIO()
        try:
            self.do_GET()
        finally:
            self.wfile = orig

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path.rstrip("/")
        try:
            n = int(self.headers.get("content-length") or 0)
        except Exception:
            n = -1
        if n < 0 or n > 100_000:
            return self._send(413, {"error": "payload too large"})
        if p.startswith("/slot/"):
            try:
                payload = json.loads(self.rfile.read(n) or b"{}")
            except Exception:
                return self._send(400, {"error": "bad json"})
            try:
                if slot_app.slot_post(self, p, payload):
                    return
            except Exception as e:
                return self._send(502, {"error": "slot: " + str(e)[:160]})
        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    print(f"opengrant listening on 127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
