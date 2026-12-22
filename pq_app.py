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
    "/bandwidth": ("bandwidth.html", 300),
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
    merged = sum(1 for x in items if x.get("merged"))
    opened = sum(1 for x in items if x.get("state") == "open" and not x.get("merged"))
    verdict = "YES" if (merged == len(items) and items) else "NOT YET"
    data = {"generated": int(now), "target": "2027-02-01", "days_left": left,
            "verdict": verdict, "merged": merged, "open": opened, "total": len(items),
            "prs": items}
    # only cache when every PR resolved (so a failed call retries next time)
    if all("error" not in x for x in items):
        _CACHE["ts"], _CACHE["data"] = now, data
    return data


# ---- PQ bandwidth bill: live mainnet numbers ---------------------------------
_MN = "https://api.mainnet-beta.solana.com"
_BCACHE = {"ts": 0.0, "data": None}
_BTTL = 300


def _rpc(method, params=None):
    req = urllib.request.Request(
        _MN,
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())["result"]


def _bandwidth():
    now = time.time()
    if _BCACHE["data"] is not None and now - _BCACHE["ts"] < _BTTL:
        return _BCACHE["data"]
    va = _rpc("getVoteAccounts")
    samples = _rpc("getRecentPerformanceSamples", [30])
    secs = max(1, sum(s.get("samplePeriodSecs", 60) for s in samples))
    tps = sum(s.get("numNonVoteTransactions", s.get("numTransactions", 0)) for s in samples) / secs
    sps = sum(s.get("numSlots", 0) for s in samples) / secs
    data = {
        "validators": len(va.get("current", [])),
        "delinquent": len(va.get("delinquent", [])),
        "tps": round(tps),
        "slots_per_sec": round(sps, 2),
        "ts": int(now),
    }
    _BCACHE["ts"], _BCACHE["data"] = now, data
    return data


def _badge():
    d = _status()
    msg = f"{d['verdict']} · {d['merged']}/{d['total']} merged"
    return {"schemaVersion": 1, "label": "PQ yet?", "message": msg,
            "color": "red" if d["verdict"] != "YES" else "brightgreen"}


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

    if p == "/pqyet/api/badge":
        h._send(200, _badge())
        return True

    if p == "/bandwidth/api/stats":
        h._send(200, _bandwidth())
        return True

    return False
