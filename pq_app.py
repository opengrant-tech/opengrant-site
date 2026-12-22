"""pq_app — four post-quantum pages.

  /1.4m         the SBF ML-DSA-44 compute-unit challenge + leaderboard
  /pqyet        live tracker of the Solana PQ migration (GitHub PRs)
  /feeshock     SIMD-0781 byte-weighted fee calculator (client-side)
  /fire-drill   Q-Day fire drill: what happens to a wallet if ed25519 breaks
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")

PAGES = {
    "/1.4m": ("one4m.html", 300),
    "/pqyet": ("pqyet.html", 60),
    "/feeshock": ("feeshock.html", 300),
    "/fire-drill": ("firedrill.html", 300),
}

# ---- AreWePQYet: tracked PRs -------------------------------------------------
TRACK = [
    ("solana-foundation/solana-improvement-documents", 781, "SIMD-0781 · witness separation + byte-weighted fees"),
    ("solana-foundation/solana-improvement-documents", 782, "SIMD-0782 · Q-day cutover + two-stage recovery"),
    ("apfitzge/agave", 22, "agave #22 · witness-byte cost accounting (0751 impl)"),
    ("apfitzge/agave", 23, "agave #23 · two-stage recovery prototype"),
    ("solana-program/pq-key-registry", 71, "pq-key-registry #71 · v2 timelocks + wire tiers"),
    ("solana-program/pq-key-registry", 79, "pq-key-registry #79 · compact Merkle proofs"),
]

_CACHE = {"ts": 0.0, "data": None}
_TTL = 900


def _gh(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"User-Agent": "opengrant-tech", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def _status():
    now = time.time()
    if _CACHE["data"] is not None and now - _CACHE["ts"] < _TTL:
        return _CACHE["data"]
    items = []
    for repo, num, label in TRACK:
        try:
            d = _gh(f"/repos/{repo}/pulls/{num}")
            items.append({
                "label": label, "repo": repo, "num": num,
                "title": d.get("title") or "",
                "state": d.get("state") or "?",
                "merged": bool(d.get("merged")),
                "updated": d.get("updated_at"),
                "url": d.get("html_url") or f"https://github.com/{repo}/pull/{num}",
            })
        except Exception as e:  # keep the page up even if GitHub is rate-limiting
            items.append({"label": label, "repo": repo, "num": num, "error": str(e)[:120],
                          "url": f"https://github.com/{repo}/pull/{num}"})
    target = datetime(2027, 2, 1, tzinfo=timezone.utc)
    left = int((target - datetime.now(timezone.utc)).total_seconds() // 86400)
    data = {"generated": int(now), "target": "2027-02-01", "days_left": left, "prs": items}
    # only cache when every PR resolved (so a failed call retries next time)
    if all("error" not in x for x in items):
        _CACHE["ts"], _CACHE["data"] = now, data
    return data


def pq_route(h, p, qs):
    if p in PAGES:
        fp = os.path.join(WEB, PAGES[p][0])
        b = open(fp, "rb").read() if os.path.exists(fp) else b"missing"
        h.send_response(200)
        h.send_header("content-type", "text/html; charset=utf-8")
        h.send_header("content-length", str(len(b)))
        h.send_header("cache-control", "public, max-age=0, s-maxage=%d" % PAGES[p][1])
        h.end_headers()
        h.wfile.write(b)
        return True

    if p == "/1.4m/leaderboard.json":
        fp = os.path.join(WEB, "one4m-leaderboard.json")
        try:
            data = json.load(open(fp))
        except Exception:
            data = []
        h._send(200, data)
        return True

    if p == "/pqyet/api/status":
        h._send(200, _status())
        return True

    return False
