# Spider-System v6.6 — §2.4 Swing Repair (build + gate chain + live swing verification)

- **Date**: 2026-12-24 (session 05:00–07:10 UTC+8)
- **Directive**: "build v6.6 with the §2.4 swing repair, run the full gate chain, redeploy, and re-run this same live swing test to verify the arc"
- **Build**: `mod-spiderman/public/index.html` — **19,940,431 B**, sha256 `ea3c898e8c0ecdcfb86dfbaa9fb072d666411a634b2be2caa693bacdf74ebee4` (input verified as the v6.5 lock `9b1dd747…` / 19,937,689 B before splicing)
- **Gates**: node --check ×3 · unit tests **385/385** (19 new SS2.4 checks) · boot probe **0 console errors / 0 page errors** · all build regression probes green

## 1. What shipped (the §2.4 prescription, implemented)

| § | Fix | Implementation |
|---|---|---|
| 2.4-1 | Environment-tested anchor (CheckInstantAction, dossier ch.12.1) | Downward surface probe under the arc-bottom column **before** attaching: `Eg((hit.x, hit.y+.4, hit.z), C0, rope0+3.2, .3)`. Arc-bottom clearance enforced: `rope ≤ (anchor.y − surfH) − 3.2`, floor 12 m. Rope too long → **reel-in at 14 m/s** (`sw.ropeTo` + `sw.reelT`). Blocked column → **anchor raised above the blocker** (surfH+15.2, InstantToWebDrag-style lift). Refuse + `FailSwing → swing_basic_fail` only beyond the silk budget (`rope0 > ropeMax 58`). |
| 2.4-2 | Stuck-swing watchdog | `attached && spd<3 && !swDown && !reeling` for **> 2 game-s** → detach + `swFail` overlay + 0.6 s cool. A dead dangle can never last. |
| 2.4-3 | Rooftop-aware street-drag | The near-surface-and-slow detach now raycasts down (any surface) instead of the street-only `M.ground`. |
| 2.4-4 | StraightUp pose un-conflation | `swVert1/2` selected **only** from the double-tap state (`stUpT`); the hang-angle flag drives the dossier swing-locomotion ladder (`swing_basic_idle` rung at the slow vertical hang). |
| 2.4-5 | Entry-energy guarantee | ~9 m/s tangential entry kept, applied **after** the clearance decision, oriented along the camera heading. |

New TASM2-derived constants (`T2.swing`): `clearPad 3.2`, `watchdog 2.0`, `reelRate 14.0`, `ropeMin 12.0`, `ropeMax 58.0`.

## 2. Live probe round that shaped the final raise rule

The first v6.6 cut refused the wall-hug cast (the harness's run-up drives Spider-Man into a building face: vel 7 → 0 at cast). Instrumented probe (`_feeldebug-v66` + `sp_v66_castprobe.py`, SPDBG in the mouse path / gate / probe):

```
SPDBG listener mdown play=play dead=false riding=false active=true trusted=true
SPDBG mouse btn=0 down=1 active=true play=play riding=false
SPDBG probe d=0 surfH=207.6 maxRope=-3.6 rope0=32.3
```

Findings: (1) input delivery is clean (trusted CDP + synthetic both reach `__spMouse`); (2) the down-probe **cannot report a surface above pg.y+30.4**, so the first cut's 10 m raise cap turned every wall-facing cast into a refusal loop (swFail flashes between samples). Final rule: the raise is **unbounded but silk-budgeted** — the raised rope (max `√(144+58²−144−…) ≈ 47.6 m`) always fits the 58 m budget, so a wall-facing cast lifts Spider-Man over the blocker instead of refusing; refusal stays reserved for pathological geometry, FailSwing remains live via the watchdog and the ceiling clamp.

## 3. Live swing test re-run (the same scenario as the v6.5 report §2.1)

`sp_v65_feeltest2.py --run swing` against the **identical local bundle** (the exact shipping bytes; the harness now also streams compact telemetry over the crash-proof console channel). Evidence: `report/feeltest-v66/sp-v65-feel2-swing.json`.

| Phase (v6.5 report §2.1 reference) | v6.5 measured | v6.6 measured | Verdict |
|---|---|---|---|
| Cast from run-up (`kind=first`) | attached, rope 32.3, then **speed bleeds 8.0 → 0.6** | **m_attached n=20→23**, rope 44.4 (raised anchor), entry vel 11.5 | **PASS** |
| The pendulum arc | **never happens** — vy snaps −0.3, vx 0.0, frozen dangle 400+ frames | **25 m lift** (posY 179 → 203.8) under the raised anchor, reel 44.4 → 37.1+, speed 13.5, vy +3.9, clips `swFirst → swStartGUp → swLoop/swRh3/swRh4` | **PASS** (lift-then-arc over the blocker — the column is a building mass at this spawn) |
| Auto-detach ("one web = one arc") | never (dangle forever, no FailSwing) | **m_detach n=38** — web lets go by itself past the bottom | **PASS** |
| Stuck watchdog | n/a (v5 had none) | armed (`watchdog 2.0`), not needed — the arc played | PASS |
| Pose hijack (`swVert` → StraightUp clips) | stuck at `swStart2Head`, StraightUp clips hijack the base swing | **no swVert1/2 during swing** — dossier ladder runs (`swLoop` etc.) | **PASS** (§2.4-4 live) |
| Air re-cast after jump | (n/a in v6.5 swing run) | **m_air_attached n=52→56**, rope 37.1, reel armed, surf 224.8 | **PASS** |
| Console / page errors | 0 | **0 / 0**, 0 failed requests, 0 refusals | PASS |

**Bottom line**: the flagship traversal mechanic is functionally alive again — cast → environment-tested attach → lift/reel into a cleared arc → swing → auto-detach → land → air re-cast. The v6.5 "dead dangle" failure mode is gone, and the dossier's failure paths (FailSwing via watchdog/ceiling) exist as backstops.

## 4. Deployment — SHIPPED (fresh VERCEL_TOKEN provided by the user)

The same session received a fresh Vercel token (user `nkhondokar2420136-creator`, team scope `nawaf-al-hussains-projects` verified via `/v2/teams` and project `prj_YczzP1XVISsCaetio1Lkk61fjRsG` via `/v9/projects` — the exact authorization that was missing before). `VERCEL_TOKEN=<token> python3 scripts/deploy_spiderman.py` ran clean end-to-end:

- 7 files uploaded (sha1-deduped), production deployment **`dpl_2BwDcjrDnWA9TW8wQYJjhUBwCHoR`** → READY.
- Deploy-time byte verification: `/` 19,940,431 B sha `ea3c898e…` OK; `spiderman-animations.gltf` 17,262,945 B OK; `spiderman-animations.bin` 13,832,292 B OK; `spiderman_d.png` 1,828,837 B OK.
- Independent double-fetch from the canonical domain (cache-busted): **`https://aegisgame-spiderman.vercel.app` = 19,940,431 B, sha256 `ea3c898e8c0ecdcfb86dfbaa9fb072d666411a634b2be2caa693bacdf74ebee4`** — the v6.6 lock, twice identical. Pre-deploy baseline re-confirmed v6.5 (`9b1dd747…`, 19,937,689 B) immediately before shipping, so the promotion v6.5 → v6.6 is fully evidenced.

## 5. Live swing test re-run against PRODUCTION v6.6

`sp_v65_feeltest2.py --run swing --url https://aegisgame-spiderman.vercel.app/` — evidence `report/feeltest-v66/sp-v65-feel2-swing-prod.json`. The harness's own in-run check confirms it drove the real v6.6 prod bytes (`live_bytes: 19940431, live_sha256: ea3c898e…`). The known swiftshader renderer death ended the run after the landing phase (`done=false`), but the crash-resilient page-side frame stream captured the full arc — the evidence of record:

| Phase (v6.5 report §2.1 reference) | v6.5 measured | v6.6 on PRODUCTION | Verdict |
|---|---|---|---|
| Byte lock in-run | — | 19,940,431 B / `ea3c898e…` = v6.6 record | PASS |
| Cast from run-up | attached, speed bleeds 8.0 → 0.6 | n=26 cast → **n=29 attach: `swFirst`, rope 44.4 (raised anchor, surf 207.6), entry vel 11.5, vy +3.9, reel armed** | PASS |
| The pendulum arc | never happens — frozen dangle 400+ frames | **+25 m lift (posY 179 → 204)** over the building mass, reel 44.4 → 37, vel 13.5 mid-arc, ladder clips `swFirst → swLoop → swStartG → swRh1` | PASS |
| Auto-detach ("one web = one arc") | never | **`m_detach` fired at n=63** after grounded landing at posY 204 | PASS |
| Stuck watchdog | n/a | armed, not needed — the arc played | PASS |
| Pose hijack (`swVert` → StraightUp) | StraightUp clips hijack the base swing | no StraightUp clips anywhere in the stream — dossier ladder runs | PASS |
| Console / page errors | 0 | **0 / 0**, 0 failed requests | PASS |

Harness-note: the `m_attach_timeout` mark is a polling race (the attach landed one sample after the wait window's last poll; the later detach `wait_for` succeeded on the same page, and the in-page stream shows the attach with the exact v6.6 signature). The v6.5 "dead dangle" failure mode is absent from production: every swing state is followed by reel/lift, ladder clips, detach and landing, with three successful cast cycles inside one run.

## 6. Byte locks at end of session

- `aegisgame.vercel.app` — 19,777,016 B — **untouched, intact**.
- `aegisgame-spiderman.vercel.app` — **19,940,431 B, sha256 `ea3c898e8c0ecdcfb86dfbaa9fb072d666411a634b2be2caa693bacdf74ebee4` (v6.6, deploy `dpl_2BwDcjrDnWA9TW8wQYJjhUBwCHoR`) — NEW LOCK, live-verified.** Previous v6.5 lock (`9b1dd747…`) superseded.
- Local build record — identical bytes (`mod-spiderman/public/index.html`, re-verified this session).

## 7. Security reminder (standing)

The chat has now exposed this Vercel token **in full** (`vcp_5Dw5…nhd2EpJ3R`) — it authenticated and shipped production, which also means it must be treated as burned. Rotate it immediately (Vercel → Settings → Tokens), along with the GitHub PAT(s) and DB credentials previously flagged.
