#!/usr/bin/env python3
"""Trim spiderman-animations.gltf/.bin down to the clips the v4 module uses.

Keeps: scene, nodes, meshes, materials, textures, images, skins.
Drops: every animation whose name is not in the module's CL map; then rebuilds
the accessor / bufferView / sampler tables so the .bin only holds byte ranges
the kept accessors reference. Output: spiderman-animations-trim.gltf/.bin
"""
import json, pathlib, struct, sys

SRC = pathlib.Path("/home/z/my-project/AegisGame/mod-spiderman/public/spiderman")
MOD = pathlib.Path("/home/z/my-project/AegisGame/scripts/spider_module_v4.js")

gltf = json.loads((SRC / "spiderman-animations.gltf").read_text())
bin_data = bytearray((SRC / "spiderman-animations.bin").read_bytes())

# extract clip names from the module's CL map
import re
mod_src = MOD.read_text()
start = mod_src.index("var CL={")
end = mod_src.index("};", start)
seg = mod_src[start:end]
names = {m.group(2) for m in re.finditer(r'(\w+):"([\w\d_]+)"', seg)}
print("module clip names:", len(names))

anim_by_name = {a["name"]: a for a in gltf.get("animations", [])}
missing = [n for n in names if n not in anim_by_name]
print("missing clips:", missing)
kept_anims = [anim_by_name[n] for n in sorted(names & set(anim_by_name))]

# --- collect referenced accessors from kept animations + mesh/skin ---------
used_acc = set()

def use_acc(idx):
    if idx is not None:
        used_acc.add(idx)

for a in kept_anims:
    for s in a["samplers"]:
        use_acc(s["input"]); use_acc(s["output"])

for mesh in gltf.get("meshes", []):
    for prim in mesh.get("primitives", []):
        for attr in prim.get("attributes", {}).values():
            use_acc(attr)
        use_acc(prim.get("indices"))
for skin in gltf.get("skins", []):
    use_acc(skin.get("inverseBindMatrices"))

print("accessors used:", len(used_acc), "of", len(gltf.get("accessors", [])))

# rebuild bufferViews: keep those referenced by used accessors, re-slice bytes
used_bv = set()
for ai in used_acc:
    used_bv.add(gltf["accessors"][ai]["bufferView"])

new_bin = bytearray()
bv_map = {}
for bvi in sorted(used_bv):
    bv = gltf["bufferViews"][bvi]
    off = bv.get("byteOffset", 0)
    ln = bv["byteLength"]
    chunk = bytes(bin_data[off:off + ln])
    # align 4
    while len(new_bin) % 4:
        new_bin.append(0)
    bv_map[bvi] = {"buffer": 0, "byteOffset": len(new_bin), "byteLength": ln}
    if bv.get("byteStride"): bv_map[bvi]["byteStride"] = bv["byteStride"]
    if bv.get("target"): bv_map[bvi]["target"] = bv["target"]
    new_bin += chunk

acc_map = {}
new_accs = []
for ai in sorted(used_acc):
    a = dict(gltf["accessors"][ai])
    a["bufferView"] = bv_map[a["bufferView"]]
    a.pop("sparse", None)
    acc_map[ai] = len(new_accs)
    new_accs.append(a)

# remap accessors in kept animations
for a in kept_anims:
    for s in a["samplers"]:
        if s["input"] is not None: s["input"] = acc_map[s["input"]]
        if s["output"] is not None: s["output"] = acc_map[s["output"]]
for mesh in gltf.get("meshes", []):
    for prim in mesh.get("primitives", []):
        for k, v in list(prim.get("attributes", {}).items()):
            prim["attributes"][k] = acc_map[v]
        if prim.get("indices") is not None:
            prim["indices"] = acc_map[prim["indices"]]
for skin in gltf.get("skins", []):
    if skin.get("inverseBindMatrices") is not None:
        skin["inverseBindMatrices"] = acc_map[skin["inverseBindMatrices"]]

out = dict(gltf)
out["animations"] = kept_anims
out["accessors"] = new_accs
out["bufferViews"] = [bv_map[i] for i in sorted(used_bv)]
out["buffers"] = [{"byteLength": len(new_bin)}]

(SRC / "spiderman-animations-trim.bin").write_bytes(bytes(new_bin))
(SRC / "spiderman-animations-trim.gltf").write_text(json.dumps(out, separators=(",", ":")))
print(f"bin: {len(bin_data)} -> {len(new_bin)} bytes")
print(f"gltf json: {(SRC/'spiderman-animations.gltf').stat().st_size} -> {(SRC/'spiderman-animations-trim.gltf').stat().st_size}")
print(f"animations: {len(gltf.get('animations', []))} -> {len(kept_anims)}")
