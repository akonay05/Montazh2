"""Кадрларды дайындау.
  python3 prep.py SRC_FRAMES MATTES OUT
SRC_FRAMES/f%04d.jpg  -> OUT/f%04d.jpg   (CapCut белгісі көрші қабырғамен жабылады)
MATTES/m%04d.png      -> OUT/c%04d.webp  (адамның ойығы, тақ кадрлар көршілерінен интерполяцияланады)
OUT/cuts.js           -> қай кадрлардың ойығы бар екені
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter

src, mdir, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
N = len([f for f in os.listdir(src) if f.endswith('.jpg')])

# feathered patch mask for the watermark area
BOX = (30, 30, 360, 150)           # region to cover
SHIFT = 380                        # copy wall from the right
pw, ph = BOX[2] - BOX[0], BOX[3] - BOX[1]
pm = Image.new('L', (pw, ph), 0)
pm.paste(255, (14, 14, pw - 14, ph - 14))
pm = pm.filter(ImageFilter.GaussianBlur(9))


# CapCut transition frames in the source (flash / red tint) -> replaced by clean neighbours
REPL = {**{i: 102 for i in range(104, 108)}, **{i: 112 for i in range(108, 112)},
        **{i: 340 for i in range(341, 347)}, **{i: 354 for i in range(347, 354)}}


def clean(i):
    im = Image.open(f'{src}/f{REPL.get(i, i):04d}.jpg').convert('RGB')
    patch = im.crop((BOX[0] + SHIFT, BOX[1], BOX[2] + SHIFT, BOX[3]))
    im.paste(patch, BOX[:2], pm)
    return im


masks = {int(f[1:5]) for f in os.listdir(mdir) if f.startswith('m')}


def mask(i):
    i = REPL.get(i, i)
    if i in masks:
        return np.asarray(Image.open(f'{mdir}/m{i:04d}.png').convert('L'), np.float32)
    if i - 1 in masks and i + 1 in masks:
        return (mask(i - 1) + mask(i + 1)) / 2
    return None


cuts = []
for i in range(N):
    im = clean(i)
    if not os.path.exists(f'{out}/f{i:04d}.jpg'):
        im.save(f'{out}/f{i:04d}.jpg', quality=94)
    m = mask(i)
    if m is not None:
        cuts.append(i)
        if not os.path.exists(f'{out}/c{i:04d}.webp'):
            a = Image.fromarray(np.clip(m, 0, 255).astype(np.uint8))
            rgba = im.copy(); rgba.putalpha(a)
            rgba.save(f'{out}/c{i:04d}.webp', quality=92, alpha_quality=100)
open(f'{out}/cuts.js', 'w').write('window.CUTS=' + json.dumps(cuts) + ';\n')
print(N, 'frames,', len(cuts), 'cutouts')
