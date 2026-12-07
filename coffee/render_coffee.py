"""Coffee DTX reels: talking-head edit in the style of the reference video.

Style (from the reference):
  * top pill badge, top-right counter pill, thin progress bar
  * subtitles: small white line + big condensed UPPERCASE key words, revealed word by word
  * full-screen maroon inserts ("-15 КГ") and a checklist layout
    (video shrinks into a rounded card, habits tick off 0/4 -> 4/4)
  * punch-in zooms on the talking head, whoosh / tick sound effects, soft music bed

Usage:
  python3 coffee/render_coffee.py SRC.mov [--out out/coffee_reels.mp4] [--preview SECONDS]
"""
import argparse, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('--out', default='out/coffee_reels.mp4')
ap.add_argument('--music', default='bed', help="'bed' = built-in beat, 'none' = voice + sfx only, or a path to your own track")
ap.add_argument('--preview', type=float); ap.add_argument('--stills', help='comma separated times -> png only')
args = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FONT = lambda n: os.path.join(ROOT, 'fonts', n)
W, H, FPS = 1080, 1920, 30
SRC_DUR = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', args.src]))
DUR = args.preview or SRC_DUR
NF = int(DUR * FPS)

# ------------------------------------------------------------------ palette / fonts
MAROON_D = (20, 5, 9); MAROON_G = (88, 18, 32)
PILL_FILL = (62, 14, 24, 235); PILL_EDGE = (190, 110, 120, 200)
ITEM_FILL = (76, 19, 30, 240); ITEM_EDGE = (160, 78, 90, 220)
WHITE = (255, 255, 255)
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONT(name), size)
    return _fc[k]
BIG = lambda s: font('Oswald.ttf', s)
SEMI = lambda s: font('Inter-600.ttf', s)
MED = lambda s: font('Inter-500.ttf', s)

# ------------------------------------------------------------------ script (times from whisper word timestamps)
# each chunk: small words [(text, t)], big words [(TEXT, t)], start, end
CHUNKS = [
    ([('Бір', 0.0), ('айда', 0.35)], [], 0.0, 0.72),
    ([('салмақ', 2.04), ('тастау', 2.32), ('үшін', 2.64)], [('FUNBODY', 2.98), ('КОФЕСІН', 3.70)], 2.04, 4.32),
    ([('іше', 4.32), ('отырып,', 4.56)], [], 4.32, 5.08),
    ([('мына', 5.08), ('істерді', 5.52)], [('ӘДЕТКЕ', 6.26)], 5.08, 6.94),
    ([('айналдырар', 6.94), ('едім.', 7.58)], [], 6.94, 8.70),
    ([('Майлы', 8.84), ('тамақтарды', 9.36), ('мүлдем', 10.10)], [('АЗАЙТАР', 10.58), ('ЕДІМ', 11.24)], 8.84, 11.58),
    ([('Күнделікті', 11.58)], [('ЖҮРУДІ', 12.46)], 11.58, 12.98),
    ([('әдетке', 12.98), ('айналдыратын', 13.54), ('едім.', 14.34)], [], 12.98, 15.55),
    ([('Суды', 15.70)], [('КӨП', 16.74), ('МӨЛШЕРДЕ', 17.40)], 15.70, 17.80),
    ([('ішіп', 17.80), ('отыратын', 18.10), ('едім.', 18.52)], [], 17.80, 19.20),
    ([('Тәттілерден', 19.20), ('мүлдем', 20.16)], [('БАС', 20.84), ('ТАРТАТЫН', 21.10), ('ЕДІМ', 21.54)], 19.20, 21.86),
    ([('Ал', 21.86), ('сіз', 22.84), ('арықтау', 23.24), ('үшін', 23.76)], [('ҚАНДАЙ', 23.96), ('ӘДЕТТЕРДІ', 24.44)], 21.86, 25.00),
    ([('қолданар', 25.00)], [('ЕДІҢІЗ?', 25.45)], 25.00, 99),
]
HABITS = ['Майлы тамақты азайту', 'Күнделікті жүру', 'Суды көп ішу', 'Тәттіден бас тарту']
TICK = [10.58, 12.46, 16.74, 20.84]          # when each habit gets its check mark
APPEAR = [8.84, 11.58, 15.70, 19.20]         # when each habit is first mentioned
INSERT = (0.72, 2.04)                          # full-screen "-15 КГ"
CARD = [(5.08, 11.58), (19.20, 21.86)]         # checklist layout windows
TR = 0.32                                      # card transition length
PUNCH = {1: 1.10, 3: 1.0, 5: 1.08, 6: 1.14, 7: 1.0, 8: 1.12, 9: 1.0, 11: 1.06, 12: 1.16}

ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * min(max(x, 0), 1))
def out_back(x):
    x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ------------------------------------------------------------------ static layers
def maroon_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.zeros((H, W), np.float32)
    for cx, cy, r, a in [(260, 520, 700, .85), (880, 1450, 650, .6), (540, 1000, 1100, .25)]:
        g += a * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r * r))
    g = np.clip(g, 0, 1)[..., None]
    img = np.array(MAROON_D, np.float32) * (1 - g) + np.array(MAROON_G, np.float32) * g
    img *= (1 - 0.55 * np.clip((y - 1500) / 420, 0, 1))[..., None]   # darker bottom
    img += np.random.default_rng(1).normal(0, 2.2, img.shape)        # grain, kills banding
    return np.clip(img, 0, 255).astype(np.uint8)
BG = maroon_bg()

def text_grad():  # darkening behind subtitles on the full-frame video
    y = np.arange(H, dtype=np.float32)
    a = np.clip((y - 930) / 380, 0, 1) ** 1.3 * 0.62
    a += np.clip((330 - y) / 330, 0, 1) * 0.28
    return a[:, None, None]
GRAD = text_grad()

_sc = {}
def sprite(txt, fnt, color=WHITE, shadow=0.55, blur=9):
    """text with soft drop shadow -> RGBA image (cached)"""
    k = (txt, id(fnt), color, shadow)
    if k in _sc: return _sc[k]
    bb = fnt.getbbox(txt); pad = 30; asc, desc = fnt.getmetrics()   # fixed line metrics -> words share a baseline
    w, h = bb[2] - bb[0] + 2 * pad, asc + desc + 2 * pad
    t = Image.new('RGBA', (w, h)); ImageDraw.Draw(t).text((pad - bb[0], pad), txt, font=fnt, fill=color)
    if shadow:
        a = t.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * shadow))
        s = Image.new('RGBA', (w, h), (0, 0, 0, 0)); s.putalpha(a)
        s = Image.alpha_composite(Image.new('RGBA', (w, h)), s.transform((w, h), Image.AFFINE, (1, 0, 0, 0, 1, -4)))
        t = Image.alpha_composite(s, t)
    _sc[k] = (t, pad)
    return _sc[k]

def paste(layer, spr, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.01: return
    if abs(scale - 1) > 0.01:
        spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.BICUBIC)
    if alpha < 0.99:
        spr = spr.copy(); spr.putalpha(spr.split()[3].point(lambda v: int(v * alpha)))
    layer.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))

# ------------------------------------------------------------------ subtitle layout (precomputed per chunk)
SMALL_Y, BIG_Y, MAXW = 1182, 1300, 930
def layout(chunk):
    small, big, s, e = chunk
    res = []
    if small:
        f = SEMI(52); sp = f.getlength(' ')
        lines, cur = [], []
        for w in small:
            test = cur + [w]
            if cur and sum(f.getlength(x[0]) for x in test) + sp * (len(test) - 1) > MAXW: lines.append(cur); cur = [w]
            else: cur = test
        lines.append(cur)
        for li, line in enumerate(lines):
            y = SMALL_Y - (len(lines) - 1 - li) * 66 - (0 if big else -40)
            tw = sum(f.getlength(x[0]) for x in line) + sp * (len(line) - 1); x = W / 2 - tw / 2
            for txt, t in line:
                wl = f.getlength(txt); res.append(('s', txt, f, x + wl / 2, y, t)); x += wl + sp
    if big:
        size = 128
        while True:
            f = BIG(size); sp = f.getlength(' ') * 0.9
            tw = sum(f.getlength(x[0]) for x in big) + sp * (len(big) - 1)
            if tw <= MAXW or size <= 70: break
            size -= 4
        x = W / 2 - tw / 2; y = BIG_Y if small else BIG_Y - 50
        for txt, t in big:
            wl = f.getlength(txt); res.append(('b', txt, f, x + wl / 2, y, t)); x += wl + sp
    return res
LAYOUTS = [layout(c) for c in CHUNKS]

def draw_subs(layer, t):
    for ci, c in enumerate(CHUNKS):
        if not (c[2] - 0.05 <= t < c[3]): continue
        if INSERT[0] <= t < INSERT[1]: continue
        out_a = min(1, (c[3] - t) / 0.08)
        for kind, txt, f, x, y, wt in LAYOUTS[ci]:
            p = (t - wt + 0.04) / (0.14 if kind == 's' else 0.2)
            if p <= 0: continue
            if kind == 's':
                paste(layer, sprite(txt, f)[0], x, y + 10 * (1 - ease(p)), min(1, p) * out_a)
            else:
                paste(layer, sprite(txt, f, shadow=0.6, blur=12)[0], x, y + 24 * (1 - ease(p)),
                      (0.25 + 0.75 * min(1, p)) * out_a, 0.92 + 0.08 * out_back(p))

# ------------------------------------------------------------------ UI pieces
def pill(layer, cx, cy, txt, fnt, pad_x=30, h=64, dot=None, alpha=1.0, fill=PILL_FILL):
    tw = fnt.getlength(txt) + (28 if dot else 0); w = tw + 2 * pad_x
    L = Image.new('RGBA', (int(w) + 8, h + 8)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((4, 4, 4 + w, 4 + h), radius=h // 2, fill=fill, outline=PILL_EDGE, width=2)
    x = 4 + pad_x
    if dot: d.ellipse((x, 4 + h / 2 - 8, x + 16, 4 + h / 2 + 8), fill=dot); x += 28
    bb = fnt.getbbox('Ag'); d.text((x, 4 + h / 2 - (bb[1] + bb[3]) / 2), txt, font=fnt, fill=WHITE)
    paste(layer, L, cx, cy, alpha)
    return w

def check_icon(d, cx, cy, r, done, k=1.0):
    if not done:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(150, 120, 125), width=3); return
    r2 = r * k
    d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(250, 244, 236))
    if k > 0.6:
        pts = [(cx - r * .45, cy + r * .02), (cx - r * .1, cy + r * .38), (cx + r * .5, cy - r * .35)]
        d.line(pts, fill=(60, 14, 22), width=max(3, int(r * .22)), joint='curve')

CARD_R = (111, 421, 111 + 357, 421 + 636)      # video card in checklist layout
LIST_X, LIST_W = 500, 512
def draw_checklist(layer, t, a):
    if a <= 0.01: return
    L = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(L)
    win = 0 if t < 15 else 1
    shown = [i for i in range(4) if (t >= APPEAR[i] - 0.05) and (win == 1 or i == 0)]
    done = sum(1 for i in range(4) if t >= TICK[i])
    if win == 1: shown = list(range(4)) if t >= APPEAR[3] - 0.05 else [0, 1, 2]
    # header
    d.rounded_rectangle((LIST_X, 421, LIST_X + LIST_W, 505), radius=14, fill=(12, 6, 8, 215))
    hf = SEMI(48); ht = f'{done} / 4'
    d.text((LIST_X + LIST_W / 2 - hf.getlength(ht) / 2, 463 - (hf.getbbox(ht)[1] + hf.getbbox(ht)[3]) / 2), ht, font=hf,
           fill=(255, 255, 255) if done else (160, 150, 152))
    for i in range(4):
        y0 = 531 + i * 120
        if i not in shown:
            if win == 0 and i == 0 and t < APPEAR[0]:   # ghost placeholder like the reference
                d.rounded_rectangle((LIST_X, y0, LIST_X + LIST_W, y0 + 98), radius=16, fill=(40, 12, 18, 120), outline=(90, 40, 48, 120), width=2)
                check_icon(d, LIST_X + 48, y0 + 49, 20, False)
            continue
        ap_ = 1 if win == 1 and i < 3 else ease((t - APPEAR[i]) / 0.3)
        off = int(60 * (1 - ap_))
        ticked = t >= TICK[i]; k = out_back((t - TICK[i]) / 0.25) if ticked else 0
        box = Image.new('RGBA', (LIST_W + 10, 108)); bd = ImageDraw.Draw(box)
        fill = ITEM_FILL if ticked else (44, 13, 19, 230)
        bd.rounded_rectangle((4, 4, LIST_W + 4, 102), radius=16, fill=fill, outline=ITEM_EDGE if ticked else (95, 45, 52), width=2)
        check_icon(bd, 52, 53, 21, ticked, max(k, 0.01))
        size = 38
        while MED(size).getlength(HABITS[i]) > LIST_W - 100 and size > 32: size -= 1
        f = MED(size); bb = f.getbbox('Ағ')
        bd.text((88, 53 - (bb[1] + bb[3]) / 2), HABITS[i], font=f, fill=(255, 255, 255) if ticked else (175, 160, 162))
        if ap_ < 1: box.putalpha(box.split()[3].point(lambda v: int(v * ap_)))
        L.alpha_composite(box, (LIST_X - 4 + off, y0 - 4))
    if a < 0.99: L.putalpha(L.split()[3].point(lambda v: int(v * a)))
    layer.alpha_composite(L)

def draw_insert(layer, t):
    p = (t - INSERT[0]); e = INSERT[1] - t
    a = min(1, e / 0.08)
    paste(layer, sprite('бір айда', SEMI(64), shadow=0)[0], W / 2, 760, min(1, p / 0.15) * a)
    paste(layer, sprite('−15 КГ', BIG(330), shadow=0.5, blur=20)[0], W / 2, 975, min(1, p / 0.12) * a, 1.25 - 0.25 * out_back(p / 0.35))
    paste(layer, sprite('Coffee DTX-пен', MED(46), (235, 200, 205), shadow=0)[0], W / 2, 1210, min(1, max(0, p - 0.35) / 0.2) * a)

def draw_comment(layer, t):
    t0 = 25.0
    if t < t0: return
    p = ease((t - t0) / 0.35)
    y = 1585 + 70 * (1 - p)
    L = Image.new('RGBA', (W, 300)); d = ImageDraw.Draw(L)
    x0, x1 = 170, 910
    lab = MED(32)
    d.polygon([(x0 + 8, 34), (x0 + 30, 26), (x0 + 22, 48)], fill=(255, 255, 255))   # small arrow icon
    d.text((x0 + 42, 22), 'Пікірге жазыңыз', font=lab, fill=WHITE)
    d.rounded_rectangle((x0, 72, x1, 148), radius=38, fill=(18, 12, 14, 225), outline=(120, 100, 104), width=2)
    msg = 'Менің әдетім — '; n = int(max(0, t - t0 - 0.35) / 0.05)
    typed = msg[:n]; f = MED(36); bb = f.getbbox('Ағ')
    d.text((x0 + 34, 110 - (bb[1] + bb[3]) / 2), typed, font=f, fill=WHITE)
    if int(t * 2.2) % 2 == 0:
        cx = x0 + 36 + f.getlength(typed); d.line((cx, 92, cx, 128), fill=WHITE, width=3)
    d.ellipse((x1 - 64, 82, x1 - 10, 136), fill=(200, 45, 70))
    d.polygon([(x1 - 46, 96), (x1 - 22, 109), (x1 - 46, 122), (x1 - 40, 109)], fill=WHITE)
    if p < 1: L.putalpha(L.split()[3].point(lambda v: int(v * p)))
    layer.alpha_composite(L, (0, int(y - 110)))

def draw_hud(layer, t, card_a):
    pill(layer, W / 2, 270, 'Арықтаудың 4 әдеті', MED(36))
    done = sum(1 for x in TICK if t >= x)
    if t >= APPEAR[0] and card_a < 0.5:
        pill(layer, 870, 380, f'{done} / 4', SEMI(46), h=70, dot=(220, 40, 60), pad_x=26)
    # progress bar
    d = ImageDraw.Draw(layer); x0, x1, y = 194, 886, 1535
    if t < 25.0:
        d.rounded_rectangle((x0, y - 3, x1, y + 3), radius=3, fill=(255, 255, 255, 80))
        d.rounded_rectangle((x0, y - 3, x0 + (x1 - x0) * t / SRC_DUR, y + 3), radius=3, fill=(255, 255, 255, 240))

# ------------------------------------------------------------------ video frame compositing
def card_amount(t):
    for s, e in CARD:
        if s - TR / 2 <= t < e + TR / 2:
            return ease((t - (s - TR / 2)) / TR) * ease(((e + TR / 2) - t) / TR)
    return 0.0

def punch(t):
    z = 1.0
    for ci, c in enumerate(CHUNKS):
        if c[2] <= t: z = PUNCH.get(ci, z)
    return z

_mask_cache = {}
def round_mask(w, h, r):
    k = (w, h, r)
    if k not in _mask_cache:
        m = Image.new('L', (w, h)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
        _mask_cache[k] = m
    return _mask_cache[k]

def compose(frame, t):
    ca = card_amount(t)
    z = punch(t) * (1 + 0.012 * math.sin(t * 0.7)) * (1 - ca) + 1.0 * ca
    img = Image.fromarray(frame)
    if z > 1.001:   # zoom around upper body / face
        cw, ch = W / z, H / z; cx, cy = W / 2, 760
        l = min(max(cx - cw / 2, 0), W - cw); tp = min(max(cy - ch / 2, 0), H - ch)
        img = img.resize((W, H), Image.BICUBIC, box=(l, tp, l + cw, tp + ch))
    insert = INSERT[0] <= t < INSERT[1]
    if ca < 0.001 and not insert:
        arr = np.asarray(img, np.float32) * (1 - GRAD)
        canvas = Image.fromarray(arr.astype(np.uint8)).convert('RGBA')
    else:
        canvas = Image.fromarray(BG).convert('RGBA')
        if not insert:
            x0 = CARD_R[0] * ca; y0 = CARD_R[1] * ca
            x1 = W + (CARD_R[2] - W) * ca; y1 = H + (CARD_R[3] - H) * ca
            w, h = int(x1 - x0), int(y1 - y0)
            v = img.resize((w, h), Image.BILINEAR)
            arr = np.asarray(v, np.float32) * (1 - GRAD[int(y0):int(y0) + h] * (1 - ca))
            v = Image.fromarray(arr.astype(np.uint8)).convert('RGBA')
            r = int(4 + 32 * ca)
            canvas.paste(v, (int(x0), int(y0)), round_mask(w, h, r))
            if ca > 0.3:
                ImageDraw.Draw(canvas).rounded_rectangle((x0, y0, x0 + w - 1, y0 + h - 1), radius=r,
                                                       outline=(255, 255, 255, int(110 * ca)), width=2)
    layer = Image.new('RGBA', (W, H))
    if insert: draw_insert(layer, t)
    draw_checklist(layer, t, max(0, (ca - 0.4) / 0.6))
    draw_hud(layer, t, ca)
    draw_subs(layer, t)
    draw_comment(layer, t)
    canvas.alpha_composite(layer)
    return np.asarray(canvas.convert('RGB'))

# ------------------------------------------------------------------ audio: music bed + sfx
def build_audio(path):
    SR = 48000; n = int((SRC_DUR + 1) * SR); out = np.zeros(n); rng = np.random.default_rng(7)
    def add(t0, sig, gain):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if i < n: out[i:j] += sig[:j - i] * gain
    tt = lambda d: np.arange(int(d * SR)) / SR
    bpm = 100; beat = 60 / bpm
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]   # Am F C G
    music = np.zeros(n)
    def madd(t0, sig, g):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if i < n: music[i:j] += sig[:j - i] * g
    b = 0
    while b * beat < SRC_DUR + 1:
        t0 = b * beat
        if b % 4 == 0:
            ch = chords[(b // 4) % 4]; x = tt(4 * beat); env = np.minimum(1, x / 0.4) * np.exp(-x * 0.35)
            pad = sum(np.sin(2 * np.pi * f(m) * x) + 0.3 * np.sin(4 * np.pi * f(m) * x) for m in ch) * env
            madd(t0, pad, 0.10)
            madd(t0, np.sin(2 * np.pi * f(ch[0] - 12) * x) * env, 0.16)
        if b % 2 == 0:  # kick
            x = tt(0.35); madd(t0, np.sin(2 * np.pi * (45 + 90 * np.exp(-x * 25)) * x) * np.exp(-x * 9), 0.55)
        else:           # soft snap
            x = tt(0.18); madd(t0, rng.normal(0, 1, len(x)) * np.exp(-x * 28), 0.10)
        for k in (0, 0.5):  # hats
            x = tt(0.05); hat = np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 90); madd(t0 + k * beat, hat, 0.05)
        b += 1
    music *= 0.5
    fade = np.ones(n); m = int(0.8 * SR); e = int(SRC_DUR * SR)
    fade[e - m:e] = np.linspace(1, 0, m); fade[e:] = 0
    if args.music == 'bed': out += music * fade
    def whoosh(t0):
        x = tt(0.45); nz = rng.normal(0, 1, len(x))
        k = np.exp(-((x - 0.22) / 0.11) ** 2)
        sm = np.convolve(nz, np.ones(9) / 9, 'same')   # crude low-pass
        add(t0 - 0.22, sm * k, 0.35)
    def tick(t0):
        x = tt(0.12); add(t0, (np.sin(2 * np.pi * 1350 * x) + 0.5 * np.sin(2 * np.pi * 2000 * x)) * np.exp(-x * 45), 0.22)
    whoosh(INSERT[0]); whoosh(INSERT[1])
    for s, e in CARD: whoosh(s); whoosh(e)
    for x in TICK: tick(x)
    whoosh(25.0)
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())

# ------------------------------------------------------------------ main
def frames():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', args.src, '-t', str(DUR), '-vf', f'scale={W}:{H},fps={FPS}',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last = None
    for i in range(NF):
        buf = p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3: last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield i, last
    p.stdout.close(); p.wait()

if args.stills:
    want = [float(x) for x in args.stills.split(',')]
    os.makedirs(os.path.join(ROOT, 'out', 'stills'), exist_ok=True)
    for i, fr in frames():
        t = i / FPS
        for wt in want:
            if abs(t - wt) < 0.5 / FPS:
                Image.fromarray(compose(fr, t)).save(os.path.join(ROOT, 'out', 'stills', f'{wt:05.2f}.png'))
    raise SystemExit

os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
tmp_audio = os.path.abspath(args.out) + '.bed.wav'
RNN = os.path.relpath(os.path.join(ROOT, 'assets', 'rnnoise', 'sh.rnnn'))   # speech denoiser model (RNNoise)
if args.music not in ('bed', 'none'):   # own track: trimmed, faded, ducked under the voice
    EXT_IN = ['-i', args.music]
    EXT_MIX = (f'[3:a]aresample=48000,atrim=0:{DUR},afade=t=out:st={DUR - 1.2}:d=1.2,volume=0.28[m];'
               '[v]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[md];'
               '[v1][b][md]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.85:level=false[a]')
else:
    EXT_IN = []; EXT_MIX = '[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.85:level=false[a]'
build_audio(tmp_audio)
GRAPH = ('[1:a]aresample=48000,highpass=f=80,arnndn=m=' + RNN + ':mix=0.95,afftdn=nr=12:nf=-50:tn=1,'
         'agate=threshold=0.02:ratio=3:attack=5:release=200:range=0.1,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,'
         'loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[v];[2:a]volume=0.55[b];' + EXT_MIX)
GRAPH = GRAPH.replace('[1:a]', '[0:a]').replace('[2:a]', '[1:a]').replace('[3:a]', '[2:a]')
mix_wav = os.path.abspath(args.out) + '.mix.wav'
# audio is rendered on its own first: mixing it inside the piped video encode cut its tail off
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.src, '-i', tmp_audio] + EXT_IN +
               ['-filter_complex', GRAPH, '-map', '[a]', '-t', str(DUR), '-ar', '48000', mix_wav], check=True)
enc = subprocess.Popen([
    'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', mix_wav, '-map', '0:v', '-map', '1:a', '-t', str(DUR),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)
for i, fr in frames():
    enc.stdin.write(compose(fr, i / FPS).tobytes())
    if i % 90 == 0: print(f'{i / FPS:5.1f}s / {DUR:.1f}s', flush=True)
enc.stdin.close(); enc.wait(); os.remove(tmp_audio); os.remove(mix_wav)
print('done ->', args.out)
