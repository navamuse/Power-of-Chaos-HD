#!/usr/bin/env python3
"""Lista las imagenes del juego que aun no tienen version HD.
Uso:  py joey_hd_faltantes.py "E:\\Joey The Passion\\Data.dat" "E:\\Joey The Passion\\interfaz_hd" "E:\\Joey The Passion\\cartas_hd"
Compara el indice de Data.dat con los PNG de interfaz_hd (j\\, cursor\\, mini\\) y cartas_hd (card\\). Solo lee; escribe
hd_faltantes.txt junto al script y un resumen por carpeta. Necesita joey_extract.py en la misma carpeta."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from joey_extract import read_index
if len(sys.argv) < 3:
    sys.exit(__doc__)
dat, ui = sys.argv[1], sys.argv[2]
cards = sys.argv[3] if len(sys.argv) > 3 else None
with open(dat, "rb") as f:
    ents = read_index(f)
def tiene(root, rel):
    return os.path.isfile(os.path.join(root, rel.replace("\\", os.sep).rsplit(".", 1)[0] + ".png"))
falta = collections.defaultdict(list); total = collections.Counter(); lista = []
for name, *_ in ents:
    n = name.lower()
    if n.endswith((".txt", ".ydc", ".bin")) or n.startswith("bin#"):
        continue
    top = n.split("\\")[0]
    if top in ("j", "cursor", "mini"):
        root = ui
    elif top == "card" and cards:
        root = cards
        # cartas_hd usa otro nombre (p. ej. lob074.png): solo se cuenta por nombre de archivo
        base = n.split("\\")[-1].rsplit(".", 1)[0]
        ok = os.path.isfile(os.path.join(cards, base + ".png"))
        d = "card"; total[d] += 1
        if not ok: falta[d].append(name); lista.append(name)
        continue
    else:
        continue
    d = "\\".join(n.split("\\")[:3]) if n.startswith("j\\duel") else ("\\".join(n.split("\\")[:2]) if top == "j" else top)
    total[d] += 1
    if not tiene(root, name):
        falta[d].append(name); lista.append(name)
print("%-26s %6s %6s" % ("carpeta", "total", "faltan"))
for d in sorted(total):
    print("%-26s %6d %6d" % (d, total[d], len(falta[d])))
print("TOTAL", sum(total.values()), "faltan", len(lista))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hd_faltantes.txt")
open(out, "w", encoding="utf8").write("\n".join(lista))
print("lista completa en", out, "(sirve con joey_upscale_ui.py --lista)")
