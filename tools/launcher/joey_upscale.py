#!/usr/bin/env python3
"""
Reescala las cartas extraídas de Data.dat a alta resolución, SIN deformar el texto.

Problema: Real-ESRGAN mejora muy bien las ilustraciones, pero inventa letras en el
texto pequeño. Solución (modo "híbrido"):
  * IA (Real-ESRGAN) en toda la carta: ilustración, marco, nombre, estrellas, ATK/DEF.
  * La DESCRIPCIÓN (y el código y el copyright, que también se deforman) se escalan
    con un escalado normal (Lanczos + un poco de nitidez): más suave pero fiel.
Las dos versiones se mezclan con un borde difuminado para que no se note el corte.
Con --zonas todo, TODO el texto (también nombre y ATK/DEF) usa el escalado normal.

Requisitos (Windows):
  py -m pip install pillow
  realesrgan-ncnn-vulkan (zip "windows" de la release v0.2.5.0 de Real-ESRGAN)

Uso:
  py joey_upscale.py cartas\\card cartas_hd --exe "E:\\ruta\\realesrgan-ncnn-vulkan.exe" --limit 5
  py joey_upscale.py cartas\\card cartas_hd --exe "E:\\ruta\\realesrgan-ncnn-vulkan.exe"

Opciones:
  --model  realesrgan-x4plus-anime (defecto) | realesrgan-x4plus
  --scale  2, 3 o 4 (defecto 4: 200x290 -> 800x1160)
  --zonas  minimo (defecto): descripción, código y copyright sin IA
           todo: también nombre y ATK/DEF sin IA
  --sin-ia usa solo escalado normal (no necesita Real-ESRGAN; solo para comparar)
  --guardar-ia  guarda además la versión 100% IA en la subcarpeta _solo_ia
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    sys.exit("Falta Pillow. Instálalo con:  py -m pip install pillow")

CARD_SIZE = (200, 290)

# Zonas de texto en coordenadas de la carta original 200x290: (x0, y0, x1, y1).
# Medidas sobre las cartas reales (todas comparten la misma plantilla).
RECT_ID = (140, 208, 186, 221)          # código de la carta (p. ej. DDS-004)
RECT_COPYRIGHT = (108, 277, 190, 290)   # © KAZUKI TAKAHASHI
RECT_DESC_MONSTER = (14, 217, 188, 266) # descripción (sobre la línea de ATK/DEF)
RECT_DESC_SPELL = (14, 217, 188, 277)   # magias/trampas: sin ATK/DEF, caja completa
RECTS_EXTRA_ALL = [
    (14, 12, 186, 58),                  # nombre + atributo + estrellas / [Spell Card]
    (14, 266, 188, 277),                # línea ATK/DEF
]
TEXT_RECTS_BACK = [
    (4, 2, 70, 24),        # logo KONAMI
    (125, 245, 198, 288),  # logo Yu-Gi-Oh!
]


def lum(p):
    return 0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2]


def is_monster(orig):
    """Los monstruos tienen una línea oscura sobre ATK/DEF; magias y trampas no."""
    def row(y):
        return sum(lum(orig.getpixel((x, y))) for x in range(24, 176)) / 152
    ref = sum(row(y) for y in range(252, 256)) / 4
    low = min(row(y) for y in range(260, 271))
    return (ref - low) > 25


def text_rects(stem, orig=None, zonas="minimo"):
    if stem.lower() == "card_ura":
        return TEXT_RECTS_BACK
    monster = True if orig is None else is_monster(orig)
    rects = [RECT_ID, RECT_COPYRIGHT, RECT_DESC_MONSTER if monster else RECT_DESC_SPELL]
    if zonas == "todo":
        rects += RECTS_EXTRA_ALL
    return rects


def smooth_upscale(img, scale):
    big = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    return big.filter(ImageFilter.UnsharpMask(radius=scale * 0.6, percent=110, threshold=2))


def build_mask(size, rects, scale, feather):
    """Máscara L: 255 = usar IA, 0 = usar escalado normal (texto)."""
    m = Image.new("L", size, 255)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in rects:
        d.rectangle([x0 * scale, y0 * scale, x1 * scale - 1, y1 * scale - 1], fill=0)
    return m.filter(ImageFilter.GaussianBlur(feather))


def composite(orig, ai, stem, scale, zonas="minimo"):
    target = (orig.width * scale, orig.height * scale)
    if ai.size != target:
        ai = ai.resize(target, Image.LANCZOS)
    smooth = smooth_upscale(orig, scale)
    mask = build_mask(target, text_rects(stem, orig, zonas), scale, feather=scale * 0.75)
    return Image.composite(ai, smooth, mask)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada", help="carpeta con los .bmp (por ejemplo cartas\\card)")
    ap.add_argument("salida", help="carpeta donde quedarán los .png finales")
    ap.add_argument("--exe", help="ruta a realesrgan-ncnn-vulkan.exe")
    ap.add_argument("--model", default="realesrgan-x4plus-anime")
    ap.add_argument("--motor", choices=("esrgan", "cugan"), default="esrgan", help="cugan: Real-CUGAN conservador")
    ap.add_argument("--scale", type=int, default=4, choices=(2, 3, 4))
    ap.add_argument("--limit", type=int, default=0, help="procesar solo las primeras N imágenes")
    ap.add_argument("--zonas", choices=("minimo", "todo"), default="minimo",
                    help="minimo: solo descripción/código/copyright sin IA (defecto); "
                         "todo: todo el texto sin IA")
    ap.add_argument("--sin-ia", action="store_true")
    ap.add_argument("--guardar-ia", action="store_true")
    ap.add_argument("--saltar", action="store_true", help="no rehace las que ya tienen un PNG valido en la salida (reparar)")
    a = ap.parse_args()

    if not a.sin_ia and (not a.exe or not os.path.isfile(a.exe)):
        sys.exit(f"No encuentro el ejecutable de Real-ESRGAN: {a.exe}")
    bmps = sorted(f for f in os.listdir(a.entrada) if f.lower().endswith(".bmp"))
    if not bmps:
        sys.exit(f"No hay .bmp en {a.entrada}")
    if a.limit:
        bmps = bmps[: a.limit]
    os.makedirs(a.salida, exist_ok=True)
    if a.saltar:
        def _valido(n):
            f = os.path.join(a.salida, os.path.splitext(n)[0] + ".png")
            try:
                with Image.open(f) as im:
                    im.verify()
                return True
            except Exception:
                return False
        bmps = [n for n in bmps if not _valido(n)]
        if not bmps:
            print("Todas las cartas ya estan hechas.")
            return

    tmp_in = tempfile.mkdtemp(prefix="joey_png_")
    tmp_ai = tempfile.mkdtemp(prefix="joey_ai_")
    try:
        origs = {}
        print(f"Leyendo {len(bmps)} BMP…")
        for name in bmps:
            stem = os.path.splitext(name)[0]
            img = Image.open(os.path.join(a.entrada, name)).convert("RGB")
            origs[stem] = img
            img.save(os.path.join(tmp_in, stem + ".png"))

        if not a.sin_ia:
            print("Reescalando con Real-ESRGAN (puede tardar)…")
            cmd = ([a.exe, "-i", tmp_in, "-o", tmp_ai, "-n", "-1", "-s", str(a.scale), "-m", "models-se", "-f", "png"]
                   if a.motor == "cugan" else
                   [a.exe, "-i", tmp_in, "-o", tmp_ai, "-n", a.model, "-s", str(a.scale), "-f", "png"])
            r = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(a.exe)), creationflags=(0x08000000 if sys.platform=="win32" else 0))
            if r.returncode != 0:
                sys.exit(f"Real-ESRGAN terminó con error (código {r.returncode}).")

        print("Combinando IA + escalado normal en las zonas de texto…")
        if a.guardar_ia:
            os.makedirs(os.path.join(a.salida, "_solo_ia"), exist_ok=True)
        for stem, orig in origs.items():
            if a.sin_ia:
                out = smooth_upscale(orig, a.scale)
            else:
                ai_path = os.path.join(tmp_ai, stem + ".png")
                if not os.path.isfile(ai_path):
                    print("  (sin resultado de IA para", stem, ")")
                    continue
                ai = Image.open(ai_path).convert("RGB")
                if a.guardar_ia:
                    ai.save(os.path.join(a.salida, "_solo_ia", stem + ".png"))
                if orig.size == CARD_SIZE:
                    out = composite(orig, ai, stem, a.scale, a.zonas)
                else:  # imágenes que no son cartas: solo IA
                    out = ai
            out.save(os.path.join(a.salida, stem + ".png"))
    finally:
        shutil.rmtree(tmp_in, ignore_errors=True)
        shutil.rmtree(tmp_ai, ignore_errors=True)
    print(f"Listo. Resultado en: {os.path.abspath(a.salida)}")


if __name__ == "__main__":
    main()
