"""pqphone — static page for the Phone PQ Bench (ML-DSA-44 on a Moto G40)."""
import os

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


def pqphone_route(h, p, qs):
    if p in ("/pqphone", "/pqphone/"):
        fp = os.path.join(WEB, "pqphone.html")
        b = open(fp, "rb").read() if os.path.exists(fp) else b"missing"
        h.send_response(200)
        h.send_header("content-type", "text/html; charset=utf-8")
        h.send_header("content-length", str(len(b)))
        h.send_header("cache-control", "public, max-age=0, s-maxage=300")
        h.end_headers()
        h.wfile.write(b)
        return True
    return False
