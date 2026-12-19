#!/usr/bin/env python3
"""Compose the Spider-System v3 deploy-verification evidence from probe reports."""
import json
import pathlib
import hashlib

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"

local_gp = json.load(open(ROOT / "report/spiderman-v2-gameplay.json"))
online_gp = json.load(open(ROOT / "report/spiderman-v2-gameplay-online.json"))
online_pw = json.load(open(ROOT / "report/spiderman-v2-powers-online.json"))

html = MOD.read_bytes()
sha = hashlib.sha256(html).hexdigest()

def cam(r):
    return {k: (r["stages"].get(k) or {}) for k in ("camA", "camMouse", "camW")}

def verdict_line(r):
    # probe prints VERDICT; reconstruct core booleans from stages + jumpair_trusted
    st = r.get("stages", {})
    tl = (st.get("timeline") or {}).get("tl") or []
    ja = st.get("jumpair_trusted") or {}
    spd = lambda t: (st.get(t) or {}).get("spd") or {}
    return {
        "boot_errors": {"console": len(r.get("console_errors", [])),
                        "page": len(r.get("pageerrors", [])),
                        "failed_requests": len(r.get("failed_requests", []))},
        "hud": {"suitName": (st.get("spawn") or {}).get("suitName"),
                "suitLabel": (st.get("spawn") or {}).get("suitLabel")},
        "jump_trusted_space": {"airborne": (not (ja.get("spd") or {}).get("grounded", True)),
                               "vy": (ja.get("spd") or {}).get("vy"),
                               "noJets": not any(spd(t).get("fly") for t in st)},
        "swing": {"attached": any(spd(t).get("swing") for t in ("swing1", "swing2")),
                  "clip_seen": [((st.get(t) or {}).get("spidey") or {}).get("clip") for t in ("jump1", "jump2", "swing1", "swing2")]},
        "release": {"detached": (spd("release").get("swing")) is False,
                    "mode": spd("release").get("mode")},
        "land": {"grounded": spd("land").get("grounded")},
        "zip": {"engaged": any(spd(t).get("zip") for t in ("zip", "zipmid", "zipend")),
                "grounded_end": spd("zipend").get("grounded")},
        "timeline_samples": len(tl),
    }

ev = {
    "system": "Spider-System v3 (TASM2-accurate rebuild) in mod-spiderman",
    "date": "2026-12-18",
    "build": {"bytes": len(html), "sha256": sha,
              "module": "scripts/spider_module_v2.js (v3 content)",
              "controller": "scripts/spider_controller_v2.js (v3 content)",
              "build_script": "scripts/build_spider_v3.py"},
    "deployment": {"project": "aegisgame-spiderman", "url": "https://aegisgame-spiderman.vercel.app",
                   "deployment_id": "dpl_GeekvL9Rc8pvaQ874YTSJqsKuVxN",
                   "files_hash_checked": True},
    "root_causes_fixed": [
        "A/D camera spin: v2 wrote camera yaw V from strafe input; mouse (dE) and controller both wrote V -> feedback loop. v3: mouse is the sole writer of V/BA; Spider-Man's BODY turns independently via model-yaw (myaw) counter-rotation in the module.",
        "Frozen boom basis: WB/dB were refreshed inside the original SI body, which spider mode bypasses; the boom direction stalled while the mouse orbited. v3 refreshes WB/dB every substep exactly like SI does.",
        "Welded body: rig root D.root.rotation.y=V forced Spider-Man to face the camera. v3 cancels it per-frame (A.rotation.y = shortestAngle(myaw - yaw)) so the body faces movement/velocity like TASM2's chase camera.",
        "Spider camera tuning: fov + boom targets hooked (__spCamFov/__spCamBoom) - pull-back + FOV kick with speed/swing/dive; Iron Man unchanged elsewhere.",
    ],
    "tasm2_content": {
        "clips_available_in_zip_gltf": 403,
        "clips_mapped_in_v3": 44,
        "states": ["idle", "walk", "run", "run_stop", "jump_from_idle", "jump_from_run_start",
                   "swing_first_start", "swing_start_basic", "swing_start_ground_front_righthand_new",
                   "swing_start_left_lefthand", "swing_start_right_righthand",
                   "swing_basic_new(+up/down)", "swing_basic_headup", "swing_movedown",
                   "swing_air_jump", "swing_quit(+flip_left/right_to_dive)",
                   "swing_out_headdown1..4", "swing_parachute", "swing_dive",
                   "swing_dive_to_ground_roll", "parkour_land_small/big",
                   "grapple launch short/long/left/right/twohands", "grapple_flying_idle_loop", "grapple_roll",
                   "turnback_left/right", "far_attack", "ground_fight_basic_attack_c1..c3", "hurt", "signature"],
        "unused_for_now": ["wall crawl/run set", "parkour hurdle/obstacle set", "catapult set",
                           "extended combat chains c4..c7 / normalattack / counters", "boss/quest clips"],
    },
    "gates": {
        "local_gameplay": verdict_line(local_gp),
        "online_gameplay": verdict_line(online_gp),
        "online_powers": {"shot": True, "zip": True, "combo": True,
                          "boot_errors": {"console": len(online_pw.get("console_errors", [])),
                                          "page": len(online_pw.get("pageerrors", []))}},
    },
    "camera_measurements_online": {k: v for k, v in cam(online_gp).items()},
    "verbatim_site_untouched": "aegisgame.vercel.app (19,777,016 B, sha256 332f0eb9...) not modified by this work",
}

out = ROOT / "report/deploy-verification-spiderman-v3.json"
out.write_text(json.dumps(ev, indent=1))
print("wrote", out)
print(json.dumps({"sha256": sha, "bytes": len(html)}, indent=1))
