# Spider-Man suit #28 — AEGIS mod (Spider-System v3: TASM2-accurate rebuild)

Adds the rigged Spider-Man character (from the uploaded *The Amazing
Spider-Man 2* mobile rip) as **suit #28** in AEGIS as a **completely separate
gameplay system**. He shares only the world with Iron Man — the city,
terrain, NPCs, encounters and camera rig. His movement, animation and
powers are his own:

- **own body**: the glTF skin is driven by its own `AnimationMixer` playing
  the character's **own baked clips** (44 of the 403 clips shipped with the
  file — authored for this exact Biped skeleton). No bone retargeting.
- **own controller**: when suit 28 is active, the Iron Man movement function
  (`SI`) is replaced by a standalone spider controller. Jumping is a pure
  jump — **no flight jets, no boost, no hover**. There is no repulsor fire,
  no beam, no shield, no tether, no fracture.
- **own camera behavior (TASM2 third-person)**: the mouse is the **sole**
  writer of camera yaw/pitch; `A/D` strafe while **Spider-Man's body turns
  independently** (model-yaw counter-rotation against the shared rig root);
  running never rotates the camera; the boom pulls back and the FOV kicks in
  with speed, swings and dives.
- **his powers**:
  - **Web swing** — hold `LMB` (ground yank or mid-air): raycasts the shared
    world colliders, anchors a rope, applies a pendulum constraint with
    reel-in (`W`), payout (`S`), lateral steering (`A/D`) and tangential pump;
    `Space` while attached = release air-jump flip; `E` while attached =
    quit-flip into a dive (left/right by strafe). Rope + anchor rendered from
    his hand. Clips: first cast `swing_first_start`, ground cast
    `swing_start_ground_front_righthand_new`, air cast `swing_start_basic`,
    side casts `swing_start_left_lefthand` / `..._right_righthand` →
    `swing_basic_new_up/down` / `swing_basic_headup` / `swing_movedown` →
    release tiers `swing_out_headdown1..4` → `swing_parachute` / `swing_dive`
    → `swing_dive_to_ground_roll` / `parkour_land_small/big`.
  - **Web zip** — `RMB`: raycast grapple pull to a surface point; the cast
    clip is picked by geometry (`ground_idle_to_grapple_launch_short/long/
    left/right/twohands`) → `grapple_flying_idle_loop` → `grapple_roll`.
  - **Web shot** — `Q`: `far_attack` clip, tracer bolt, canvas web splat,
    enemy area damage via the game's own incident pipeline.
  - **Melee combo** — `F`: `ground_fight_basic_attack_c1/c2/c3` chain with
    area damage.
  - **Dive** — hold `E` mid-air (faster fall, `swing_dive`); hard landings
    after dives roll out.
  - **Turnbacks** — a sharp reversal while running plays
    `turnback_left/right`.

**Live: https://aegisgame-spiderman.vercel.app** — hangar → `G` → arrows to
suit 28 → `Enter` → `Y` suit-up → `Enter` to play.

## Ground rules kept

- The **verbatim 1:1 rehost is untouched**: `../reference/index.html` and
  https://aegisgame.vercel.app still serve the pristine, zero-patch,
  byte-identical build (sha256 `332f0eb9…` re-verified after this deploy).
- The mod is a separate build, a separate Vercel project
  (`rootDirectory=mod-spiderman`) and a separate repository tree.

## How it is built

The built `index.html` is patched from the v2 base by
`../scripts/build_spider_v3.py` (anchored, idempotent, `node --check`
verified):

| Patch | What it does |
|---|---|
| replace `y3` module (`../scripts/spider_module_v2.js`, v3) | own-rig character: no retargeting, height-normalized 1.84 m, own mixer, 44-clip filtered parse (403 → 44, ~3 s), animation state machine (ground/air/swing/zip/combat + one-shot overlays), **body-yaw counter-rotation**, rope + splat rendering |
| inject controller (`../scripts/spider_controller_v2.js`, v3) before `SI` | standalone physics: locomotion, jump (consumed before the swing cast), pendulum rope constraint, zip grapple, dive, capsule sweeps on the shared colliders; **mouse owns camera yaw/pitch; `WB`/`dB` boom basis refreshed per substep**; model-yaw; sets the shared output flags the camera/HUD/audio already read |
| camera hooks in the shared boom | `Q.fov` and `kB` targets become spider-tuned while suit 28 is active (`__spCamFov` / `__spCamBoom`): speed FOV, swing/dives pull-back; Iron Man untouched |
| keydown / mousedown / mouseup reroute | suit-28 inputs go to the spider system; Iron Man specials (jets `F`/`V`, repulsors, shield `5`, tether `6`, fracture `X`, tricks `J/K/L/T`) are no-ops |
| `aE` state | `web:` payload now carries the spider controller state to the module |
| HUD | repulsor charge bar hidden in spider mode; stance label shows `Ground / Sprint / Web swing / Web zip / Combo / Dive`; kit overrides `run 9.6 / sprint 16.5` |
| gallery | suit-28 tip: "Hold LMB to web-swing. RMB web-zips to a point. Q web-shots. F melee combo." |

Probes (probe-only instrumentation, shipped bytes untouched):
`../scripts/spiderman_v2_gameplay_probe.py`, `spiderman_v2_powers_probe.py`,
`spider_v2_online_visual.py`.

## Files

```
mod-spiderman/
├── public/index.html        # built game (19.87 MB), served at /
├── public/spiderman/        # gltf + bin + diffuse (33 MB), immutable-cached
└── vercel.json              # outputDirectory + cache headers
```

## Verification (2026-12-18, Spider-System v3)

See `../report/deploy-verification-spiderman-v3.json`. Highlights:

- **Byte gate**: live `sha256 == local build` (`f2a285a1…`, 19,870,532 B)
  on index + gltf + bin + texture.
- **Boot gate (online)**: 0 console errors / 0 pageerrors / 0 failed
  requests; HUD `SPIDER-MAN 28 / 28`; glTF parses and binds.
- **Camera gate (online, the v2 regression fixed)**: holding `A` for 1 s
  rotates the **body** 1.56 rad while the **camera yaw drift stays 0.00**;
  a mouse flick still orbits (0.31 rad); running drifts the camera by 0.00.
- **Gameplay gate (online)**: trusted-key jump goes airborne with `fly=false`
  (no jets); web swing attaches (`swFirst` → `swLoop`, rope 6.4–7.3 m),
  release detaches and lands; web shot fires (`shots=1`); web zip engages
  (`zip=true`, vel 9.4) and recovers grounded; melee combo plays `c1`.
- **Visual (framebuffer, probe-only)**: podium + live gallery overview show
  the TASM2 Spider-Man on his own rig — `../report/sp2-fb-podium.png`,
  `../report/sp2-online-podium.png`.
- **Headless limitation (documented, upstream)**: sustained play-mode
  rendering crashes the swiftshader renderer after ~1–3 minutes **in the
  pristine upstream build too** (`../report/swing-bisect.json`). Gameplay
  evidence is therefore streamed via an in-page scripted runner across
  several short probe runs.

## Copyright note

The Spider-Man assets are ripped from Gameloft's mobile game (Marvel IP).
They are fine inside this private repository, but the public mod URL serves
them to anyone with the link. That is the owner's call; the verbatim AEGIS
deployment carries no such content.
