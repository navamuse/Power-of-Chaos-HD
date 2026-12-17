"""Clave verde de Joey HD aplicada a las imagenes base de PoC Data (joey/ y common/cursor/).
Solo en imagenes que de verdad usan clave verde (>= 20 pixeles de verde puro: (0..16,240..255,0..48)
o (85,255,0)); dentro de ellas se quita tambien el verde mezclado de los bordes con la regla de Joey HD:
g >= 170 y g - max(r, b) > 110. Uso: fix_green.py <resources> [salida_parche]"""
import sys, glob, os, shutil
import numpy as np
from PIL import Image
res = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None
changed = []
for f in glob.glob(res + '/joey/**/*.png', recursive=True) + glob.glob(res + '/common/cursor/*.png'):
    rel = os.path.relpath(f, res)
    if rel.startswith('joey/duel/field/'):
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
