#!/usr/bin/env python3
"""
Extractor de Data.dat (Yu-Gi-Oh! Power of Chaos: Joey the Passion)

Formato (descifrado a partir del propio archivo):
    0x00  8 bytes  magia "KCEJYUGI"
    0x08  u32      número de entradas (N)
    0x0C  N x 268  entradas:
              256 bytes  nombre, cada byte con los nibbles intercambiados
                         (0x36 -> 0x63 = 'c'), terminado en 0
              u32        offset absoluto del contenido
              u32        tamaño descomprimido
              u32        tamaño almacenado (si es distinto, está comprimido con LZSS)

Uso:
    python joey_extract.py Data.dat salida
    python joey_extract.py Data.dat salida --only card      (solo la carpeta card)
    python joey_extract.py Data.dat --list                  (solo lista el contenido)

Las imágenes de cartas (card\\*.bmp, 200x290, 24 bits) vienen sin comprimir.
Esto trabaja SOLO con tu copia del juego; no la modifica.
"""
import argparse
import csv
import os
import struct
import sys

MAGIC = b"KCEJYUGI"
REC = 268
NAME_LEN = 256


def swap_nibbles(b):
    return bytes(((x & 15) << 4) | (x >> 4) for x in b)


def lzss_decode(src, out_size, fill=0x20):
    """LZSS estilo Okumura: flags LSB primero, 1 = literal, 0 = (pos12, len4+3)."""
    ring = bytearray([fill]) * 4096
    r = 0xFEE
    out = bytearray()
    i = 0
    n = len(src)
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
                for k in range(((hi & 0x0F) + 3)):
                    c = ring[(pos + k) & 4095]
                    out.append(c)
                    ring[r] = c
                    r = (r + 1) & 4095
    return bytes(out)


def read_index(f):
    head = f.read(12)
    if len(head) < 12 or head[:8] != MAGIC:
        raise SystemExit("Este archivo no parece un Data.dat de Power of Chaos (magia incorrecta).")
    (count,) = struct.unpack("<I", head[8:12])
    if count == 0 or count > 100000:
        raise SystemExit(f"Número de entradas inválido: {count}")
    table = f.read(count * REC)
    if len(table) < count * REC:
        raise SystemExit("El archivo está cortado: no se pudo leer toda la tabla.")
    entries = []
    for i in range(count):
        o = i * REC
        raw_name = swap_nibbles(table[o:o + NAME_LEN]).split(b"\0")[0]
        name = raw_name.decode("latin-1")
        offset, usize, ssize = struct.unpack_from("<3I", table, o + NAME_LEN)
        entries.append((name, offset, usize, ssize))
    return entries


def safe_path(root, name):
    parts = [p for p in name.replace("/", "\\").split("\\") if p]
    if not parts or any(p in (".", "..") or ":" in p for p in parts):
        return None
    return os.path.join(root, *parts)


def main():
    ap = argparse.ArgumentParser(description="Extrae Data.dat de Joey the Passion")
    ap.add_argument("dat", help="ruta a Data.dat")
    ap.add_argument("out", nargs="?", help="carpeta de salida")
    ap.add_argument("--only", help="extraer solo esta carpeta (card, mini, j, cursor, bin#)")
    ap.add_argument("--list", action="store_true", help="solo listar")
    a = ap.parse_args()

    size = os.path.getsize(a.dat)
    with open(a.dat, "rb") as f:
        entries = read_index(f)
        print(f"{len(entries)} entradas")
        if a.list or not a.out:
            for name, off, us, ss in entries:
                print(f"{name}\t{off}\t{us}\t{ss}\t{'LZSS' if us != ss else ''}")
            return
        os.makedirs(a.out, exist_ok=True)
        rows, done, skipped = [], 0, 0
        for name, off, us, ss in entries:
            top = name.split("\\")[0]
            if a.only and top.lower() != a.only.lower():
                continue
            dest = safe_path(a.out, name)
            if dest is None:
                print("  saltado (nombre raro):", repr(name))
                skipped += 1
                continue
            if off + ss > size:
                print("  saltado (fuera del archivo):", name)
                skipped += 1
                continue
            f.seek(off)
            data = f.read(ss)
            if us != ss:
                data = lzss_decode(data, us, 0 if name.lower().endswith((".bmp", ".yga")) else 0x20)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as g:
                g.write(data)
            rows.append((name, off, us, ss, "LZSS" if us != ss else ""))
            done += 1
            if done % 200 == 0:
                print(f"  {done} archivos…")
    with open(os.path.join(a.out, "_indice.csv"), "w", newline="", encoding="utf-8") as c:
        w = csv.writer(c)
        w.writerow(["nombre", "offset", "tam_descomprimido", "tam_almacenado", "compresion"])
        w.writerows(rows)
    print(f"Listo: {done} archivos extraídos, {skipped} saltados. Índice en _indice.csv")


if __name__ == "__main__":
    sys.exit(main())
