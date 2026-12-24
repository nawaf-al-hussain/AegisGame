# Spider-System v6.5 — Real-World Swing / Air-Combat Feel Verification

- **Date**: 2026-12-24 (session 03:26–05:15 UTC+8)
- **Directive**: "Conduct real-world testing to verify the swing/air combat feel"
- **Target**: production `https://aegisgame-spiderman.vercel.app/` (Spider-System v6.5, 19,937,689 B, sha256 `9b1dd747…` — live body re-verified byte-identical at test start) plus the identical local bundle for controlled passes
- **Method**: headless Chromium (swiftshader) driving the real game loop with the proven 450 ms rAF pacing; per-frame in-page telemetry (`__SPD()` + `__spidey.dump()`), synthetic input dispatch, crash-resilient buffered pulls. All timing metrics are in **game-time** (engine substep dt ≈ 16.7 ms; the earlier "dt clamp 0.2" applies to per-rendered-frame advance, not per controller substep).
- **Companion references**: dossier `ASM2_SpiderMan_Animation_Mechanics.pdf` (2026-12-22 ed.), ch. 5.2 / 6 / 9 / 12; live tuning tables `__T2` / `__T2G` captured during the run.

## 1. Executive verdict

| Area | Verdict | Evidence |
|---|---|---|
| Boot + console on production | **PASS** — 0 console errors, 0 page errors, 0 failed requests across every run (prod + local) | all feel/hang/profile reports |
| Byte locks at test start | **PASS** — base 19,777,016 B intact; spiderman live = v6.5 record exactly | header check |
| Dossier engine constants live | **PASS** — `__T2G` matches ch.12/13 values verbatim (see §4) | `sp-v65-feel2-air.json → t2/t2g` |
| **Web-swing feel** | **FAIL — critical.** The pendulum arc never happens; Spider-Man dangles motionless mid-air after every cast from a surface. Root-caused to cast-anchor geometry + collision pinning (§2). Shipped since ≥ v6.2. | `sp-v65-swing-telemetry.json`, `sp-v65-hangprobe.json`, profile run |
| **Air-combat feel** | **PASS with partials** — ballistic jump, air ladder, float-fall catch, combat-idle recovery, straight-up tier all correct; entry-order deviation flagged; airCtr/dive not exercised (ground race) (§3) | `sp-v65-feel2-air.json` |

**Bottom line**: the air-combat system plays like the dossier describes, but the flagship traversal mechanic — the web swing — is functionally dead in the deployed build. This is the concrete technical answer to "the spiderman mechanics is still not 1:1 as the game".

## 2. Swing: measured failure and root cause

### 2.1 What the telemetry shows (516-frame instrumented run, debug copy of the live bundle)

Cast from the spawn rooftop (pos −156, 176.2, 166) after a run-up:

- t = 0.00–0.22: cast fires, `kind=first`, rope = 32.3; entry impulse works (spd 11.3, vy +7.7 rising) — the pendulum begins.
- t = 0.28–0.95: speed bleeds 8.0 → 0.6 through what should be the arc's fastest region.
- t ≈ 1.62: vy snaps to exactly **−0.3** (one substep of gravity, 20.5 × 0.0167), vx damps to exactly **0.0**.
- t = 3.7–8.6 (400+ frames until probe end): **frozen dangle** — spd decays 2.5 → 1.2, Xr pinned at 30.3–30.9 against rope 32.3 (web never taut again), `swVert=1` throughout, overlay stuck at `swStart2Head`, no auto-detach, no street-drag detach, no FailSwing.

The player hangs on a slack web, motionless, forever. This matches the user-visible symptom: you press swing, the web fires, Spider-Man rises ~1 m and stops.

### 2.2 Root cause chain (all steps evidenced)

1. **Anchor geometry guarantees the arc bottom is below the cast point.** `hit = pg + fw·12; hit.y = pg.y + 30` and `rope = distance(pg, hit) = √(12² + 30²) = 32.3`. The pendulum's lowest point is `anchor.y − rope = pg.y + 30 − 32.3 = pg.y − 2.3` — **2.3 m below wherever the cast happened**.
2. **Casts happen at surfaces** (spawn rooftop y = 176.2; street level). The arc bottom is inside the rooftop/street mesh.
3. **The core's collision resolver pins the character at the surface** and zeroes the normal velocity every substep. Net effect measured: vy = −0.3 exactly (gravity per substep minus zeroing), Xr frozen, tangential speed decays via `T2.swing.slowDown` (0.16 exponential).
4. **Every recovery path is dead**:
   - Auto-detach ("one web = one arc") needs `hasBot && GD.y > −.14` (rising past the bottom) — the arc never reaches the bottom. `hasBot` itself fires on frame 0 (`GD.y < −.3` is true immediately because the player hangs below the virtual anchor), so the flag is meaningless as implemented.
   - Street-drag detach needs `T.y < M.ground(T.x,T.z) + 2.2` — `M.ground` knows only the **street**, not rooftops (176 < gH+2.2 is false when gH ≈ street), so the check can never fire on a rooftop.
   - The t>12 s slow-swing detach (`sw.t > 12 && spd² < 9`) exists but leaves the player in a dead dangle for 12 full game-seconds first, and on a rooftop it just drops Spider-Man onto the roof — still no arc was ever played.
5. **Why the pose looks wrong too**: `animMachine` maps the swing **hang-angle flag** (`swVert = GD.y < −.8 && Xr > 14`, true on almost every cast because the virtual anchor is straight above) onto the **StraightUp pull-up clips** (`swVert1/2`) — the dossier's double-tap-only pose hijacks the base swing pose (v6.5 M4 wiring conflates the angle flag with the pull-up state).
6. **Why the gates never caught it**: the v6.2 dive-probe's swing phase (B2) also produced zero samples (`done: false`, marks stop at `b1_end`) and was silently treated as complete; the v6.5 behavior gate ran the **finisher** probe only. The swing path has never survived a live probe until now.

### 2.3 Dossier conformance notes

- The real game **tests the environment before attaching** — dossier ch.12.1: "CheckInstantAction tests the environment and InstantToDock/InstantToWebDrag/… execute the attach" (attach radius 15.276948 + blend 0.058212). The mod attaches to a virtual sky point with **no clearance test at all** — the single decisive difference.
- Dossier ch.5.2: failed/broken swing must play `FailSwing → swing_basic_fail`. The deployed build has the clip wired (v6.5 M10, ceiling/break detach) but the broken-swing condition never triggers in the wild because the dangle state never classifies as "broken".

### 2.4 Required fix (prescription for v6.6)

1. **Environment-tested anchor (CheckInstantAction equivalent)**: before attaching, take a downward surface probe at the arc region (raycast, not the street-only `M.ground`) and enforce **arc-bottom clearance**: `rope ≤ (anchor.y − surfH) − 3.2` with `anchor.y = pg.y + 30`, keeping `rope ≥ 12` so a real arc remains. If clearance cannot be met, raise the anchor instead of shortening below the minimum; if neither works, refuse the cast and play `FailSwing → swing_basic_fail` (dossier behavior for a broken swing).
2. **Stuck-swing watchdog**: `attached && spd < 3 && !reeling` for > 2 game-s → detach + `swing_basic_fail`. This converts any future geometry deadlock into the dossier-correct failure animation within 2 s.
3. **Rooftop-aware street-drag**: replace the `M.ground` term in the "no street-drag" check with a downward raycast hit so the detach works over any surface.
4. **Un-conflate the StraightUp pose**: `swVert1/2` (pull-up) must be selected **only** from the double-tap state (`stUpT > 0`), never from the hang-angle flag `swVert`; the hang-angle flag should drive the dossier swing-locomotion ladder instead (`swing_basic_idle / up / movedown` per ch.5.2).
5. **Entry-energy guarantee**: keep the existing ~9 m/s tangential entry injection but apply it **after** the clearance fix, oriented along camera heading; a standstill cast must still produce a full arc.

## 3. Air combat: measured results (local v6.5 bundle, 107-frame full run, 0 errors)

| # | Behavior (dossier ref) | Observed clip sequence / metric | Verdict |
|---|---|---|---|
| A1 | Jump ballistic (ch.12.2) | `jumpHigh` vy +9.7 → +5.3 apex hang → `fall` with clean gravity ramp (−1.5 → −5.9 → −10.3) | **PASS** |
| A2 | Air attack ladder (ch.6.3/9: fb1→fb3→fb4→fb5→fb6 then attack01..05) | chain advances in air: `fall → airAtk4 → airA1 → airA4` … | **PASS with deviation** — entry landed on `airAtk4` before `airA1/airA4`; expected seg order starts `airE → airA1`. Ladder-init review recommended (may be enemy-less entry shortcut). |
| A3 | Landing float catch (M2, `float_fight_fallon` family) | `airFall2` playing at touchdown with `stance=Combo` | **PASS** |
| A4 | Ground re-entry (ch.9: MCCombatIdle → ground_fight_idle) | `c1 → gRun2I → cIdle → idle` | **PASS** |
| A5 | StraightUp double-tap (M4, ch.12.2 tiers) | `swVert1` rise, vy peak +12.3, single stage at `stUpTier=0` (correct: stage 2 requires upgrade) | **PASS** |
| A6 | Air avoid `airCtr` → `float_fight_counter02` (ch.6.3) | racer grounded before the KeyC dispatch → ground `avoid` played instead | **UNTESTED** — needs an elevated-entry probe with the dodge dispatched mid-fall |
| A7 | Dive exit `SwingToDive/swing_dive` family (ch.5.2) | same ground race — not exercised | **UNTESTED** |
| A8 | Combo persistence across damage/land (ch.13) | `stance=Combo` held through the landing catch window | **PASS (soft)** |

Console: 0 errors / 0 page errors / 0 failed requests for the whole run.

## 4. Live engine-constant audit (`__T2G` captured in-run vs dossier ch.12/13)

| Constant | Dossier | Live | Match |
|---|---|---|---|
| attachR | 15.276948 | 15.276948 | ✓ |
| attachBlend / Move | 0.058212 / 0.057468 | 0.058212 / 0.057468 | ✓ |
| StartSwing blends | 0.125 / 0.5 | startBlendA/B 0.125 / 0.5 | ✓ |
| Swing arc param | 2.0 | swingArc 2 | ✓ |
| counter pre-window | 12.206299 (→ 0.4069 s @30 fps) | 12.206299 / 0.4068766 s | ✓ |
| counter radii near/far/super/back | 15.276948 / 15.148748 / 15.149765 / 14.711762 | identical | ✓ |
| landAirSplit pair | 14.276948 / 14.276917 | identical | ✓ |
| flag band | 8 / 32 / −32 / −128 | identical | ✓ |
| AirToWallJudge | −127.999992 / 8 | identical | ✓ |
| StraightUp tiers | [−35,−38,−40,−42] / [−54,−58,−60,−62], vmax 45 | identical | ✓ |
| Web fluid | 8 shots / 1.1 s / skill 16 | webMax 8 / 1100 ms / 16 | ✓ |
| Super tiers | 50 / 80 / 100, dmg ×1.5 | identical | ✓ |
| Anim LOD | 40 / inSight / outSight 64 | 40 / 16 / 64 | ✓ |
| finisher gate | combo ≥ 6 | finisherCombo 6 | ✓ |

The constant layer is fully conformant. The swing failure is pure runtime geometry/collision, not tuning.

## 5. Tooling and reproducibility

New harness scripts (all crash-resilient, all evidence streamed or buffered):

- `scripts/sp_v65_feeltest2.py` — buffered real-world feel runs (`--run swing|air`, `--url prod|local`); per-phase bulk telemetry pulls (screenshot capture proved unreliable on the dying swiftshader renderer — numeric telemetry is the evidence of record).
- `scripts/sp_v65_hangprobe.py` — 3-experiment freeze classifier (prod vs local, walk vs no-walk; `1+1` heartbeat with hard timeouts).
- `scripts/sp_v65_profile.py` — CDP sampling profiler across the cast.
- `scripts/sp_v65_dbgprobe.py` + `_feeldebug/` — instrumented copy of the live bundle (6 probe points in the cast/pendulum/detach paths); the byte-locked `index.html` is never modified.

Evidence files: `report/sp-v65-feel-swing.json`, `report/sp-v65-feel-air.json`, `report/sp-v65-feel2-air.json`, `report/sp-v65-hangprobe.json`, `report/sp-v65-swing-telemetry.json`, `report/sp-v65-freeze-profile-top.txt`.

Known harness limitation: swiftshader renderer dies after minutes of gameplay (documented since v6.2); all sessions therefore stream or buffer evidence progressively. This limitation affects **probe stability only** — the telemetry itself is engine-truth (same code path as a human session).

## 6. Status of the byte locks at end of test

- `aegisgame.vercel.app` — 19,777,016 B — **untouched, intact**.
- `aegisgame-spiderman.vercel.app` — live body re-fetched during this session: 19,937,689 B, sha256 `9b1dd74722b5a4b1a7bd6fe7fa1fab4ed7c23f5c1a50ad201293f251538c6e4b` = the v6.5 build record exactly. The v6.2b lock cited in earlier notes is superseded by the v6.5 verification record (deploy `dpl_D7hTi5B4eTgBE3py6uTk9oEZPwLb`).

No code changes were made in this pass; the deployed bytes are unchanged. The v6.6 swing-repair build (§2.4) is the next directive candidate and will re-run the full gate chain plus this same real-world swing test before any deployment.
