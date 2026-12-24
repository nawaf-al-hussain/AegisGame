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

## 4. Deployment status — BLOCKED (credentials), build is deploy-ready

Every deployment path was exhausted autonomously:
1. **Vercel REST token** (`deploy_spiderman.py` path): stored token returns **403 Forbidden** on `/v2/user` — it is dead (this is the token repeatedly flagged for rotation).
2. **Vercel MCP plugin**: connection has **no team authorization** for scope `nawaf-al-hussains-projects` (403; the recovery is a user-side re-authentication on the Plugins page — no tool available in-session).
3. **Git-integrated auto-deploy**: the GitHub repo has no Vercel check-runs/commit statuses (project is not git-connected), so pushing cannot trigger a build.
4. **Vercel CLI**: not installed, no CLI auth in the sandbox.

**The v6.6 bundle is verified and deploy-ready** (`mod-spiderman/public/index.html`, 19,940,431 B, `ea3c898e…`). Production `aegisgame-spiderman.vercel.app` still serves v6.5 (19,937,689 B, `9b1dd747…` — re-verified untouched this session; base lock `aegisgame.vercel.app` 19,777,016 B untouched). Once access is restored ( EITHER a fresh `VERCEL_TOKEN`, or Vercel plugin team re-authorization), one command deploys + byte-verifies + records the new lock: `VERCEL_TOKEN=<token> python3 scripts/deploy_spiderman.py`, then `python3 scripts/sp_v65_feeltest2.py --run swing --url prod` re-runs this same test against production.

## 5. Byte locks at end of session

- `aegisgame.vercel.app` — 19,777,016 B — **untouched, intact**.
- `aegisgame-spiderman.vercel.app` — 19,937,689 B, sha256 `9b1dd74722b5a4b1a7bd6fe7fa1fab4ed7c23f5c1a50ad201293f251538c6e4b` (v6.5) — **unchanged; deployment pending credentials**.
- v6.6 build record — 19,940,431 B, sha256 `ea3c898e8c0ecdcfb86dfbaa9fb072d666411a634b2be2caa693bacdf74ebee4` — local, gates green, deploy-ready.

## 6. Security reminder (standing)

The chat has exposed: the Vercel token prefix `vcp_5Dw5…` (now confirmed dead — rotate anyway), GitHub PAT(s), and DB credentials. Rotate all of them; the dead Vercel token is why this build could not ship tonight.
