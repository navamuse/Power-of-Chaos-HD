#!/usr/bin/env python3
"""
Cartas HD con TEXTO NITIDO: parte de la carta HD (800x1160, ya escalada con IA), borra el
texto que la IA deforma (nombre, tipo, descripcion, ATK/DEF, codigo, copyright) y lo vuelve a
escribir con las fuentes originales y los datos de cartas.json (en el idioma elegido).

Uso de prueba:
  py joey_cartas_texto.py carta_hd.png salida.png --archivo dds004 --idioma spa
"""
import argparse, json, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("JOEY_FONTS", os.path.join(HERE, "fuentes"))
F = {
    "atk": "Inter-Bold.otf",
    "name": "Yu-Gi-Oh! Matrix Regular Small Caps 1.ttf",
    "type": "Yu-Gi-Oh! ITC Stone Serif Small Caps Bold.ttf",
    "stat": "Stone Serif Semibold.ttf",
    "desc": "Stone Serif Semibold.ttf",
    "flavor": "Yu-Gi-Oh! ITC Stone Serif LT Italic.ttf",
}
S = 4  # factor respecto al BMP original (200x290 -> 800x1160)

# zonas (x0, y0, x1, y1) en 800x1160
Z_NAME = (78, 74, 641, 150)
Z_CODE = (602, 853, 712, 879)
Z_COPY = (436, 1106, 734, 1134)
Z_TYPE = (70, 886, 440, 934)
Z_DESC_MON = (72, 930, 720, 1046)
Z_STAT = (396, 1062, 724, 1092)
Z_DESC_ST = (72, 890, 720, 1094)


def font(key, size):
    return ImageFont.truetype(os.path.join(FONTS, F[key]), int(size))  # ruta absoluta se respeta


def text_mask(bgr, zone, thr=14, grow=9):
    x0, y0, x1, y1 = zone
    crop = bgr[y0:y1, x0:x1]
    k = 41 if min(crop.shape[:2]) > 41 else (min(crop.shape[:2]) // 2) * 2 - 1
    bg = cv2.medianBlur(crop, k)
    m = (cv2.absdiff(crop, bg).max(axis=2) > thr).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)   # fuera manchas pequenas (no son letras)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 40:
            m[lab == i] = 0
    m = cv2.dilate(m, np.ones((grow, grow), np.uint8))
    full = np.zeros(bgr.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = m
    return full


def erase(bgr, zone, sigma=9, **kw):
    """Borra el texto rellenando con el fondo suavizado (convolucion normalizada)."""
    m = text_mask(bgr, zone, **kw)
    keep = (m == 0).astype(np.float32)
    f = bgr.astype(np.float32)
    num = cv2.GaussianBlur(f * keep[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(keep, (0, 0), sigma)[..., None]
    fill = num / np.maximum(den, 1e-3)
    out = np.where((m > 0)[..., None] & (den > 0.02), fill, f)
    alpha = np.clip(cv2.GaussianBlur(m.astype(np.float32) / 255.0, (0, 0), 3) * 1.6, 0, 1)[..., None]
    out = f * (1 - alpha) + out * alpha
    # donde casi no hay fondo conocido, repetir con mas suavizado
    far = (m > 0) & (den[..., 0] <= 0.02)
    if far.any():
        num2 = cv2.GaussianBlur(f * keep[..., None], (0, 0), sigma * 3)
        den2 = cv2.GaussianBlur(keep, (0, 0), sigma * 3)[..., None]
        out = np.where(far[..., None], num2 / np.maximum(den2, 1e-3), out)
    return np.clip(out, 0, 255).astype(np.uint8)


def fill_box(bgr, box, sigma=22):
    x0, y0, x1, y1 = box
    f = bgr.astype(np.float32)
    keep = np.ones(bgr.shape[:2], np.float32); keep[y0:y1, x0:x1] = 0
    num = cv2.GaussianBlur(f * keep[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(keep, (0, 0), sigma)[..., None]
    fill = num / np.maximum(den, 1e-3)
    m = np.zeros(bgr.shape[:2], np.float32); m[y0:y1, x0:x1] = 1
    m = cv2.GaussianBlur(m, (0, 0), 3)[..., None]
    return np.clip(f * (1 - m) + fill * m, 0, 255).astype(np.uint8)


def erase_dark(bgr, zone, thr=10, grow=9):
    """Texto oscuro sobre pergamino: el fondo se estima con un cierre morfologico (quita lo oscuro fino)."""
    m = text_mask(bgr, zone, thr=thr, grow=grow)
    closed = cv2.morphologyEx(bgr, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35)))
    closed = cv2.GaussianBlur(closed, (0, 0), 4).astype(np.float32)
    alpha = np.clip(cv2.GaussianBlur(m.astype(np.float32) / 255.0, (0, 0), 3) * 1.6, 0, 1)[..., None]
    return np.clip(bgr * (1 - alpha) + closed * alpha, 0, 255).astype(np.uint8)


def erase_rows(bgr, zone, margin=26, gap=6, left_only=False):
    """Borra una franja con fondo casi uniforme: interpola fila por fila entre los bordes laterales."""
    x0, y0, x1, y1 = zone
    out = bgr.copy()
    left = bgr[y0:y1, x0 - gap - margin:x0 - gap].astype(np.float32).mean(axis=1)
    right = bgr[y0:y1, x1 + gap:x1 + gap + margin].astype(np.float32).mean(axis=1)
    if left_only:
        right = left
    t = np.linspace(0, 1, x1 - x0, dtype=np.float32)[None, :, None]
    fill = left[:, None, :] * (1 - t) + right[:, None, :] * t
    out[y0:y1, x0:x1] = np.clip(fill, 0, 255).astype(np.uint8)
    return out


def fit_text(draw_img, txt, key, size, max_w, xy, fill, anchor="la", stroke=0, stroke_fill=None, squeeze=True, baseline=True):
    """Dibuja txt con su linea base en xy[1]; si no cabe en max_w se comprime horizontalmente."""
    f = font(key, size)
    l, t, r, b = f.getbbox(txt, anchor="ls", stroke_width=stroke)
    w = r - l
    pad = 6
    layer = Image.new("RGBA", (int(w) + 2 * pad, int(b - t) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((pad - l, pad - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor="ls")
    if squeeze and w > max_w:
        layer = layer.resize((int(max_w) + 2 * pad, layer.height), Image.LANCZOS)
        w = max_w
    x, y = xy
    if anchor[0] == "r":
        x = x - w
    elif anchor[0] == "m":
        x = x - w / 2
    draw_img.alpha_composite(layer, (int(x) - pad, int(y - (pad - t))))
    return w


def wrap(txt, key, size, max_w):
    f = font(key, size)
    lines, cur = [], ""
    for word in txt.replace("\n", " ").split(" "):
        t = (cur + " " + word).strip()
        if f.getlength(t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_desc(img, txt, key, zone, color, start=26):
    x0, y0, x1, y1 = zone
    size = start
    while size > 12:
        lines = wrap(txt, key, size, x1 - x0)
        if len(lines) * size * 1.08 <= (y1 - y0):
            break
        size -= 1
    lh = size * 1.08
    for i, ln in enumerate(lines):
        fit_text(img, ln, key, size, x1 - x0, (x0, y0 + i * lh), color, squeeze=False, baseline=True)


def name_color(orig_bgr_name_zone):
    """Color del nombre en la carta original: el pixel mas distinto del fondo."""
    g = cv2.cvtColor(orig_bgr_name_zone, cv2.COLOR_BGR2GRAY).astype(int)
    bg = np.median(g)
    idx = np.argsort(-np.abs(g - bg).ravel())[: max(8, g.size // 40)]
    px = orig_bgr_name_zone.reshape(-1, 3)[idx]
    b, gg, r = np.median(px, axis=0)
    return (int(r), int(gg), int(b), 255)


def render(hd_path, out_path, card, lang="eng", orig_bmp=None, kind="monster", effect=False, notext=False):
    bgr = cv2.imread(hd_path, cv2.IMREAD_COLOR)
    bgr = cv2.resize(bgr, (800, 1160), interpolation=cv2.INTER_LANCZOS4) if bgr.shape[1] != 800 else bgr
    col = (255, 255, 255, 255)
    if orig_bmp is not None:
        o = cv2.imread(orig_bmp, cv2.IMREAD_COLOR)
        col = name_color(o[Z_NAME[1] // S:Z_NAME[3] // S, Z_NAME[0] // S:Z_NAME[2] // S])
    else:   # sin el BMP original: el color se toma de la propia carta HD (sirve igual)
        col = name_color(bgr[Z_NAME[1]:Z_NAME[3], Z_NAME[0]:Z_NAME[2]])
    zones = [Z_NAME, Z_CODE, Z_COPY]
    if kind == "monster":
        zones += [(80, 890, 724, 1053), Z_STAT]
    else:
        zones += [(80, 900, 724, 1080)]
    for z in zones:
        if z == Z_STAT:
            bgr = erase_rows(bgr, z, margin=50, left_only=True)
        elif z in (Z_COPY, Z_CODE):
            bgr = erase_rows(bgr, z)
        elif z != Z_NAME:
            bgr = erase_dark(bgr, z)
        else:
            hd_name = bgr.copy()
            bgr = erase(bgr, z, grow=9, thr=14)
            if notext:   # sin texto encima, que no quede ni el fantasma: relleno suave, pero solo hasta donde llegaba el nombre
                # (si se rellena toda la placa, entre un nombre corto y el icono queda una mancha borrosa)
                fuerte = text_mask(hd_name, z, thr=60, grow=1)[z[1]:z[3], z[0]:z[2]]   # solo trazos de alto contraste (las letras)
                cols = np.where((fuerte > 0).sum(axis=0) >= 3)[0]
                derecha = int(min(z[2], z[0] + (cols.max() if len(cols) else z[2] - z[0]) + 40))
                bgr = fill_box(bgr, (z[0] + 4, z[1] + 8, derecha, z[3] - 6))
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    if notext:
        img.convert("RGB").save(out_path)
        return col
    black = (25, 12, 0, 255)
    dark = (col[0] + col[1] + col[2]) < 200
    stroke = 0 if dark else 3
    fit_text(img, card["nombre"][lang], "name", 96, Z_NAME[2] - Z_NAME[0] - 14, (86, 141), col,
             stroke=(0 if dark else 2), stroke_fill=(60, 30, 0, 140))
    code = card.get("codigo", card["archivo"][:3].upper() + "-" + card["archivo"][3:])
    fit_text(img, code, "stat", 21, 110, (699, 871), black, anchor="ra")
    fit_text(img, "\u00a91996 KAZUKI TAKAHASHI", "stat", 21, 282, (718, 1130), black, anchor="ra")
    if kind == "monster":
        fit_text(img, "[%s]" % card["tipo_txt"].replace("/", " / "), "type", 29, 360, (80, 924), black)
        key = "desc" if effect else "flavor"
        draw_desc(img, card["descripcion"][lang], key, (80, 949, 716, 1046), black)
        fit_text(img, "ATK/", "atk", 30, 70, (404, 1087), black)
        fit_text(img, "%d" % card["atk"] if card.get("atk") is not None else "", "atk", 30, 100, (554, 1087), black, anchor="ra")
        fit_text(img, "DEF/", "atk", 30, 70, (570, 1087), black)
        fit_text(img, "%d" % card["def"] if card.get("def") is not None else "", "atk", 30, 100, (718, 1087), black, anchor="ra")
    else:
        draw_desc(img, card["descripcion"][lang], "desc", (86, 926, 712, 1094), black)
    img.convert("RGB").save(out_path)
    return col


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("hd"); ap.add_argument("out")
    ap.add_argument("--archivo", required=True)
    ap.add_argument("--idioma", default="eng")
    ap.add_argument("--bmp")
    ap.add_argument("--tipo", default="monster")
    ap.add_argument("--efecto", action="store_true")
    ap.add_argument("--json", default=os.path.join(HERE, "cartas.json"))
    a = ap.parse_args()
    cards = {c["archivo"]: c for c in json.load(open(a.json, encoding="utf-8"))}
    c = dict(cards[a.archivo])
    c["tipo_txt"] = c.get("tipo", "")
    c["codigo"] = a.archivo[:3].upper() + "-" + a.archivo[3:]
    render(a.hd, a.out, c, a.idioma, a.bmp, a.tipo, a.efecto)
