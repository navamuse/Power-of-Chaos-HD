"""Glosario PNG de las cartas HD: hojas con miniaturas + id (+ nombre si hay cartas.json).
Uso: py joey_glosario.py cartas_hd glosario [--json cartas.json] [--ref otra_carpeta] [--cols 10 --filas 6]
Con --ref compara cada carta con la de la otra carpeta y marca en rojo las que difieren
(o faltan) y escribe diferencias.txt."""
import argparse, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def fuente(n):
    for f in ("Inter-Bold.otf", os.path.join(os.path.dirname(os.path.abspath(__file__)), "Inter-Bold.otf"),
              "DejaVuSans-Bold.ttf", "arial.ttf"):
        try: return ImageFont.truetype(f, n)
        except Exception: pass
    return ImageFont.load_default()

def diff(a, b):
    A = Image.open(a).convert("RGB"); B = Image.open(b).convert("RGB")
    if A.size != B.size: return 255.0
    return float(np.abs(np.asarray(A, int) - np.asarray(B, int)).mean())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hd"); ap.add_argument("salida")
    ap.add_argument("--json"); ap.add_argument("--ref")
    ap.add_argument("--cols", type=int, default=10); ap.add_argument("--filas", type=int, default=6)
    ap.add_argument("--umbral", type=float, default=2.0, help="diferencia media (0-255) a partir de la cual se marca")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    nombres = {}
    if a.json and os.path.exists(a.json):
        d = json.load(open(a.json, encoding="utf-8"))
        it = d.items() if isinstance(d, dict) else enumerate(d)
        for k, v in it:
            if isinstance(v, dict):
                n = v.get("nombre", "")
                if isinstance(n, dict): n = n.get("spa") or n.get("eng") or ""
                nombres[str(v.get("archivo", k)).lower()] = n
    ids = sorted(f[:-4] for f in os.listdir(a.hd) if f.lower().endswith(".png"))
    TW, TH = 160, 232; LH = 34
    f1, f2 = fuente(15), fuente(11)
    por = a.cols * a.filas; malas = []
    for h in range(0, len(ids), por):
        lote = ids[h:h + por]
        hoja = Image.new("RGB", (a.cols * (TW + 8) + 8, a.filas * (TH + LH + 8) + 8), (24, 24, 30))
        d = ImageDraw.Draw(hoja)
        for i, cid in enumerate(lote):
            x = 8 + (i % a.cols) * (TW + 8); y = 8 + (i // a.cols) * (TH + LH + 8)
            im = Image.open(os.path.join(a.hd, cid + ".png")).convert("RGBA").resize((TW, TH), Image.LANCZOS)
            hoja.paste(im, (x, y), im)
            col = (235, 235, 235)
            if a.ref:
                r = os.path.join(a.ref, cid + ".png")
                dv = diff(os.path.join(a.hd, cid + ".png"), r) if os.path.exists(r) else 999
                if dv > a.umbral:
                    malas.append((cid, dv)); col = (255, 70, 70)
                    d.rectangle([x - 3, y - 3, x + TW + 2, y + TH + 2], outline=col, width=3)
            d.text((x, y + TH + 3), cid, fill=col, font=f1)
            d.text((x, y + TH + 19), (nombres.get(cid.lower(), ""))[:26], fill=(170, 170, 180), font=f2)
        hoja.save(os.path.join(a.salida, "glosario_%02d.png" % (h // por + 1)))
    if a.ref:
        with open(os.path.join(a.salida, "diferencias.txt"), "w", encoding="utf-8") as fh:
            for c, v in malas: fh.write("%s\t%s\n" % (c, "falta" if v == 999 else "dif %.1f" % v))
    print("hojas: %d | cartas: %d%s" % ((len(ids) + por - 1) // por, len(ids),
          (" | distintas: %d" % len(malas)) if a.ref else ""))

if __name__ == "__main__": main()
