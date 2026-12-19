#!/usr/bin/env python3
"""Second inspection pass: camera follow math, spider rig placement, model yaw."""
import re

P = "/home/z/my-project/AegisGame/mod-spiderman/public/index.html"
html = open(P, encoding="utf-8", errors="replace").read()


def dump(pat, n=4, w=340, label=None, skip=0):
    print("=" * 24, label or pat)
    hits = list(re.finditer(pat, html))
    print("  matches:", len(hits))
    for m in hits[skip:skip + n]:
        i = m.start()
        print("  ...", html[max(0, i - w):i + w].replace("\n", "\\n"), "...")
        print("-" * 12)


dump(r"cos\(BA\)", 4, 340, "cos(BA) camera orbit")
dump(r"sin\(BA\)", 4, 340, "sin(BA)")
dump(r"SpiderMan", 3, 380, "spider container refs")
dump(r"y3\(", 3, 300, "module call site")
dump(r"rotation\.y=", 8, 170, "rotation.y writes")
dump(r"__spStep|__spActive|__spState", 6, 200, "spider hooks")
dump(r"\.rotation\.y\)", 4, 260, "rotation.y reads")
