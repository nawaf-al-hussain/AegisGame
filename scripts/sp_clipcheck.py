#!/usr/bin/env python3
"""Clip-name integrity: every clip name the v4 controller can request must
exist in spiderman-animations.gltf. Missing names = silently broken tiers."""
import json, re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
g = json.load(open(ROOT / "mod-spiderman/public/spiderman/spiderman-animations.gltf"))
names = {a["name"] for a in g["animations"]}
print(f"gltf animations: {len(names)}")

ctrl = (ROOT / "scripts/spider_controller_v4.js").read_text()
mod = (ROOT / "scripts/spider_module_v4.js").read_text()
src = ctrl + mod

# clip names appear as quoted strings passed to play/ov/tsFor-ish call sites;
# collect ALL snake_case quoted strings that look like TASM2 clip names
cands = set(re.findall(r'"([a-z][a-z0-9]*(?:_[a-z0-9]+){1,6})"', src))
# filter to plausible clip names: must contain a known TASM2 prefix family
fam = ("attack", "grapple", "swing", "dive", "land", "jump", "idle", "walk", "run",
       "sprint", "wall", "crawl", "mantle", "vault", "hurdle", "turn", "dodge",
       "counter", "finisher", "ult", "throw", "fall", "air", " zip", "crouch",
       "land", "ground", "perch", "hang", "zip", "punch", "kick", "flip", "roll")
clips = sorted(n for n in cands if any(f in n for f in fam))
missing = [c for c in clips if c not in names]
print(f"clip-like names referenced in controller+module: {len(clips)}")
print(f"MISSING from gltf: {len(missing)}")
for m in missing: print("   MISSING:", m)
# also the animMachine state names map to base clips; check the module's CL bank
bank = re.search(r'CL\s*=\s*[\[{]([\s\S]{0,4000}?)[\]}]', mod)
if bank:
    bnames = set(re.findall(r'"([a-z0-9_]+)"', bank.group(1)))
    bmiss = [b for b in sorted(bnames) if b not in names]
    print(f"CL bank names: {len(bnames)}  missing: {len(bmiss)}")
    for m in bmiss: print("   BANK MISSING:", m)
sys.exit(1 if missing else 0)
