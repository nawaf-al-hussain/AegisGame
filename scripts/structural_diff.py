#!/usr/bin/env python3
"""Structural diff: enumerate injected regions between upstream AEGIS.html and mod index.html.
Both share a common prefix/suffix; injections create offsets. Walk both byte streams
aligning on shared 64-byte anchors to list insertions."""
import sys

UP = "/home/z/my-project/AegisGame/upstream-dist/index.html"
MOD = "/home/z/my-project/AegisGame/mod-spiderman/public/index.html"

up = open(UP, "rb").read()
mod = open(MOD, "rb").read()
print(f"upstream {len(up)}  mod {len(mod)}  delta {len(mod)-len(up)}")

# common prefix / suffix
p = 0
lim = min(len(up), len(mod))
while p < lim and up[p] == mod[p]:
    p += 1
s = 0
while s < lim - p and up[len(up)-1-s] == mod[len(mod)-1-s]:
    s += 1
print(f"common prefix {p}  common suffix {s}")
print("UP  middle:", up[p:len(up)-s][:120])
print("MOD middle start:", mod[p:len(mod)-s][:120])
print("MOD middle end:", mod[p:len(mod)-s][-120:])
print("mod middle length:", len(mod)-p-s)
