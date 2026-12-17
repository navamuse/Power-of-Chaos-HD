#!/usr/bin/env python3
"""
Convierte los sprites .yga de Power of Chaos (Joey the Passion) a PNG con transparencia.

Formato .yga (descifrado a partir de los propios archivos):
    0x00  4 bytes  "yga\\0"
    0x04  u32      ancho
    0x08  u32      alto
    0x0C  u32      1 = comprimido (LZSS), 0 = datos sin comprimir
    0x10  u32      tamaño descomprimido (= ancho * alto * 4)
    0x14  u32      tamaño de los datos comprimidos
    0x18  ...      píxeles B,G,R,A (de arriba hacia abajo); LZSS estilo Okumura:
                   anillo de 4096 bytes en cero, posición inicial 0xFEE,
                   flags LSB primero, 1 = literal, 0 = (pos 12 bits, largo 4 bits + 3)

Uso:
    py joey_yga.py extraido\\j\\duel sprites_png          (carpeta completa, recursivo)
    py joey_yga.py cursor00.yga cursor00.png               (un solo archivo)

No modifica el juego ni los .yga originales; solo lee y escribe PNG.
"""
import os
import struct
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("Falta Pillow. Instálalo con:  py -m pip install pillow")

MAGIC = b"yga\0"


def lzss_decode(src, out_size):
    ring = bytearray(4096)
    r = 0xFEE
    out = bytearray()
    i, n = 0, len(src)
    while len(out) < out_size and i < n:
        flags = src[i]
        i += 1
        for bit in range(8):
            if len(out) >= out_size:
                break
            if (flags >> bit) & 1:
                if i >= n:
                    break
                c = src[i]
                i += 1
                out.append(c)
                ring[r] = c
                r = (r + 1) & 4095
            else:
                if i + 1 >= n:
                    break
                lo, hi = src[i], src[i + 1]
                i += 2
                pos = lo | ((hi & 0xF0) << 4)
                for k in range((hi & 0x0F) + 3):
                    c = ring[(pos + k) & 4095]
                    out.append(c)
                    ring[r] = c
                    r = (r + 1) & 4095
    return bytes(out)


def read_yga(path):
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != MAGIC or len(d) < 24:
        raise ValueError("no es un .yga")
    w, h, flag, usize, csize = struct.unpack_from("<5I", d, 4)
    if usize != w * h * 4:
        raise ValueError(f"tamaño inesperado ({usize} != {w}x{h}x4)")
    body = d[24:24 + csize]
    raw = lzss_decode(body, usize) if flag == 1 else body[:usize]
    if len(raw) != usize:
        raise ValueError("datos incompletos")
    return Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")


def convert_one(src, dst):
    img = read_yga(src)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    img.save(dst)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    if os.path.isfile(src):
        convert_one(src, dst)
        print("Listo:", dst)
        return
    ok = bad = 0
    for root, _d, files in os.walk(src):
        for f in files:
            if not f.lower().endswith(".yga"):
                continue
            p = os.path.join(root, f)
            out = os.path.join(dst, os.path.relpath(os.path.splitext(p)[0], src) + ".png")
            try:
                convert_one(p, out)
                ok += 1
            except (ValueError, OSError) as e:
                print("  error en", p, "->", e)
                bad += 1
    print(f"Listo: {ok} convertidos, {bad} con error. Salida en {os.path.abspath(dst)}")


if __name__ == "__main__":
    main()
