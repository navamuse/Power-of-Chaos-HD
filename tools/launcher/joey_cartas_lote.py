"""Rehace el texto de las cartas HD en lote, por grupos.
Uso (PowerShell):
  python joey_cartas_lote.py --hd cartas_hd --orig cartas_orig --out cartas_texto --grupo normal --idioma eng
Grupos: normal | efecto | magia | trampa   (--limite N para probar con pocas)
--hd   carpeta con las cartas HD (archivos como dds004.png)
--orig (opcional) carpeta con las cartas originales 200x290 (dds004.bmp) para tomar el color del nombre
"""
import argparse, json, os, sys
import joey_cartas_texto as T

ap = argparse.ArgumentParser()
ap.add_argument("--hd", required=True); ap.add_argument("--orig", default="")
ap.add_argument("--out", required=True); ap.add_argument("--grupo", required=True,
                choices=["normal", "efecto", "magia", "trampa"])
ap.add_argument("--idioma", default="eng"); ap.add_argument("--limite", type=int, default=0)
ap.add_argument("--sin-texto", action="store_true", help="deja la carta HD limpia, sin texto (para dibujarlo en el juego)")
ap.add_argument("--json", default=os.path.join(T.HERE, "cartas.json"))
a = ap.parse_args()

def en_grupo(c):
    if a.grupo == "normal": return c["clase"] == "monstruo" and not c.get("efecto")
    if a.grupo == "efecto": return c["clase"] == "monstruo" and c.get("efecto")
    return c["clase"] == {"magia": "magia", "trampa": "trampa"}[a.grupo]

vistos, hechos, falta, colores = set(), 0, [], {}
os.makedirs(a.out, exist_ok=True)
for c in json.load(open(a.json, encoding="utf-8")):
    st = c["archivo"]
    if st in vistos or not en_grupo(c): continue
    vistos.add(st)
    hd = next((os.path.join(a.hd, st + e) for e in (".png", ".jpg") if os.path.exists(os.path.join(a.hd, st + e))), None)
    if not hd: falta.append(st); continue
    bmp = os.path.join(a.orig, st + ".bmp") if a.orig else None
    if bmp and not os.path.exists(bmp): bmp = None
    c = dict(c); c["codigo"] = st[:3].upper() + "-" + st[3:]
    tipo = c.get("tipo", "")
    c["tipo_txt"] = tipo + ("/Effect" if a.grupo == "efecto" else "")
    try:
        col = T.render(hd, os.path.join(a.out, st + ".png"), c, a.idioma, bmp,
                 "monster" if a.grupo in ("normal", "efecto") else a.grupo, a.grupo == "efecto", a.sin_texto)
        colores[st] = list(col[:3])
        hechos += 1
    except Exception as e:
        print("ERROR", st, e)
    if a.limite and hechos >= a.limite: break
print("hechas:", hechos, "| sin imagen HD:", len(falta), falta[:10])

if a.sin_texto:   # color del nombre por carta, para que el juego lo dibuje igual
    f = os.path.join(a.out, "colores_nombre.json")
    old = json.load(open(f)) if os.path.exists(f) else {}
    old.update(colores); json.dump(old, open(f, "w"))

# hoja de miniaturas para revisar rapido (12 por hoja)
try:
    from PIL import Image
    fs = sorted(f for f in os.listdir(a.out) if f.endswith(".png") and f != "hoja.png")[:12]
    if fs:
        ims = [Image.open(os.path.join(a.out, f)).convert("RGB").resize((300, 435)) for f in fs]
        sh = Image.new("RGB", (300 * 6, 435 * ((len(ims) + 5) // 6)), (30, 30, 30))
        for i, im in enumerate(ims): sh.paste(im, ((i % 6) * 300, (i // 6) * 435))
        sh.save(os.path.join(a.out, "hoja.png"))
except Exception as e:
    print("sin hoja:", e)
