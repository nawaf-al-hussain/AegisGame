# AegisGame — verbatim rehost of AEGIS

1:1 rehost pipeline for the browser game at `https://aegis.mnimiy.com/`
(open source: `github.com/Mnilax/aegis`), following the same strict
verbatim-first method proven on RacingGame: **capture → decode → patch
minimally → host → verify**.

> 1:1 means byte-level parity, proven at three gates — byte, boot, visual.
> Nothing is re-implemented.

## Status

| Phase | Item | State |
| --- | --- | --- |
| 1 | Recon | DONE — site directly reachable from sandbox (no WAF block); served by Cloudflare; the whole game is ONE self-contained HTML file, 19,777,016 B |
| 1 | Byte-exact capture | DONE — `reference/index.html` fetched byte-exact (`content-length` == download), wire-determinism proven by double-fetch `cmp` OK; sha256 `332f0eb9…5902c` |
| 2 | Asset decoding | DONE — three.js single-file build; fonts/levels/audio inlined as `data:`/JS blobs; zero external asset requests (boot request profile = `[document, inline blob: script]` on BOTH sides); no Cloudflare-injected script markers (`/cdn-cgi/` etc.: zero matches) |
| 3 | Repo scaffold | DONE |
| 4 | Surgical patch | **ZERO patches needed** — shipped `prototype/public/index.html` is byte-identical to the pristine capture (sha256 equal) |
| 5 | Vercel deploy | DONE — project `aegisgame` in team `nawaf-al-hussains-projects`, Root Directory `prototype`; see `report/deploy-verification.json` |
| 6 | Gates (byte / boot / visual) | **ALL PASS** — byte: sha256 equal; boot: canvas ready, 0 console errors, 0 pageerrors, 0 unhandled rejections, 0 failed requests, identical request profiles, rAF loop + audio worker alive on both sides; visual: WebGL framebuffers statistically identical (26/26 frames, center RGB `[5,16,34]` both, lit cells 37072 vs 37069 of 57600) + byte-identical paired composited frames — see `report/visual-gate.png` (looked at by eye) |
| 7 | Spider-Man suit #28 mod | **DEPLOYED (v3, TASM2-accurate rebuild), GATES PASS** — a ground-up **separate gameplay system**: 44 genuine TASM2 clips of the 403 shipped in the zip drive his own rig (idle/walk/run, jumps, the full swing tree `swing_first_start`→`swing_basic_new_up/down`→`swing_out_headdown1..4`→`swing_parachute`/`swing_dive`→roll landings, grapple-zip variants, turnbacks, `far_attack`, melee `c1..c3`); pendulum web-swing (rope reel in/out, lateral steer, release air-jump flip, `E` quit-flip into dive), geometry-picked web-zip, web shot, dive+roll landings. **Camera fixed**: the mouse is the sole writer of camera yaw/pitch, the boom basis is refreshed per substep, and his body turns independently (model-yaw counter-rotation) — holding `A/D` rotates the body 1.56 rad with 0.00 camera drift; speed FOV + boom pull-back during swings/dives. Separate build (`mod-spiderman/`) so the verbatim rehost above stays byte-identical. Live: https://aegisgame-spiderman.vercel.app — see `report/deploy-verification-spiderman-v3.json` |

## Layout

```
AegisGame/
├── reference/          # pristine capture. READ-ONLY forever.
├── prototype/          # verbatim build (Vercel Root Directory = prototype)
│   ├── public/         # ship surface: byte-verbatim index.html
│   └── vercel.json
├── mod-spiderman/      # suit #28 mod: own build, own Vercel project
│   ├── public/         # modded index.html + spiderman/ glTF assets
│   ├── src-patch/      # the 3 changed/new source files vs upstream
│   └── README.md       # design, verification, copyright note
├── upstream-src/       # clone of github.com/Mnilax/aegis (gitignored)
├── scripts/            # capture / gate / mod-probe tooling (committed)
└── report/             # verification evidence (JSON + screenshots)
```

## The game

Single-file three.js flight/combat game ("AEGIS"): hangar menu with 5 modes,
suit showcase (27 suits), procedural audio via an inline blob Worker
(32 kHz AudioBuffer decode), all assets inlined. No backend, no external
requests — ideal verbatim-rehost target.

## Capture (Phase 1)

`curl` (browser UA) fetches the complete document byte-exact; the wire body
is deterministic (two fetches compared equal). Headless-Chromium probes
(`scripts/aegis_boot_gate.py`, `aegis_bootprobe.py`, `aegis_fbprobe.py`)
verify boot health: ready canvas, request profile, console/page errors,
unhandled rejections, worker lifecycle, rAF pacing, and — via
`preserveDrawingBuffer` instrumentation — the actual WebGL framebuffer.

## Gates (Phase 6)

1. **Byte gate** — shipped file sha256 vs `reference/`; zero deviations.
2. **Boot gate** — original and rehost booted with the identical validated
   recipe (swiftshader GL + 450 ms rAF throttle injected before page scripts):
   canvas `#game` attached, 0 console errors, 0 pageerrors, 0 unhandled
   rejections, 0 failed requests, identical request profiles on both sides.
3. **Visual gate** — side-by-side sheet `report/visual-gate.png`, inspected
   by eye: composited boots + WebGL framebuffer reconstructions for both
   sides. Scene content identical; DOM overlay identical.

### Headless compositor artifact (documented)

Under swiftshader, grabbed composited frames randomly MISS the WebGL canvas
layer (DOM renders, canvas black) — on the ORIGINAL site too, at random.
`Page.captureScreenshot` / screencast also stall when the page produces no
damage. Workarounds proven in `scripts/` (see the notes in each file):
per-attempt compositor priming via viewport round-trip, never cancelling
playwright calls (a pending CDP send wedges the connection), timeboxed
`browser.close()`, and framebuffer `readPixels` ground truth via
`preserveDrawingBuffer` instrumentation. All instrumentation is probe-only;
shipped bytes are untouched.

## Security rules

- No credentials anywhere in this repo, in chat, or on disk.
- Repo stays **private**. Vercel team-level Deployment Protection stays ON.
- `reference/` is frozen after capture: never modified, only hashed against.
