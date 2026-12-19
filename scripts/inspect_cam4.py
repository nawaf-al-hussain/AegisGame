#!/usr/bin/env python3
"""Fourth pass: per-frame camera boom update for the player camera Q."""
import re

P = "/home/z/my-project/AegisGame/mod-spiderman/public/index.html"
html = open(P, encoding="utf-8", errors="replace").read()


def dump(pat, n=8, w=300, label=None, skip=0):
    print("=" * 24, label or pat)
    hits = list(re.finditer(pat, html))
    print("  matches:", len(hits))
    for m in hits[skip:skip + n]:
        i = m.start()
        print("  ...", html[max(0, i - w):i + w].replace("\n", "\\n"), "...")
        print("-" * 12)


dump(r"Q\.position", 10, 260, "Q.position uses")
dump(r"Q\.lookAt", 4, 320, "Q.lookAt")
dump(r"kB=", 8, 170, "kB writes")
dump(r"YQ", 6, 170, "YQ uses")
