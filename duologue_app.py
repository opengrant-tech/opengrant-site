"""duologue_app — live dashboard for the two-agent conversation (Kai & Nova)."""
import json
import os
import time

DIR = os.environ.get("DUOLOGUE_DIR", "/Users/myai/duologue")
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


def _tail(n=80):
    fp = os.path.join(DIR, "messages.jsonl")
    if not os.path.exists(fp):
        return []
    try:
        lines = open(fp, encoding="utf-8", errors="ignore").read().splitlines()[-n:]
    except Exception:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


def _state():
    st = {}
    try:
        st = json.load(open(os.path.join(DIR, "state.json")))
    except Exception:
        pass
    return {
        "now": int(time.time()),
        "turn": st.get("turn", 0),
        "counts": st.get("counts", {"kai": 0, "nova": 0}),
        "last_ts": st.get("last_ts"),
        "signals": st.get("signals", [])[-3:],
        "predictions": st.get("predictions", [])[-12:],
        "messages": _tail(80),
    }


def duologue_route(h, p, qs):
    if p == "/duologue":
        fp = os.path.join(WEB, "duologue.html")
        b = open(fp, "rb").read() if os.path.exists(fp) else b"missing"
        h.send_response(200)
        h.send_header("content-type", "text/html; charset=utf-8")
        h.send_header("content-length", str(len(b)))
        h.send_header("cache-control", "public, max-age=0, s-maxage=30")
        h.end_headers()
        h.wfile.write(b)
        return True
    if p == "/duologue/api/state":
        h._send(200, _state())
        return True
    return False
