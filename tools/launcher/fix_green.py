"""Clave verde de Joey HD aplicada a las imagenes base de PoC Data (joey/ y common/cursor/).
Solo Joey: en Yugi y Kaiba el verde puro tambien es parte del dibujo (fondos de la lista,
hologramas), y el port ya los muestra bien sin tocarlos.
Solo en imagenes que de verdad usan clave verde (>= 20 pixeles de verde puro: (0..16,240..255,0..48)
o (85,255,0)); dentro de ellas se quita tambien el verde mezclado de los bordes con la regla de Joey HD:
g >= 170 y g - max(r, b) > 110. Uso: fix_green.py <resources> [salida_parche]"""
import sys, glob, os, shutil
import numpy as np
from PIL import Image


def run(res, out=None):
  changed = []
  for f in sum((glob.glob(res + '/%s/**/*.png' % g, recursive=True) for g in ('joey',)), []) + glob.glob(res + '/common/cursor/*.png'):
      rel = os.path.relpath(f, res)
      if rel.split(os.sep)[0] in ('joey', 'yugi', 'kaiba') and rel.replace(os.sep, '/').split('/')[1:3] == ['duel', 'field']:
          continue
      im = Image.open(f).convert('RGBA'); a = np.array(im)
      r, g, b, al = [a[..., i].astype(int) for i in range(4)]
      pure = ((r <= 16) & (g >= 240) & (b <= 48)) | ((r == 85) & (g == 255) & (b == 0))
      if (pure & (al > 0)).sum() < 20:
          continue
      key = (g >= 170) & (g - np.maximum(r, b) > 110) & (al > 0)
      a[key] = [0, 0, 0, 0]
      Image.fromarray(a, 'RGBA').save(f)
      changed.append(rel)
      if out:
          os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
          shutil.copyfile(f, os.path.join(out, rel))
  print(len(changed)); print('\n'.join(changed[:200]))

  # Claves especiales de Joey HD (ui_assets.gd _custom_key): color del pixel (0,0) o un color fijo.
  CUSTOM = {"joey/list/page_font.png": None, "joey/list/get_font.png": None, "joey/list/get_symbol.png": None,
            "joey/deck_c/wakug_s_1.png": (212, 39, 255), "joey/duel/list/grave_box_jibu.png": (255, 255, 255),
            "joey/duel/effect/vija_skel.png": (0, 0, 255), "joey/duel/dialog/level.png": (0, 0, 255),
            "joey/duel/dialog/level2.png": (0, 0, 255)}
  for rel, kc in CUSTOM.items():
      f = os.path.join(res, rel)
      if not os.path.exists(f):
          continue
      a = np.array(Image.open(f).convert('RGBA'))
      if kc is None:
          kc = tuple(int(v) for v in a[0, 0, :3])
      d = np.abs(a[..., :3].astype(int) - np.array(kc)).max(axis=-1)
      a[(d <= 20)] = [0, 0, 0, 0]
      Image.fromarray(a, 'RGBA').save(f)
      print('clave especial:', rel, kc)
      if out:
          os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
          shutil.copyfile(f, os.path.join(out, rel))

  return changed


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
