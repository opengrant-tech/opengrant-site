"""slot — a Harberger-taxed timechain on Solana devnet (backend).

Routes (mounted under /slot in socialapi.py):
  GET  /slot                          -> web/slot.html
  GET  /slot/web3.js                  -> bundled @solana/web3.js (IIFE)
  GET  /slot/api/live                 -> {slot, blockHeight, time}
  GET  /slot/api/recent?n=96          -> last n slots + claimed map
  GET  /slot/api/slot?n=NNN           -> one slot's deed + block info
  GET  /slot/api/claimed              -> every claimed slot
  GET  /slot/api/faucet?pubkey=...    -> 0.05 devnet SOL (capped)
  POST /slot/api/send  {tx: base64}   -> forwards a signed tx to devnet
  POST /slot/api/blockhash            -> {blockhash, lastValidBlockHeight}

On-chain program: program id below. Account layout (80 bytes):
  [0] version, [1..33] owner, [33..41] price, [41..49] escrow,
  [49..57] last_settle, [57..65] claimed_at, [65] bump, [66..74] slot.
"""
import base64
import hashlib
import json
import os
import subprocess
import time
import urllib.request

PROGRAM_ID = "56fcWxqZ5HQ2sZsdgy1AxcxxsfMKWvEgH6xGNJPiEcz1"
RPC_URL = os.environ.get("SLOT_RPC", "https://api.devnet.solana.com")
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
ACCOUNT_SIZE = 80
YEAR = 31_536_000
TAX_BPS = 500          # 5% / year
FEE_BPS = 200          # 2% / sale
CLAIM_FEE = 5_000_000  # 0.005 SOL
SOLANA_BIN = os.environ.get("SOLANA_BIN", "solana")
WALLET = os.environ.get("SLOT_WALLET", os.path.expanduser("~/.config/solana/id.json"))

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58enc(b):
    n = int.from_bytes(b, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = _B58[r] + s
    pad = len(b) - len(b.lstrip(b"\0"))
    return "1" * pad + (s or "")


def b58dec(s):
    n = 0
    for c in s:
        n = n * 58 + _B58.index(c)
    pad = len(s) - len(s.lstrip("1"))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * pad + body


_PROG_BYTES = b58dec(PROGRAM_ID)
_P = 2 ** 255 - 19
_D = (-121665 * pow(121666, _P - 2, _P)) % _P


def _on_curve(b):
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    sign = b[31] >> 7
    if y >= _P:
        return False
    y2 = y * y % _P
    x2 = (y2 - 1) * pow((_D * y2 + 1) % _P, _P - 2, _P) % _P
    if x2 == 0:
        return sign == 0
    return pow(x2, (_P - 1) // 2, _P) == 1


def find_pda(seeds, program_bytes=_PROG_BYTES):
    for bump in range(255, -1, -1):
        # Solana hashes: seeds || bump || program_id || "ProgramDerivedAddress"
        h = hashlib.sha256(b"".join(seeds) + bytes([bump]) + program_bytes
                           + b"ProgramDerivedAddress").digest()
        if not _on_curve(h):
            return b58enc(h), bump
    raise ValueError("no bump")


def slot_pda(n):
    return find_pda([b"slot", int(n).to_bytes(8, "little")])


_cache = {}


def rpc(method, params, ttl=0, timeout=25):
    key = (method, json.dumps(params, sort_keys=True, default=str))
    now = time.time()
    if ttl and key in _cache and now - _cache[key][0] < ttl:
        return _cache[key][1]
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(RPC_URL, data=body, headers={
        "content-type": "application/json",
        "user-agent": "Mozilla/5.0 slot-app",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    if d.get("error"):
        raise RuntimeError(json.dumps(d["error"])[:200])
    res = d.get("result")
    if ttl:
        _cache[key] = (now, res)
    return res


def _decode(pk, b64):
    try:
        b = base64.b64decode(b64)
    except Exception:
        return None
    if len(b) < ACCOUNT_SIZE or b[0] != 1:
        return None
    return {
        "pda": pk,
        "slot": int.from_bytes(b[66:74], "little"),
        "owner": b58enc(b[1:33]),
        "price": int.from_bytes(b[33:41], "little"),
        "escrow": int.from_bytes(b[41:49], "little"),
        "lastSettle": int.from_bytes(b[49:57], "little", signed=True),
        "claimedAt": int.from_bytes(b[57:65], "little", signed=True),
        "bump": b[65],
    }


def claimed_map():
    res = rpc("getProgramAccounts", [PROGRAM_ID, {
        "encoding": "base64",
        "filters": [{"dataSize": ACCOUNT_SIZE}],
    }], ttl=4, timeout=30) or []
    out = {}
    for it in res:
        st = _decode(it["pubkey"], it["account"]["data"][0])
        if st:
            out[int(st["slot"])] = st
    return out


def _tax_due(st, now=None):
    now = int(now or time.time())
    elapsed = max(0, now - int(st.get("lastSettle") or now))
    return st["price"] * TAX_BPS * elapsed // (10000 * YEAR)


def live():
    slot = rpc("getSlot", [], ttl=0.6)
    bh = rpc("getBlockHeight", [], ttl=2)
    return {"slot": slot, "blockHeight": bh, "time": int(time.time()),
            "program": PROGRAM_ID, "rpc": RPC_URL,
            "taxBps": TAX_BPS, "feeBps": FEE_BPS, "claimFee": CLAIM_FEE}


def recent(n=96):
    n = max(1, min(int(n or 96), 400))
    cur = rpc("getSlot", [], ttl=0.6)
    cm = claimed_map()
    slots = []
    for s in range(cur - n + 1, cur + 1):
        st = cm.get(s)
        slots.append({"n": s, "claimed": bool(st),
                      "price": st["price"] if st else 0,
                      "owner": st["owner"] if st else None})
    return {"current": cur, "slots": slots, "claimedTotal": len(cm)}


def slot_detail(n):
    n = int(n)
    pda, bump = slot_pda(n)
    out = {"n": n, "pda": pda, "bump": bump, "claimed": False}
    try:
        acc = rpc("getAccountInfo", [pda, {"encoding": "base64"}], ttl=2)
        val = (acc or {}).get("value")
        if val:
            st = _decode(pda, val["data"][0])
            if st:
                due = _tax_due(st)
                out.update(st)
                out["claimed"] = True
                out["lamports"] = val.get("lamports", 0)
                out["taxDue"] = due
                out["delinquent"] = due > st["escrow"]
    except Exception as e:
        out["stateError"] = str(e)[:160]
    try:
        blk = rpc("getBlock", [n, {"transactionDetails": "none", "rewards": False,
                                   "maxSupportedTransactionVersion": 0}], ttl=60)
        if blk:
            out["blockhash"] = blk.get("blockhash")
            out["blockTime"] = blk.get("blockTime")
            out["parentSlot"] = blk.get("parentSlot")
    except Exception as e:
        out["blockError"] = str(e)[:120]
    return out


_faucet = {"seen": {}, "total": 0}


def faucet(pubkey):
    pk = (pubkey or "").strip()
    try:
        b = b58dec(pk)
    except Exception:
        b = b""
    if len(b) != 32:
        return 400, {"error": "bad pubkey"}
    if pk in _faucet["seen"]:
        return 429, {"error": "already requested", "signature": _faucet["seen"][pk]}
    if _faucet["total"] >= 60:
        return 429, {"error": "faucet cap reached"}
    cmd = [SOLANA_BIN, "transfer", "--allow-unfunded-recipient", pk, "0.05",
           "--url", RPC_URL, "--keypair", WALLET]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except Exception as e:
        return 500, {"error": "faucet failed: " + str(e)[:120]}
    sig = None
    for line in (r.stdout or "").splitlines():
        if line.strip().startswith("Signature:"):
            sig = line.split(":", 1)[1].strip()
    if not sig:
        return 500, {"error": ((r.stderr or r.stdout or "faucet failed")[-200:])}
    _faucet["seen"][pk] = sig
    _faucet["total"] += 1
    return 200, {"signature": sig, "lamports": 50_000_000}


def send_tx(payload):
    tx = (payload or {}).get("tx")
    if not isinstance(tx, str) or len(tx) > 4096:
        return 400, {"error": "tx missing"}
    try:
        raw = base64.b64decode(tx)
        if not raw:
            raise ValueError("empty")
    except Exception:
        return 400, {"error": "bad base64"}
    try:
        sig = rpc("sendTransaction", [tx, {"encoding": "base64", "skipPreflight": False,
                                           "preflightCommitment": "confirmed",
                                           "maxRetries": 3}], timeout=30)
        return 200, {"signature": sig}
    except Exception as e:
        return 400, {"error": str(e)[:300]}


def _j(h, obj, code=200, ttl=0):
    b = json.dumps(obj, ensure_ascii=False, default=str).encode()
    h.send_response(code)
    h.send_header("content-type", "application/json; charset=utf-8")
    h.send_header("content-length", str(len(b)))
    h.send_header("access-control-allow-origin", "*")
    h.send_header("cache-control", "no-store" if not ttl else "public, max-age=0, s-maxage=%d" % ttl)
    h.end_headers()
    h.wfile.write(b)


def _file(h, name, ctype):
    fp = os.path.join(WEB, name)
    b = open(fp, "rb").read() if os.path.exists(fp) else b"missing"
    h.send_response(200)
    h.send_header("content-type", ctype)
    h.send_header("content-length", str(len(b)))
    h.send_header("cache-control", "public, max-age=0, s-maxage=300")
    h.end_headers()
    h.wfile.write(b)


def slot_route(h, p, qs):
    try:
        if p in ("/slot", "/slot/"):
            return _file(h, "slot.html", "text/html; charset=utf-8") or True
        if p == "/slot/web3.js":
            return _file(h, "slot_web3.js", "application/javascript; charset=utf-8") or True
        if p == "/slot/api/live":
            return _j(h, live(), ttl=1) or True
        if p == "/slot/api/recent":
            try:
                nn = int(qs.get("n", 96))
            except Exception:
                return _j(h, {"error": "bad n"}, 400) or True
            return _j(h, recent(nn), ttl=1) or True
        if p == "/slot/api/slot":
            try:
                nn = int(qs.get("n", 0))
            except Exception:
                return _j(h, {"error": "bad n"}, 400) or True
            if nn < 0 or nn >= 2 ** 63:
                return _j(h, {"error": "bad n"}, 400) or True
            return _j(h, slot_detail(nn), ttl=1) or True
        if p == "/slot/api/claimed":
            cm = claimed_map()
            return _j(h, {"claimed": list(cm.values()), "count": len(cm)}) or True
        if p == "/slot/api/faucet":
            code, out = faucet(qs.get("pubkey", ""))
            return _j(h, out, code) or True
        return False
    except Exception as e:
        return _j(h, {"error": str(e)[:240]}, 502) or True


def slot_post(h, path, payload):
    """Called from socialapi.do_POST for /slot/* POSTs."""
    if path == "/slot/api/send":
        code, out = send_tx(payload)
        _j(h, out, code)
        return True
    if path == "/slot/api/blockhash":
        try:
            b = rpc("getLatestBlockhash", [{"commitment": "confirmed"}], timeout=20)
            _j(h, {"blockhash": b["value"]["blockhash"],
                   "lastValidBlockHeight": b["value"]["lastValidBlockHeight"]})
        except Exception as e:
            _j(h, {"error": str(e)[:200]}, 502)
        return True
    return False
