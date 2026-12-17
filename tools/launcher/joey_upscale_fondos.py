#!/usr/bin/env python3
"""
Reescala los FONDOS de pantalla completa (por defecto los BMP de 800x600) extraídos de
Data.dat, respetando la estructura de carpetas, con Real-ESRGAN (ncnn-vulkan).

Primero extrae la carpeta j:
  py joey_extract.py Data.dat extraido --only j

Luego (prueba con 3 imágenes y comparando contra el escalado normal):
  py joey_upscale_fondos.py extraido\\j fondos_hd --exe "E:\\ruta\\realesrgan-ncnn-vulkan.exe" --limit 3 --comparar
Y para todos los fondos 800x600 (son unos 22):
  py joey_upscale_fondos.py extraido\\j fondos_hd --exe "E:\\ruta\\realesrgan-ncnn-vulkan.exe"

Opciones:
  --tam 800x600    solo reescala imágenes de ese tamaño (defecto). Otros tamaños: --tam 0x0 = todas
  --model          realesrgan-x4plus-anime (defecto) | realesrgan-x4plus
  --scale          2, 3 o 4 (defecto 4: 800x600 -> 3200x2400)
  --comparar       guarda además el escalado normal (sin IA) en la carpeta _normal

Aviso: las pantallas con texto o logos (título, menús, "statobg_*", "2p_duel#*") pueden salir
con letras deformadas por la IA. Por eso existe --comparar: mira las dos versiones y quédate
con la mejor de cada una. Este script SOLO lee los BMP ya extraídos; el juego no se modifica.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageFilter
except ImportError:
    sys.exit("Falta Pillow. Instálalo con:  py -m pip install pillow")


def parse_size(s):
    try:
        w, h = s.lower().split("x")
        return int(w), int(h)
    except ValueError:
        raise argparse.ArgumentTypeError("usa el formato ANCHOxALTO, por ejemplo 800x600")


def smooth_upscale(img, scale):
    big = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    return big.filter(ImageFilter.UnsharpMask(radius=scale * 0.6, percent=110, threshold=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada", help="carpeta raíz con .bmp (por ejemplo extraido\\j)")
    ap.add_argument("salida", help="carpeta de salida (se copia la misma estructura)")
    ap.add_argument("--exe", help="ruta a realesrgan-ncnn-vulkan.exe")
    ap.add_argument("--model", default="realesrgan-x4plus-anime")
    ap.add_argument("--scale", type=int, default=4, choices=(2, 3, 4))
    ap.add_argument("--tam", type=parse_size, default=(800, 600))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--comparar", action="store_true")
    a = ap.parse_args()

    if not a.exe or not os.path.isfile(a.exe):
        sys.exit(f"No encuentro el ejecutable de Real-ESRGAN: {a.exe}")

    todo = []
    for root, _dirs, files in os.walk(a.entrada):
        for f in sorted(files):
            if not f.lower().endswith(".bmp"):
                continue
            p = os.path.join(root, f)
            try:
                with Image.open(p) as im:
                    size = im.size
            except OSError:
                continue
            if a.tam != (0, 0) and size != a.tam:
                continue
            todo.append(os.path.relpath(p, a.entrada))
    todo.sort()
    if not todo:
        sys.exit(f"No encontré .bmp de tamaño {a.tam[0]}x{a.tam[1]} en {a.entrada}")
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(todo)} imágenes para reescalar.")

    tmp_in = tempfile.mkdtemp(prefix="joey_bg_in_")
    tmp_out = tempfile.mkdtemp(prefix="joey_bg_out_")
    try:
        origs = {}
        for i, rel in enumerate(todo):
            img = Image.open(os.path.join(a.entrada, rel)).convert("RGB")
            origs[i] = (rel, img)
            img.save(os.path.join(tmp_in, f"{i:05d}.png"))   # nombres simples para el exe
        print("Reescalando con Real-ESRGAN (puede tardar)…")
        cmd = [a.exe, "-i", tmp_in, "-o", tmp_out, "-n", a.model,
               "-s", str(a.scale), "-f", "png"]
        r = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(a.exe)), creationflags=(0x08000000 if sys.platform=="win32" else 0))
        if r.returncode != 0:
            sys.exit(f"Real-ESRGAN terminó con error (código {r.returncode}).")
        for i, (rel, img) in origs.items():
            res = os.path.join(tmp_out, f"{i:05d}.png")
            if not os.path.isfile(res):
                print("  (sin resultado para", rel, ")")
                continue
            dest = os.path.join(a.salida, os.path.splitext(rel)[0] + ".png")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(res, dest)
            if a.comparar:
                d2 = os.path.join(a.salida, "_normal", os.path.splitext(rel)[0] + ".png")
                os.makedirs(os.path.dirname(d2), exist_ok=True)
                smooth_upscale(img, a.scale).save(d2)
    finally:
        shutil.rmtree(tmp_in, ignore_errors=True)
        shutil.rmtree(tmp_out, ignore_errors=True)
    print(f"Listo. Resultado en: {os.path.abspath(a.salida)}")


if __name__ == "__main__":
    main()
