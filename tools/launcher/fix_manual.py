#!/usr/bin/env python3
"""Correcciones que antes se hacian a mano en interfaz_hd, ahora desde el Data.dat original: la IA estropea estas
imagenes (cruces convertidas en manchas, halo verde, rayas), asi que se rehacen con escalado Lanczos con alfa
premultiplicado (sin halos). Uso: python fix_manual.py Data.dat interfaz_hd [--scale 4]"""
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import joey_extract as JE
import joey_upscale_ui as U

ARREGLOS = ["j\\duel\\effect\\jyoga_ryusi%d" % i for i in range(1, 7)] + [
    "j\\duel\\font\\duel_fontm", "j\\duel\\font\\duel_fonts", "j\\duel\\card\\icon_syuzoku", "j\\bust_up\\win\\kati_kage"]


def lanczos_alfa(rgb, mask, scale):
    w, h = rgb.size
    a = np.asarray(mask, dtype=np.float32) / 255.0
    c = np.asarray(rgb.convert("RGB"), dtype=np.float32) * a[:, :, None]
    sz = (w * scale, h * scale)
    cs = [np.asarray(Image.fromarray(np.clip(c[:, :, k], 0, 255).astype("uint8")).resize(sz, Image.LANCZOS), dtype=np.float32) for k in range(3)]
    al = np.asarray(mask.resize(sz, Image.LANCZOS), dtype=np.float32) / 255.0
    out = np.zeros((sz[1], sz[0], 4), dtype=np.uint8)
    for k in range(3):
        out[:, :, k] = np.clip(cs[k] / np.maximum(al, 1e-3), 0, 255)
    out[:, :, 3] = np.clip(al * 255, 0, 255)
    return Image.fromarray(out, "RGBA")


def main():
    dat, salida = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 4
    f = open(dat, "rb")
    ent = {os.path.splitext(n)[0].lower(): (n, o, u, s) for n, o, u, s in JE.read_index(f)}
    hechas = 0
    for stem in ARREGLOS:
        e = ent.get(stem.lower())
        if not e:
            print("  no esta en Data.dat:", stem)
            continue
        r = U.to_rgba(e[0], U.load_entry(f, *e))
        if r is None:
            continue
        dest = os.path.join(salida, *stem.split("\\")) + ".png"
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        lanczos_alfa(r[0], r[1], scale).save(dest)
        hechas += 1
    print("correcciones rehechas del original:", hechas)


if __name__ == "__main__":
    main()
