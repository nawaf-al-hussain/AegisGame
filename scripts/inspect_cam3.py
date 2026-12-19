#!/usr/bin/env python3
"""Third pass: locate the real third-person camera update and fov writes in game code."""
import re

P = "/home/z/my-project/AegisGame/mod-spiderman/public/index.html"
html = open(P, encoding="utf-8", errors="replace").read()


def dump(pat, n=6, w=300, label=None, skip=0):
    print("=" * 24, label or pat)
    hits = list(re.finditer(pat, html))
    print("  matches:", len(hits))
    for m in hits[skip:skip + n]:
        i = m.start()
        print("  ...", html[max(0, i - w):i + w].replace("\n", "\\n"), "...")
        print("-" * 12)


dump(r"new eC\(", 3, 300, "camera instantiation")
all_fov = list(re.finditer(r"\.fov", html))
print("=" * 24, "ALL .fov matches")
game_fov = []
for m in all_fov:
    seg = html[m.start() - 90:m.end() + 90]
    # game code fov writes: exclude library markers
    if "PerspectiveCamera" in seg or "filmGauge" in seg or "zoom" in seg:
        continue
    game_fov.append(m)
print("  game-ish:", len(game_fov))
for m in game_fov[:10]:
    print("  ...", html[max(0, m.start() - 220):m.end() + 220].replace("\n", "\\n"), "...")
    print("-" * 12)

dump(r"og\(V,BA\)", 6, 300, "og(V,BA) uses")
dump(r"position\.copy\(T\)", 6, 300, "position.copy(T)")
dump(r"camera", 8, 120, "camera mentions (game code)", skip=0)
