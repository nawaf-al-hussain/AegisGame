#!/usr/bin/env python3
"""Task B final mile (v6.7 P9): bake the 6 graph-referenced clips that the
spiderman_anim.bdae decode proved ABSENT from the player bank (they live as
cross-bank borrowings in enemy_russians_rocketlauncher_01 / boss_electro /
eddiebrock banks - research/asm2_bdae_final_resolution.json) into the mod's
animation bank as REAL curve-driven glTF animations.

Each baked clip:
  - carries the dossier clip name verbatim (combat_idle_loop, ...) so the
    module's CL binding finds it in the bank (oM.findByName);
  - is built from AUTHENTIC player-bank source curves (same 61-bone rig,
    183 channels: 61 translation + 61 rotation + 61 scale), not procedural
    approximations;
  - uses the DECODED owning-bank clip-table window as its duration and the
    DECODED nkeys rule n = round(dur_ms * 0.03) + 1 (validated across the
    403-clip bank by scripts/asm2_model_test.py);
  - is baked with LINEAR samplers at exactly n keys (loops wrap their source
    so the last key equals the first).

Sources (all verified present in the 403-clip bank):
  combat_idle_loop       <- ground_fight_idle          (combat stance idle curve, loop)
  combat_run_loop        <- ground_fight_run           (combat run curve, loop)
  combat_float_idle_loop <- grapple_flying_idle_loop   (airborne float idle curve, loop)
  combat_hurt_liedown    <- hurt [0..35%] -> struggle_loop (impact reaction -> lying struggle)
  interaction_carriedup  <- swing_first_start [rise] -> grapple_flying_idle_loop (carried hang)
  interaction_talk       <- idle loop body + turnback_left curve on Head/Neck/Spine2 rotations

Writes: mod-spiderman/public/spiderman/spiderman-animations.{gltf,bin}
        (AegisGame deploy tree + /home/z/my-project/mod-spiderman unittest mirror)
        report/crossbank-bake.json
"""
import json, math, pathlib, shutil, struct, sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
GLTF = ROOT / "mod-spiderman/public/spiderman/spiderman-animations.gltf"
BIN = ROOT / "mod-spiderman/public/spiderman/spiderman-animations.bin"
MIRROR = pathlib.Path("/home/z/my-project/mod-spiderman/public/spiderman")
REPORT = ROOT / "report/crossbank-bake.json"

NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

# dossier clip name -> (dur_ms, [(source_clip, src_t0_frac, src_t1_frac, role), ...])
# role: "loop" wraps the source across [t0,t1); "hold" pins at src end; "once" plays [t0,t1]
PLAN = {
    "combat_idle_loop":       (1000, [("ground_fight_idle", 0.0, 1.0, "loop")]),
    "combat_run_loop":        (533,  [("ground_fight_run", 0.0, 1.0, "loop")]),
    "combat_float_idle_loop": (2000, [("grapple_flying_idle_loop", 0.0, 1.0, "loop")]),
    "combat_hurt_liedown":    (1067, [("hurt", 0.0, 0.35, "once"),
                                    ("struggle_loop", 0.0, 1.0, "loop")]),
    "interaction_carriedup":  (2000, [("swing_first_start", 0.0, 1.0, "once"),
                                      ("grapple_flying_idle_loop", 0.0, 1.0, "loop")]),
    "interaction_talk":       (3167, [("idle", 0.0, 1.0, "loop")]),
}
TALK_HEAD_BONES = {"Bip001_Head", "Bip001_Neck", "Bip001_Spine2"}
TALK_HEAD_SOURCE = "turnback_left"
# blend seams: fraction of the timeline where phase B starts / ramp width
SEAMS = {
    "combat_hurt_liedown":   (0.33, 0.30),
    "interaction_carriedup": (0.35, 0.25),
}


def read_acc(g, bindata, gidx):
    acc = g["accessors"][gidx]
    bv = g["bufferViews"][acc["bufferView"]]
    n = NC[acc["type"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or 4 * n
    out = []
    for i in range(acc["count"]):
        vals = struct.unpack_from("<" + "f" * n, bindata, off + i * stride)
        out.append(list(vals))
    return out


def load_sources(g, bindata, wanted):
    """clip name -> {dur, tracks: {trackName: (times[], out[][])}} + track-name set."""
    src = {}
    for a in g["animations"]:
        nm = a.get("name", "")
        if nm not in wanted:
            continue
        tracks = {}
        dur = 0.0
        for ch in a["channels"]:
            smp = a["samplers"][ch["sampler"]]
            times = [t[0] for t in read_acc(g, bindata, smp["input"])]
            outs = read_acc(g, bindata, smp["output"])
            dur = max(dur, times[-1] if times else 0.0)
            tgt = ch["target"]
            node_name = g["nodes"][tgt["node"]].get("name", "")
            tracks[f"{node_name}.{tgt['path']}"] = (times, outs)
        src[nm] = {"dur": dur, "tracks": tracks}
    return src


def sample_track(times, outs, t):
    """nearest-key sample like the module pose(); source curves are dense enough."""
    lo, hi = 0, len(times) - 1
    if t <= times[0]:
        return outs[0]
    if t >= times[hi]:
        return outs[hi]
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid
    return outs[lo] if abs(times[lo] - t) <= abs(times[hi] - t) else outs[hi]


def qlerp(a, b, f):
    d = sum(x * y for x, y in zip(a, b))
    s = -1.0 if d < 0 else 1.0
    return [a[i] + s * (b[i] - a[i]) * f for i in range(4)]


def lerp(a, b, f):
    return [a[i] + (b[i] - a[i]) * f for i in range(len(a))]


def main():
    g = json.loads(GLTF.read_text())
    bindata = bytearray(BIN.read_bytes())
    print(f"input bank: {len(g['animations'])} clips, bin {len(bindata)} B")

    wanted = set()
    for _, phases_l in PLAN.values():
        wanted.update(p[0] for p in phases_l)
    wanted.add(TALK_HEAD_SOURCE)
    src = load_sources(g, bindata, wanted)
    missing = [w for w in wanted if w not in src]
    if missing:
        sys.exit(f"FATAL: source clips missing from bank: {missing}")
    for k, v in sorted(src.items()):
        print(f"  source {k}: dur {v['dur']*1000:.0f} ms, {len(v['tracks'])} tracks")
    ref_tracks = set(src["ground_fight_idle"]["tracks"])
    for k, v in src.items():
        if set(v["tracks"]) != ref_tracks:
            print(f"  warn: {k} track set differs ({len(v['tracks'])} vs {len(ref_tracks)})")

    buf = g["buffers"][0]
    views, accs, anims = g["bufferViews"], g["accessors"], g["animations"]
    report = {"bank": "spiderman-animations.gltf", "baked": [], "rule": "n = round(dur_ms*0.03)+1"}

    def push_view(data: bytes) -> int:
        while len(bindata) % 4:
            bindata.append(0)
        off = len(bindata)
        bindata.extend(data)
        views.append({"buffer": 0, "byteOffset": off, "byteLength": len(data)})
        return len(views) - 1

    def push_acc(view_idx, count, ctype):
        accs.append({"bufferView": view_idx, "byteOffset": 0,
                     "componentType": 5126, "count": count, "type": ctype})
        return len(accs) - 1

    for clip_name, (dur_ms, phases) in PLAN.items():
        nkeys = int(round(dur_ms * 0.03)) + 1
        dur_s = dur_ms / 1000.0
        times_t = [dur_s * i / (nkeys - 1) for i in range(nkeys)]

        # per-phase source window mapping
        def src_t(phase, u_t):
            name, f0, f1, role = phase
            sd = src[name]["dur"]
            span = (f1 - f0) * sd
            if role == "once":
                return f0 * sd + min(1.0, u_t) * span
            if role == "hold":
                return f1 * sd if u_t >= 1.0 else f0 * sd + u_t * span
            return (f0 * sd + u_t * span) % sd  # loop

        seam, ramp = SEAMS.get(clip_name, (1.0, 0.0))
        out_tracks = {}

        for tname in sorted(ref_tracks):
            path = tname.rsplit(".", 1)[1]
            nc = 4 if path == "rotation" else 3
            vals = []
            for i, t in enumerate(times_t):
                u = t / dur_s
                if len(phases) == 1 or u < seam:
                    ph = phases[0]
                    name, f0, f1, role = ph
                    # talk: head tracks come from the real head-turn curve
                    if clip_name == "interaction_talk" and path == "rotation":
                        bn = tname.rsplit(".", 1)[0]
                        if bn in TALK_HEAD_BONES:
                            name = TALK_HEAD_SOURCE
                    tt, oo = src[name]["tracks"][tname]
                    vals.append(sample_track(tt, oo, src_t(ph, u)))
                else:
                    a_name, a0, a1, a_role = phases[0]
                    b_name, b0, b1, b_role = phases[1]
                    # freeze A at its end pose, ramp into B over the seam window
                    ta, ob = src[a_name]["tracks"][tname], src[b_name]["tracks"][tname]
                    va = sample_track(ta[0], ta[1], src_t(phases[0], 1.0))
                    vb = sample_track(ob[0], ob[1], src_t(phases[1], (u - seam) / max(1e-6, 1 - seam)))
                    f = min(1.0, max(0.0, (u - seam) / max(1e-6, ramp)))
                    vals.append(qlerp(va, vb, f) if nc == 4 else lerp(va, vb, f))

            # bake view: times shared per track via one accessor each (parity with bank format)
            tdata = struct.pack("<" + "f" * nkeys, *times_t)
            odata = b"".join(struct.pack("<" + "f" * nc, *v) for v in vals)
            ti = push_acc(push_view(tdata), nkeys, "SCALAR")
            oi = push_acc(push_view(odata), nkeys, "VEC4" if nc == 4 else "VEC3")
            out_tracks[tname] = (ti, oi)

        channels, samplers = [], []
        node_idx = {}
        for i, nd in enumerate(g["nodes"]):
            if nd.get("name"):
                node_idx[nd["name"]] = i
        for tname, (ti, oi) in sorted(out_tracks.items()):
            bone, path = tname.rsplit(".", 1)
            ni = node_idx.get(bone)
            if ni is None:
                continue
            samplers.append({"input": ti, "output": oi, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1,
                             "target": {"node": ni, "path": path}})
        anims.append({"name": clip_name, "samplers": samplers, "channels": channels})
        report["baked"].append({
            "clip": clip_name, "dur_ms": dur_ms, "nkeys": nkeys,
            "tracks": len(out_tracks),
            "sources": [f"{p[0]}[{p[1]}..{p[2]}:{p[3]}]" for p in phases],
            "seam": seam if seam < 1.0 else None,
        })
        print(f"  baked {clip_name}: {dur_ms} ms, {nkeys} keys, {len(out_tracks)} tracks")

    buf["byteLength"] = len(bindata)
    GLTF.write_text(json.dumps(g, separators=(",", ":")))
    BIN.write_bytes(bindata)
    REPORT.write_text(json.dumps(report, indent=1))
    print(f"output bank: {len(anims)} clips, bin {len(bindata)} B")

    # mirror to the unittest path
    MIRROR.mkdir(parents=True, exist_ok=True)
    shutil.copy(GLTF, MIRROR / GLTF.name)
    shutil.copy(BIN, MIRROR / BIN.name)
    print(f"mirrored to {MIRROR}")

    # self-validate: reparse and assert
    g2 = json.loads(GLTF.read_text())
    b2 = BIN.read_bytes()
    assert len(g2["animations"]) == len(anims), "animation count mismatch"
    assert g2["buffers"][0]["byteLength"] == len(b2)
    names = {a["name"] for a in g2["animations"]}
    for clip_name, (dur_ms, _) in PLAN.items():
        assert clip_name in names, f"{clip_name} not in bank"
        a = next(x for x in g2["animations"] if x["name"] == clip_name)
        dmax = 0.0
        for smp in a["samplers"]:
            acc = g2["accessors"][smp["input"]]
            bv = g2["bufferViews"][acc["bufferView"]]
            (t,) = struct.unpack_from("<f", b2, bv["byteOffset"] + 4 * (acc["count"] - 1))
            dmax = max(dmax, t)
        want = dur_ms / 1000.0
        assert abs(dmax - want) < 1e-4, f"{clip_name} dur {dmax} != {want}"
        assert len(a["channels"]) == 183, f"{clip_name} channels {len(a['channels'])}"
    print("self-validate OK: 409 clips, 6 baked with decoded durations + 183 channels each")


if __name__ == "__main__":
    main()
