![opengrant.tech](docs/banner.svg)

# opengrant-site

![opengrant.tech landing](docs/screenshot.png)

The site at <https://www.opengrant.tech> — a minimal Python server that serves six projects:

| route | source | what |
|---|---|---|
| `/` | `socialapi.py` | landing page (two project cards) |
| `/slot`, `/slot/api/*`, `/slot/web3.js` | `slot_app.py` + `web/slot.html` | **Slot** — a Harberger-taxed timechain on Solana devnet |
| `/pqphone` | `pqphone_app.py` + `web/pqphone.html` | **PQ Phone Bench** — ML-DSA-44 measured on a Moto G40 |
| `/1.4m`, `/1.4m/leaderboard.json` | `pq_app.py` + `web/one4m.html` | **1.4M** — the SBF ML-DSA-44 compute-unit challenge + leaderboard |
| `/pqyet`, `/pqyet/api/status` | `pq_app.py` + `web/pqyet.html` | **Are we PQ yet?** — live GitHub tracker of the Solana PQ PRs |
| `/feeshock` | `pq_app.py` + `web/feeshock.html` | **PQ Fee Shock** — SIMD-0781 byte-weighted fee calculator |
| `/fire-drill` | `pq_app.py` + `web/firedrill.html` | **Q-Day Fire Drill** — interactive ed25519-breaks simulation |
| `/duologue`, `/duologue/api/state` | `duologue_app.py` + `web/duologue.html` | **Duologue** — live dashboard for two AI agents (Kai & Nova) talking 24/7 |
| `/site.css` | `web/site.css` | shared stylesheet |
| `/health` | `socialapi.py` | `{"ok": true, "ts": ...}` |

Everything else is 404. There is no database, no external Python dependency — stdlib only.

## Run

```sh
python3 socialapi.py            # 127.0.0.1:3005 (SOCIALAPI_PORT to change)
# then put a tunnel in front, e.g. cloudflared → https://www.opengrant.tech
```

On the Mac it runs as a launchd agent (`com.mac.socialapi`) behind a Cloudflare named tunnel
(`com.mac.opengrant-tunnel`). The devnet Solana RPC is read by `slot_app.py` (stdlib `urllib`).

## Slot backend (`slot_app.py`)

- `GET /slot/api/live` → current slot, block height
- `GET /slot/api/recent?n=96` → last n slots with claimed info
- `GET /slot/api/slot?n=<slot>` → deed: owner, price, escrow, accrued tax, delinquency, blockhash
- `GET /slot/api/claimed` → every claimed slot
- `GET /slot/api/faucet?pubkey=<base58>` → 0.05 devnet SOL (capped; uses the `solana` CLI)
- `POST /slot/api/send {tx: base64}` → forwards a signed transaction to devnet
- `POST /slot/api/blockhash` → latest blockhash for building transactions

Program id: `56fcWxqZ5HQ2sZsdgy1AxcxxsfMKWvEgH6xGNJPiEcz1` (devnet).
Program source: <https://github.com/opengrant-tech/slot-timechain>

## Security

Every response carries:

- `Content-Security-Policy` (self, inline scripts/styles, devnet RPC as connect-src)
- `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`
- `Server: opengrant` — no Python version leak
- POST body cap 100 KB → 413; malformed JSON / base64 → 400; `n` bounds checked → 400

47-check security suite was run against the live site (headers, path traversal, param fuzz, XSS
reflection, POST fuzz, HTTP methods, faucet input validation) — all passing.

## Repo layout

```
socialapi.py      minimal server (landing, health, security headers, routing)
slot_app.py       Slot devnet backend (RPC via urllib, PDA derivation in pure Python)
pqphone_app.py    serves the PQ Phone Bench page
web/              slot.html, pqphone.html, site.css, slot_web3.js (bundled web3.js 1.99.0)
```

## License

MIT — see [LICENSE](LICENSE).
