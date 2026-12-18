"""Revisa cada grafico HD contra su original: proporcion, contenido y transparencia."""
import json, sys, os, numpy as np
from PIL import Image
BASE = "/home/claude/PoC Data/resources/joey"
HD = "/mnt/user-data/uploads/Joey The Passion/interfaz_hd/j"
names = json.load(open(sys.argv[1]))
out = []
for n in names:
    b = os.path.join(BASE, n); h = os.path.join(HD, n)
    if not os.path.exists(h): continue
    if not os.path.exists(b):
        out.append((n, "SIN_ORIGINAL", 0)); continue
    bi = Image.open(b).convert("RGBA"); hi = Image.open(h).convert("RGBA")
    bw, bh = bi.size; hw, hh = hi.size
    ar = abs((hw / hw if False else hw / bw) - hh / bh) / max(hw / bw, hh / bh)
    small = hi.resize((bw, bh), Image.BOX)
    B = np.asarray(bi).astype(np.float32); S = np.asarray(small).astype(np.float32)
    m = B[..., 3] > 128
    if m.sum() < 4:
        out.append((n, "OK_VACIO", 0)); continue
    d = np.abs(B[..., :3] - S[..., :3]).mean(axis=2)[m]
    mad = float(d.mean())
    # ¿mejora si se corre 1-2 px? (desalineado)
    best = mad
    for dx in (-2, -1, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            Sh = np.roll(np.roll(S, dy, 0), dx, 1)
            best = min(best, float(np.abs(B[..., :3] - Sh[..., :3]).mean(axis=2)[m].mean()))
    # verde que quedaria visible tras aplicar la mascara del original
    g = S[..., 1]; r = S[..., 0]; bl = S[..., 2]
    bg = (B[...,1] >= 170) & (B[...,1] - np.maximum(B[...,0], B[...,2]) > 110)
    green = int(((g >= 230) & (r < 70) & (bl < 70) & (B[..., 3] == 255) & ~bg).sum())
    estado = "OK"
    if ar > 0.03: estado = "PROPORCION"
    elif mad > 40: estado = "CONTENIDO"
    elif best < mad * 0.7 and mad > 12: estado = "CORRIDO"
    elif green > max(3, m.sum() * 0.01): estado = "VERDE"
    out.append((n, estado, round(mad, 1), round(ar, 3), green, f"{bw}x{bh}->{hw}x{hh}"))
json.dump(out, open(sys.argv[2], "w"))
from collections import Counter
print(Counter(o[1] for o in out))
for o in out:
    if not o[1].startswith("OK"): print(o)
