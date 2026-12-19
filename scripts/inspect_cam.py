#!/usr/bin/env python3
"""Dump targeted context windows from the mod index.html to diagnose camera/A-D issues."""
import re

P = "/home/z/my-project/AegisGame/mod-spiderman/public/index.html"
html = open(P, encoding="utf-8", errors="replace").read()
print("file bytes:", len(html))


def dump(pat, n=3, w=380, label=None):
    print("=" * 24, label or pat)
    hits = list(re.finditer(pat, html))
    print("  matches:", len(hits))
    for m in hits[:n]:
        i = m.start()
        seg = html[max(0, i - w):i + w].replace("\n", "\\n")
        print("  ...", seg, "...")
        print("-" * 12)


# original movement update body (after injected controller)
i = html.find("function SI(NA){")
print("=" * 24, "SI region @", i)
print(html[i:i + 2400].replace("\n", "\\n"))

dump(r"mousemove", 4, 460, "mousemove handlers")
dump(r"\.fov", 8, 260, "fov writes")
dump(r"function og\(", 1, 300, "og def")
dump(r"\bbD=|\bdB=", 3, 200, "dB def")
dump(r"new .lE|PerspectiveCamera", 2, 240, "camera ctor")
dump(r"lookAt\(", 5, 260, "lookAt")
dump(r"yaw", 4, 200, "yaw mentions")
