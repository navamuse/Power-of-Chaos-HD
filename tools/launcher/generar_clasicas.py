"""Cartas en formato clasico del anime. Todo sale de la propia carta HD: dibujo con su marco, textura del marco,
estrellas, icono de atributo / magia / trampa y el borde y el pergamino del recuadro de texto (para las cajas de
ATK/DEF). Lo unico escrito son los numeros de ATK/DEF, con la letra del juego (Stone Serif). No toca el juego.
Uso: python generar.py <carpeta cartas_hd> <carpeta de salida> [--claro]      (pip install pillow numpy)
Por defecto usa la paleta oscura (como las cartas fisicas del anime); --claro usa la clara.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

ART = (98, 236, 706, 846)          # dibujo con su marco gris
TEX = (32, 250, 80, 830)           # textura del marco (franja junto al dibujo, sin texto)
TB = (64, 876, 736, 1106)          # recuadro de texto (borde naranja con esquinas)
STAR_R, STAR_W = 708, 54.5
PAD = 10
# colores de la barra como en el anime (comparados con un fotograma de la serie)
# paleta oscura (por defecto, como las cartas fisicas del anime) y la clara (--claro, como las imagenes de fans)
OSCURO = {'col': {'normal': (150, 124, 66), 'efecto': (158, 72, 38), 'fusion': (92, 62, 132), 'ritual': (58, 78, 142),
                  'magia': (34, 92, 58), 'trampa': (122, 42, 92)},
          'marco': (30, 32, 32), 'caja': (206, 188, 146), 'caja_magia': (146, 144, 92), 'caja_trampa': (176, 126, 150),
          'tinta': (34, 24, 16), 'tex': 0.6}
CLARO = {'col': {'normal': (204, 182, 74), 'efecto': (208, 122, 52), 'fusion': (140, 102, 200), 'ritual': (98, 122, 210),
                 'magia': (62, 152, 112), 'trampa': (172, 74, 146)},
         'marco': (104, 104, 152), 'caja': (240, 232, 204), 'caja_magia': (212, 232, 214), 'caja_trampa': (236, 212, 232),
         'tinta': (16, 14, 12), 'tex': 0.9}
PAL = OSCURO
COL = PAL['col']


def tipo(card, full):
    import colorsys
    cl = card.get('clase', '')
    if cl in ('magia', 'trampa'):
        return cl
    r, g, b = full.getpixel((40, 600))[:3]
    h, s_, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if s_ >= 0.2:
        h *= 360
        if 255 <= h <= 300:
            return 'fusion'
        if 195 <= h < 255:
            return 'ritual'
    return 'efecto' if card.get('efecto') else 'normal'


def nubes(w, h, seed):
    """sombras suaves como nubes (ruido de varias escalas), valores alrededor de 1"""
    rnd = np.random.default_rng(seed)
    acc = np.zeros((h, w))
    for esc, peso in ((0.35, 0.55), (0.15, 0.3), (0.06, 0.15)):
        sw, sh = max(2, int(w * esc / 4) + 2), max(2, int(h * esc / 4) + 2)
        cel = max(2, int(min(w, h) * esc))
        gw, gh = w // cel + 3, h // cel + 3
        g = Image.fromarray((rnd.random((gh, gw)) * 255).astype('uint8'))
        g = g.resize((gw * cel, gh * cel), Image.BICUBIC).filter(ImageFilter.GaussianBlur(cel / 3))
        acc += np.asarray(g, dtype=float)[:h, :w] / 255.0 * peso
    acc = (acc - acc.mean()) / (acc.std() + 1e-6)
    return acc


def barra(full, col, w, h):
    """color del tipo con sombras como nubes (mas oscuras y mas claras), un poco mas claro arriba"""
    n = nubes(w, h, sum(full.getpixel((x, 400))[0] for x in range(100, 700, 50)))
    f = 1.0 + 0.11 * n                      # sombras de +-11 % (hasta ~25 % en las manchas)
    grad = np.linspace(1.06, 0.94, h).reshape(h, 1)
    a = np.array(col, dtype=float).reshape(1, 1, 3) * (f * grad)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def caja_anime(w, h, fill=(238, 230, 196)):
    # caja crema con borde fino y una sombra suave arriba, como en la serie
    a = np.ones((h, w, 3)) * np.array(fill, dtype=float)
    a *= np.linspace(0.96, 1.03, h).reshape(h, 1, 1)
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    for i in range(4):
        d.line([(0, i + 2), (w, i + 2)], fill=(205, 195, 160))
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=8, outline=(128, 104, 64), width=3)
    return im


def flat(tex):
    a = np.asarray(tex).astype(float)
    a = a - a.mean(axis=0, keepdims=True) + a.mean(axis=(0, 1), keepdims=True)
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def tiled(tex, w, h):
    tex = flat(tex)
    tw, th = tex.size
    row = Image.new('RGB', (tw * 2, th)); row.paste(tex, (0, 0)); row.paste(ImageOps.mirror(tex), (tw, 0))
    blk = Image.new('RGB', (tw * 2, th * 2)); blk.paste(row, (0, 0)); blk.paste(ImageOps.flip(row), (0, th))
    out = Image.new('RGB', (w, h))
    for y in range(0, h, th * 2):
        for x in range(0, w, tw * 2):
            out.paste(blk, (x, y))
    return out


def circ(full, cx, cy, r, size=None):
    p = full.crop((cx - r, cy - r, cx + r, cy + r))
    m = Image.new('L', (8 * r, 8 * r), 0)
    ImageDraw.Draw(m).ellipse([4, 4, 8 * r - 5, 8 * r - 5], fill=255)
    m = m.resize(p.size, Image.LANCZOS)
    if size:
        p = p.resize((size, size), Image.LANCZOS); m = m.resize((size, size), Image.LANCZOS)
    return p, m


def caja(full, w, h, fill=(240, 232, 204)):
    """caja con el borde y las esquinas del recuadro de texto de la carta (9 trozos) y su pergamino dentro"""
    tb = full.crop(TB)
    tw, th = tb.size
    c, e = 12, 7            # esquina y grosor del borde
    # pergamino: el color del recuadro (sin las letras) con la textura suave del marco de la carta
    a = np.asarray(full.crop((TB[0] + 12, TB[1] + 14, TB[2] - 12, TB[3] - 12))).reshape(-1, 3).astype(float)
    lum = a.mean(axis=1)
    base = np.array(fill, dtype=float)
    tx = np.asarray(tiled(full.crop(TEX), w, h)).astype(float)
    dev = tx.mean(axis=2, keepdims=True) - tx.mean()
    grad = np.linspace(1.03, 0.95, h).reshape(h, 1, 1)
    out = Image.fromarray(np.clip(base * grad + dev * 0.25, 0, 255).astype('uint8'))
    def put(src, box, dst):
        out.paste(tb.crop(src).resize(box), dst)
    put((0, 0, c, c), (c, c), (0, 0)); put((tw - c, 0, tw, c), (c, c), (w - c, 0))
    put((0, th - c, c, th), (c, c), (0, h - c)); put((tw - c, th - c, tw, th), (c, c), (w - c, h - c))
    put((c, 0, tw - c, e), (w - 2 * c, e), (c, 0)); put((c, th - e, tw - c, th), (w - 2 * c, e), (c, h - e))
    put((0, c, e, th - c), (e, h - 2 * c), (0, c)); put((tw - e, c, tw, th - c), (e, h - 2 * c), (w - e, c))
    return out


def build(card, full, font):
    art = full.crop(ART)
    aw, ah = art.size
    W = aw + 2 * PAD
    H = round(W * 1160 / 800)               # misma proporcion que las cartas del juego
    BAR = H - (PAD + ah + 6 + PAD)
    im = Image.new('RGB', (W, H), PAL['marco'])
    im.paste(art, (PAD, PAD))
    by = PAD + ah + 6
    k = tipo(card, full)
    im.paste(barra(full, PAL['col'][k], aw, BAR), (PAD, by))
    d = ImageDraw.Draw(im)
    if k in ('magia', 'trampa'):
        bw, bh = int(W * 0.86), int(BAR * 0.40)
        x0, y0 = (W - bw) // 2, by + (BAR - bh) // 2
        im.paste(caja(full, bw, bh, PAL['caja_magia'] if k == 'magia' else PAL['caja_trampa']), (x0, y0))
        isz = int(W * 0.085)
        a, am = circ(full, 686, 104, 41, isz)
        im.paste(a, ((W - isz) // 2, y0 + (bh - isz) // 2), am)
        return im
    isz = int(W * 0.085)
    a, am = circ(full, 686, 104, 41, isz)
    im.paste(a, (W - PAD - isz - 8, by + int(BAR * 0.07)), am)
    lv = int(card.get('nivel') or 0)
    s = int(W * 0.062)
    sx0 = int(W / 2 - (lv * s) / 2)
    for i in range(lv):   # las estrellas de la propia carta, en fila al centro
        sp, sm = circ(full, int(STAR_R - 27 - i * STAR_W), 196, 27, s)
        im.paste(sp, (sx0 + i * s, by + int(BAR * 0.07) + (isz - s) // 2), sm)
    gap = int(W * 0.035)
    bw, bh = (W - 2 * PAD - 3 * gap) // 2, int(BAR * 0.42)
    y0 = by + int(BAR * 0.40)
    for j, v in enumerate((card.get('atk'), card.get('def'))):
        x0 = PAD + gap + j * (bw + gap)
        im.paste(caja(full, bw, bh, PAL['caja']), (x0, y0))
        tx = '?' if v is None or int(v) < 0 else str(int(v))
        bb = d.textbbox((0, 0), tx, font=font)
        d.text((x0 + (bw - (bb[2] - bb[0])) / 2 - bb[0], y0 + (bh - (bb[3] - bb[1])) / 2 - bb[1]), tx, font=font, fill=PAL['tinta'])
    return im


def reverso(W, H):
    # reverso del anime: oscuro con un ovalo apenas mas oscuro y borde rojizo
    im = Image.new('RGB', (W, H), (198, 92, 64))
    d = ImageDraw.Draw(im)
    b = int(W * 0.035)
    d.rectangle([b, b, W - b - 1, H - b - 1], fill=(82, 58, 38) if PAL is OSCURO else (122, 78, 44))
    rx, ry = int(W * 0.17), int(H * 0.21)
    d.ellipse([W // 2 - rx, H // 2 - ry, W // 2 + rx, H // 2 + ry], fill=(34, 66, 52) if PAL is OSCURO else (16, 14, 14))
    return im


def main():
    global PAL
    if '--claro' in sys.argv:
        sys.argv.remove('--claro')
        PAL = CLARO
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    aqui = os.path.dirname(os.path.abspath(__file__))
    by = {c['archivo']: c for c in json.load(open(os.environ.get('JOEY_JSON', os.path.join(aqui, 'cartas.json')), encoding='utf8'))}
    font = ImageFont.truetype(os.path.join(os.environ.get('JOEY_FONTS', os.path.join(aqui, 'fuentes')), 'Stone Serif Semibold.ttf'), 74)
    hd, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    n = 0
    for f in sorted(os.listdir(hd)):
        s = f[:-4]
        if f.endswith('.png') and s in by and by[s].get('clase') != 'otro':
            build(by[s], Image.open(os.path.join(hd, f)).convert('RGB').resize((800, 1160)), font).resize((800, 1160), Image.LANCZOS).save(os.path.join(out, f))
            n += 1
            if n % 50 == 0:
                print(n, 'cartas...')
    if n:
        w, h = Image.open(os.path.join(out, f)).size
        reverso(800, 1160).save(os.path.join(out, 'card_ura.png'))
    print('Listo:', n, 'cartas en', out)


if __name__ == '__main__':
    main()
