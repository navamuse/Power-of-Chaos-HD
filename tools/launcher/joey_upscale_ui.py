#!/usr/bin/env python3
"""
Reescala TODAS las imagenes del juego que no son cartas grandes: j\\ (duelo, titulo, menus, mazo,
busts...), cursor\\ y mini\\ (cartas pequenas), unas 2.500 en total. Las 777 cartas grandes (card\\)
salen de joey_upscale.py -> cartas_hd. Se lee Data.dat directamente, leyendo Data.dat directamente (no hace falta extraer nada antes).

Genera PNG con transparencia en la misma estructura que usa el juego nuevo:
    <salida>\\j\\duel\\field\\fie_normal.png , <salida>\\j\\duel\\life\\lp_123.png , ...
El color verde puro (0,255,0) de los BMP se convierte en transparencia (como hace el juego
original) y los .yga conservan su canal alfa. El juego carga estos PNG si existen
(carpeta "interfaz_hd" junto a "cartas_hd") y si no, usa los originales de Data.dat.

Uso:
  py joey_upscale_ui.py "E:\\Joey The Passion\\Data.dat" "E:\\Joey The Passion\\interfaz_hd" --exe "E:\\ruta\\realesrgan-ncnn-vulkan.exe"

Opciones:
  --solo duel          solo esas rutas (duel, title, cursor, mini...; puedes repetirla)
  --scale 2|3|4        factor (defecto 4)
  --model NOMBRE       realesrgan-x4plus-anime (defecto) | realesrgan-x4plus
  --sin-ia             no usa Real-ESRGAN: escalado Lanczos + nitidez (rapido, sin GPU)
  --limit N            prueba con las primeras N imagenes
  --lista sin_ia.txt   rehace solo las imagenes de esa lista
  --rehacer            vuelve a procesar aunque el PNG ya exista (por defecto los salta)

Solo LEE Data.dat; no modifica el juego.
"""
import argparse
import os
import shutil
import hashlib
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageFilter, ImageChops, ImageStat
except ImportError:
    sys.exit("Falta Pillow. Instalalo con:  py -m pip install pillow")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import joey_extract as JE
    import joey_yga as JY
except ImportError:
    sys.exit("Deja joey_extract.py y joey_yga.py en la misma carpeta que este script.")

DIRS = ("j\\", "cursor\\", "mini\\")   # card\\ (cartas grandes) ya sale de joey_upscale.py -> cartas_hd
# Sirve para los 3 juegos de Power of Chaos: las carpetas se leen del propio Data.dat (todas menos card\\).
def carpetas_del_juego(entries):
    tops = sorted({e[0].lower().split("\\")[0] for e in entries
                   if "\\" in e[0] and e[0].lower().endswith((".bmp", ".yga"))} - {"card"})
    return tuple(t + "\\" for t in tops)
KEY = (0, 255, 0)
KEY2 = (85, 255, 0)
BIG = (400, 300)   # imagenes de este tamano o mayores son fondos: sin color clave


def load_entry(f, name, off, us, ss):
    f.seek(off)
    data = f.read(ss)
    if us != ss:
        data = JE.lzss_decode(data, us, 0 if name.lower().endswith((".bmp", ".yga")) else 0x20)
    return data


def to_rgba(name, data):
    """Devuelve (RGB sin verde clave, mascara alfa L) o None si no se puede leer."""
    import io
    low = name.lower()
    if low.endswith(".yga"):
        import struct
        if data[:4] != b"yga\0":
            return None
        w, h, flag, usize, csize = struct.unpack_from("<5I", data, 4)
        body = data[24:24 + csize]
        raw = JY.lzss_decode(body, usize) if flag == 1 else body[:usize]
        im = Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")
        return im.convert("RGB"), im.getchannel("A")
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return None
    if im.width >= BIG[0] and im.height >= BIG[1]:
        return im, Image.new("L", im.size, 255)
    px = im.load()
    mask = Image.new("L", im.size, 255)
    mp = mask.load()
    cols = dict((c, n) for n, c in (im.getcolors(1 << 24) or []))
    key = KEY
    if cols.get(KEY, 0) == 0 and cols.get(KEY2, 0) >= 8:
        key = KEY2          # algunos iconos usan (85,255,0) como color transparente
    any_key = False
    if cols.get(key, 0):
        for y in range(im.height):
            for x in range(im.width):
                if px[x, y] == key:
                    mp[x, y] = 0
                    any_key = True
    if any_key:
        # relleno neutro bajo la transparencia (evita halo verde al reescalar)
        keep = mask.point(lambda v: 255 if v else 0)
        mean = tuple(int(v) for v in ImageStat.Stat(im, keep).mean[:3]) if keep.getbbox() else (128, 128, 128)
        fill = Image.new("RGB", im.size, mean)
        im = Image.composite(im, fill, keep)
    return im, mask


def mala(src_rgb, mask, dest):
    """True si el PNG generado esta danado: negro o de un solo color cuando el original no lo es
    (es lo que deja un fallo de la GPU)."""
    try:
        out = Image.open(dest).convert("RGB")
    except Exception:
        return True
    so = ImageStat.Stat(out)
    keep = mask.point(lambda v: 255 if v > 8 else 0)
    ss = ImageStat.Stat(src_rgb, keep) if keep.getbbox() else ImageStat.Stat(src_rgb)
    if max(so.mean) < 4 and max(ss.mean) > 20:
        return True
    if max(so.stddev) < 0.5 and max(ss.stddev) > 6:
        return True
    return False


DET_UMBRAL = 0.3
T_DANO = 20.0      # diferencia media de color con el original (0-255) a partir de la cual el resultado se considera danado
MIN_LADO = 128     # las imagenes mas chicas se rellenan (espejo) antes de pasarlas a la IA: con tamanos muy chicos la GPU da ruido


def dano(rgb, mask, dest):
    """True si el PNG generado no se parece al original (ruido, negro, otra imagen...). Compara el resultado
    reducido al tamano original con el original, solo donde la imagen es visible."""
    if mala(rgb, mask, dest):
        return True
    try:
        out = Image.open(dest).convert("RGB")
        small = out.resize(rgb.size, Image.BOX)
        vis = mask.point(lambda v: 255 if v > 128 else 0)
        if not vis.getbbox():
            return False
        d = ImageStat.Stat(ImageChops.difference(small, rgb), vis).mean
        return sum(d) / 3 > T_DANO
    except Exception:
        return True


def rellenar(img, minimo=None):
    """Devuelve (imagen_rellena, (px, py)): copia en espejo hasta que cada lado mida al menos `minimo`."""
    minimo = minimo or MIN_LADO
    w, h = img.size
    px = max(0, (minimo - w + 1) // 2)
    py = max(0, (minimo - h + 1) // 2)
    if px == 0 and py == 0:
        return img, (0, 0)
    nx = -(-px // w)
    ny = -(-py // h)
    big = Image.new("RGB", (w * (2 * nx + 1), h * (2 * ny + 1)))
    for gx in range(-nx, nx + 1):
        for gy in range(-ny, ny + 1):
            t = img
            if gx % 2:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if gy % 2:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            big.paste(t, ((gx + nx) * w, (gy + ny) * h))
    x0, y0 = nx * w - px, ny * h - py
    return big.crop((x0, y0, x0 + w + 2 * px, y0 + h + 2 * py)), (px, py)


def quitar_relleno(big, pad, scale):
    px, py = pad
    if px == 0 and py == 0:
        return big
    return big.crop((px * scale, py * scale, big.width - px * scale, big.height - py * scale))


MOTOR = "esrgan"


def cmd_ia(exe, model, scale, inp, out, tile, jobs):
    """Linea de comando de la IA: Real-CUGAN conservador (-n -1, modelos 'se') o Real-ESRGAN."""
    if MOTOR == "cugan":
        return [exe, "-i", inp, "-o", out, "-n", "-1", "-s", str(scale), "-m", "models-se",
                "-t", str(max(32, tile)), "-j", jobs, "-f", "png"]
    return [exe, "-i", inp, "-o", out, "-n", model, "-s", str(scale), "-t", str(tile), "-j", jobs, "-f", "png"]


def pequena(rgb):
    """Imagenes muy pequenas (numeros, letras, iconos, chispas): ahi la IA borronea o inventa; va xBRZ."""
    return rgb.width * rgb.height <= 64 * 64 or min(rgb.width, rgb.height) <= 20


def xbrz_lote(xbrz, scale, lista):
    """lista: [(rgb, mask, dest)]. Escala con xbrz_cli (formato XBZ1 + RGBA) y guarda los PNG. Devuelve cuantas salieron."""
    import struct
    import numpy as np
    tmp = tempfile.mkdtemp(prefix="joey_xbrz_")
    try:
        with open(os.path.join(tmp, "lista.txt"), "w", encoding="utf-8") as fl:
            for k, (rgb, mask, dest) in enumerate(lista):
                im = rgb.convert("RGBA"); im.putalpha(mask)
                with open(os.path.join(tmp, "%05d.in" % k), "wb") as f:
                    f.write(b"XBZ1" + struct.pack("<II", im.width, im.height) + im.tobytes())
                fl.write(os.path.join(tmp, "%05d.in" % k) + "\t" + os.path.join(tmp, "%05d.out" % k) + "\n")
        subprocess.run([xbrz, str(scale), os.path.join(tmp, "lista.txt")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=(0x08000000 if sys.platform == "win32" else 0))
        n = 0
        for k, (rgb, mask, dest) in enumerate(lista):
            fo = os.path.join(tmp, "%05d.out" % k)
            if not os.path.isfile(fo):
                continue
            d = open(fo, "rb").read(); w, h = struct.unpack("<II", d[4:12])
            out = Image.frombytes("RGBA", (w, h), d[12:])
            if mask.getextrema() == (255, 255):
                out.putalpha(255)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            out.save(dest); n += 1
        return n
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def esrgan_una(exe, model, scale, rgb, tile, gpu="auto"):
    """Pasa UNA imagen por Real-ESRGAN (con relleno si es muy chica). Devuelve la imagen o None."""
    pad_img, pad = rellenar(rgb)
    ti = tempfile.mkdtemp(prefix="joey_ui_in_")
    to = tempfile.mkdtemp(prefix="joey_ui_out_")
    try:
        pad_img.save(os.path.join(ti, "a.png"))
        cmd = cmd_ia(exe, model, scale, os.path.join(ti, "a.png"), os.path.join(to, "a.png"), tile, "1:1:1") + ["-g", str(gpu)]
        subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(exe)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=(0x08000000 if sys.platform=="win32" else 0))
        res = os.path.join(to, "a.png")
        if not os.path.isfile(res):
            return None
        big = quitar_relleno(Image.open(res).convert("RGB"), pad, scale)
        if big.size != (rgb.width * scale, rgb.height * scale):
            big = big.resize((rgb.width * scale, rgb.height * scale), Image.LANCZOS)
        return big
    finally:
        shutil.rmtree(ti, ignore_errors=True)
        shutil.rmtree(to, ignore_errors=True)


def smooth(img, scale):
    big = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    return big.filter(ImageFilter.UnsharpMask(radius=scale * 0.6, percent=110, threshold=2))


def main():
    ap = argparse.ArgumentParser(description="Reescala la interfaz de un juego de Power of Chaos (Yugi, Kaiba o Joey) a HD")
    ap.add_argument("dat")
    ap.add_argument("salida")
    ap.add_argument("--exe")
    ap.add_argument("--model", default="realesrgan-x4plus-anime")
    ap.add_argument("--motor", choices=("esrgan", "cugan"), default="esrgan",
                    help="cugan: Real-CUGAN conservador (mas fiel y rapido); esrgan: Real-ESRGAN")
    ap.add_argument("--xbrz", default="", help="ruta a xbrz_cli: las imagenes muy pequenas se escalan con xBRZ (pixel art)")
    ap.add_argument("--scale", type=int, default=4, choices=(2, 3, 4))
    ap.add_argument("--solo", action="append", default=[])
    ap.add_argument("--sin-ia", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rehacer", action="store_true")
    ap.add_argument("--relleno", type=int, default=0, help="lado minimo al que se rellenan las imagenes chicas antes de la IA (defecto 128; prueba 256)")
    ap.add_argument("--detectar", action="store_true", help="busca entre los PNG ya hechos los que salieron con escalado normal (sin IA), escribe sin_ia.txt y los rehace")
    ap.add_argument("--lista", help="archivo con rutas (como sin_ia.txt): rehace solo esas imagenes")
    ap.add_argument("--reparar", action="store_true", help="revisa los PNG ya hechos y rehace solo los danados")
    ap.add_argument("--debug", action="store_true", help="muestra la salida de Real-ESRGAN y por que se descarta cada imagen")
    ap.add_argument("--cache", default="", help="carpeta compartida entre juegos: una imagen identica se escala una sola vez")
    ap.add_argument("--lote", type=int, default=20, help="imagenes por tanda (un proceso de Real-ESRGAN por tanda)")
    ap.add_argument("--rapido", action="store_true", help="modo rapido: cuadros de 256 y mas hilos (mas carga para la GPU)")
    ap.add_argument("--tile", type=int, default=0, help="tamano de tile de Real-ESRGAN (ej. 128; evita fallos de GPU)")
    a = ap.parse_args()
    global MIN_LADO
    if a.relleno:
        MIN_LADO = a.relleno
    if not a.sin_ia and (not a.exe or not os.path.isfile(a.exe)):
        sys.exit("Indica --exe con la ruta a realesrgan-ncnn-vulkan.exe (o usa --sin-ia).")

    prefixes = []
    for s_ in a.solo:
        s_ = s_.strip("\\/").replace("/", "\\").lower()
        prefixes.append((s_ if s_.split("\\")[0] in ("j", "cursor", "mini") else "j\\" + s_) + "\\")
    f = open(a.dat, "rb")
    entries = JE.read_index(f)
    global DIRS
    DIRS = carpetas_del_juego(entries)
    principal = [d[:-1] for d in DIRS if d[:-1] not in ("cursor", "mini")]
    print("Carpetas de este juego:", ", ".join(DIRS))
    prefixes = [p if p.split("\\")[0] in [d[:-1] for d in DIRS] or not principal else principal[0] + "\\" + p
                for p in [p_[2:] if p_.startswith("j\\") and "j\\" not in DIRS else p_ for p_ in prefixes]]
    todo = []
    solo_lista = None
    if a.detectar:
        a.lista = os.path.join(a.salida, "sin_ia.txt")
        raros = []
        cand = [e for e in entries if e[0].lower().startswith(DIRS) and e[0].lower().endswith((".bmp", ".yga"))]
        print(f"Buscando imagenes sin IA entre {len(cand)}...")
        for n, (name, off, us, ss) in enumerate(cand):
            dest = os.path.join(a.salida, *os.path.splitext(name)[0].split("\\")) + ".png"
            if not os.path.isfile(dest):
                continue
            r0 = to_rgba(name, load_entry(f, name, off, us, ss))
            if r0 is None:
                continue
            try:
                out = Image.open(dest).convert("RGB")
                ref = smooth(r0[0], max(1, round(out.width / r0[0].width)))
                if ref.size != out.size:
                    ref = ref.resize(out.size, Image.LANCZOS)
                keep = r0[1].resize(out.size, Image.NEAREST).point(lambda v: 255 if v > 8 else 0)
                diff = ImageChops.difference(out, ref)
                m = ImageStat.Stat(diff, keep if keep.getbbox() else None).mean
                if sum(m) / 3 < DET_UMBRAL:
                    raros.append(os.path.relpath(dest, a.salida))
            except Exception:
                continue
            if n % 100 == 0:
                print(f"\r  {n}/{len(cand)}  encontradas: {len(raros)}   ", end="", flush=True)
        print(f"\n  Sin IA detectadas: {len(raros)}")
        with open(a.lista, "w", encoding="utf-8") as fh:
            fh.write("\n".join(raros))
        if not raros:
            return
    if a.lista:
        if not os.path.isfile(a.lista):
            print("No existe", a.lista)
            return
        with open(a.lista, encoding="utf-8") as fh:
            solo_lista = {os.path.splitext(l.strip().replace("/", "\\"))[0].lower() for l in fh if l.strip()}
        a.rehacer = True
    for name, off, us, ss in entries:
        low = name.lower()
        if solo_lista is not None and os.path.splitext(low)[0] not in solo_lista:
            continue
        if not low.startswith(DIRS) or not low.endswith((".bmp", ".yga")):
            continue
        if prefixes and not any(low.startswith(p) for p in prefixes):
            continue
        dest = os.path.join(a.salida, *os.path.splitext(name)[0].split("\\")) + ".png"
        if os.path.isfile(dest) and not a.rehacer:
            if not a.reparar:
                continue
            r0 = to_rgba(name, load_entry(f, name, off, us, ss))
            if r0 is None or not mala(r0[0], r0[1], dest):
                continue
        todo.append((name, off, us, ss, dest))
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(todo)} imagenes para reescalar.")
    if not todo:
        return

    # Muchas imagenes son identicas entre Yugi, Kaiba y Joey: cada una se escala UNA vez (cache por
    # contenido) y las repetidas se copian. Mismo resultado, menos horas de IA.
    cache = a.cache or os.path.join(os.path.dirname(os.path.abspath(a.salida)), "_cache_ia")   # fuera de interfaz_hd
    usar_cache = not a.sin_ia and not a.rehacer and not a.reparar
    def clave(rgb, mask):
        h = hashlib.md5(); h.update(f"{a.motor if a.motor == 'cugan' else a.model}|{a.scale}|{rgb.size}".encode())
        h.update(rgb.tobytes()); h.update(mask.tobytes())
        return os.path.join(cache, h.hexdigest() + ".png")
    items = {}
    copiadas = 0
    for i, (name, off, us, ss, dest) in enumerate(todo):
        r = to_rgba(name, load_entry(f, name, off, us, ss))
        if r is None:
            print("  (no se pudo leer)", name)
            continue
        if usar_cache:
            c_ = clave(r[0], r[1])
            if os.path.isfile(c_):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(c_, dest)
                copiadas += 1
                continue
        items[i] = (r[0], r[1], dest)
    if copiadas:
        print(f"{copiadas} imagenes repetidas copiadas ya escaladas (sin volver a pasarlas por la IA).")
    def a_cache(i):
        if usar_cache and os.path.isfile(items[i][2]):
            os.makedirs(cache, exist_ok=True)
            shutil.copyfile(items[i][2], clave(items[i][0], items[i][1]))
    global MOTOR
    MOTOR = a.motor
    if a.xbrz and os.path.isfile(a.xbrz) and not a.sin_ia:
        chicas = [i for i in items if pequena(items[i][0])]
        if chicas:
            hechas = xbrz_lote(a.xbrz, a.scale, [items[i] for i in chicas])
            if hechas == len(chicas):
                for i in chicas:
                    a_cache(i)
                    del items[i]
                print(f"{hechas} imagenes pequenas escaladas con xBRZ (pixel art, sin IA).")
            else:
                print(f"xBRZ no termino ({hechas}/{len(chicas)}): esas van por la IA.")
    keys = list(items)
    pads = {}
    done = 0
    malas = 0
    fallos_seguidos = 0
    reint = []
    gpu_ok = not a.sin_ia
    lote = max(1, a.lote)
    nlotes = (len(keys) + lote - 1) // lote
    for b in range(nlotes):
        chunk = keys[b * lote:(b + 1) * lote]
        tmp_in = tempfile.mkdtemp(prefix="joey_ui_in_")
        tmp_out = tempfile.mkdtemp(prefix="joey_ui_out_")
        try:
            if gpu_ok:
                for i in chunk:
                    pads[i] = rellenar(items[i][0])
                    pads[i][0].save(os.path.join(tmp_in, f"{i:05d}.png"))
                cmd = cmd_ia(a.exe, a.model, a.scale, tmp_in, tmp_out, a.tile or (256 if a.rapido else 64),
                             "1:2:2" if a.rapido else "1:1:1")
                q = None if a.debug else subprocess.DEVNULL
                rc = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(a.exe)), stdout=q, stderr=q, creationflags=(0x08000000 if sys.platform=="win32" else 0)).returncode
                if a.debug:
                    print(f"\n[debug] tanda {b+1}: codigo {rc}; salida: {sorted(os.listdir(tmp_out))[:5]} ({len(os.listdir(tmp_out))} archivos de {len(chunk)})")
            malas_lote = 0
            for i in chunk:
                rgb, mask, dest = items[i]
                res = os.path.join(tmp_out, f"{i:05d}.png")
                big = None
                if a.debug and gpu_ok:
                    print(f"[debug] {os.path.basename(dest)}: existe={os.path.isfile(res)}")
                big = None
                if gpu_ok and os.path.isfile(res):
                    cand = quitar_relleno(Image.open(res).convert("RGB"), pads[i][1], a.scale)
                    if cand.size != (rgb.width * a.scale, rgb.height * a.scale):
                        cand = cand.resize((rgb.width * a.scale, rgb.height * a.scale), Image.LANCZOS)
                    ctmp = os.path.join(tmp_out, f"c{i:05d}.png")
                    cand.save(ctmp)
                    if not dano(rgb, mask, ctmp):
                        big = cand
                if gpu_ok and not os.path.isfile(res):
                    malas_lote += 1      # la GPU no devolvio nada (fallo real)
                if big is None:
                    big = smooth(rgb, a.scale)
                    if not a.sin_ia:
                        malas += 1
                        reint.append(i)
                if big.size != (rgb.width * a.scale, rgb.height * a.scale):
                    big = big.resize((rgb.width * a.scale, rgb.height * a.scale), Image.LANCZOS)
                out = big.convert("RGBA")
                if mask.getextrema() != (255, 255):
                    out.putalpha(mask.resize(big.size, Image.LANCZOS))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                out.save(dest)
                if i not in reint:
                    a_cache(i)
                done += 1
            if gpu_ok:
                fallos_seguidos = fallos_seguidos + 1 if malas_lote == len(chunk) else 0
                if fallos_seguidos >= 3:
                    gpu_ok = False
                    print("\nLa GPU falla en todas las tandas: el resto se hace con escalado normal (sin IA).")
            pct = 100.0 * done / max(1, len(keys))
            print(f"\rTanda {b + 1}/{nlotes}  -  {done}/{len(keys)} imagenes ({pct:.1f}%)  -  con IA: {done - malas}  sin IA: {malas}   ", end="", flush=True)
        finally:
            shutil.rmtree(tmp_in, ignore_errors=True)
            shutil.rmtree(tmp_out, ignore_errors=True)
    print()
    if reint and not a.sin_ia:
        print(f"Reintentando {len(reint)} imagenes una por una (relleno, otros tiles y, si hace falta, CPU)...")
        quedan = []
        # (tile, gpu): se prueba en este orden y se queda con el primero que se parezca al original
        intentos = [(64, "auto"), (0, "auto"), (32, "auto"), (16, "auto"), (0, "-1")]
        for n, i in enumerate(reint):
            rgb, mask, dest = items[i]
            ok = False
            for tile, gpu in intentos:
                big = esrgan_una(a.exe, a.model, a.scale, rgb, tile, gpu)
                if big is None:
                    if a.debug:
                        print(f"\n[debug] {os.path.basename(dest)} tile={tile} gpu={gpu}: sin resultado")
                    continue
                ct = os.path.join(tempfile.gettempdir(), "joey_ui_chk.png")
                big.save(ct)
                mal = dano(rgb, mask, ct)
                if a.debug:
                    rec = os.path.join(a.salida, "_rechazadas")
                    os.makedirs(rec, exist_ok=True)
                    nombre = f"{os.path.splitext(os.path.basename(dest))[0]}_t{tile}_g{gpu}.png"
                    if mal:
                        big.save(os.path.join(rec, nombre))
                    d = ImageStat.Stat(ImageChops.difference(big.resize(rgb.size, Image.BOX), rgb)).mean
                    print(f"\n[debug] {os.path.basename(dest)} {rgb.size} tile={tile} gpu={gpu}: dano={mal} dif={sum(d)/3:.1f}")
                if mal:
                    continue
                out = big.convert("RGBA")
                if mask.getextrema() != (255, 255):
                    out.putalpha(mask.resize(big.size, Image.LANCZOS))
                out.save(dest)
                a_cache(i)
                ok = True
                break
            if ok:
                malas -= 1
            else:
                quedan.append(dest)
            print(f"\r  reintento {n + 1}/{len(reint)}  -  recuperadas: {n + 1 - len(quedan)}   ", end="", flush=True)
        print()
        lista = os.path.join(a.salida, "sin_ia.txt")
        with open(lista, "w", encoding="utf-8") as fh:
            fh.write("\n".join(os.path.relpath(q, a.salida) for q in quedan))
        if quedan:
            print(f"  Siguen sin IA {len(quedan)} imagenes (quedaron con escalado normal); la lista esta en {lista}")
    if malas:
        print(f"  {malas} imagenes se hicieron con escalado normal porque la GPU fallo en ellas.")
    print(f"Listo: {done} imagenes en {os.path.abspath(a.salida)}")


if __name__ == "__main__":
    main()
