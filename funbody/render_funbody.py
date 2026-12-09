"""Funbody coffee reel: pause cuts + glass widgets + kallaway split + timeline + word-synced subtitles.

Usage:
  python3 funbody/render_funbody.py SOURCE.mov [--preview SECONDS] [--still T ...]
Output: out/funbody_reel.mp4 (1080x1920, 30fps, Instagram 9:16), out/funbody_subtitles.srt
"""
import argparse, math, os, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('--preview', type=float); ap.add_argument('--still', type=float, nargs='*')
ap.add_argument('--out', default=os.path.join(ROOT, 'out/funbody_reel.mp4'))
args = ap.parse_args()
TMP = os.path.join(ROOT, 'out/_funbody_tmp'); os.makedirs(TMP, exist_ok=True)

# ---------------------------------------------------------------- cuts (source seconds) -------
KEEP = [(0.00, 8.00), (9.02, 11.74), (12.02, 14.64), (16.30, 18.94), (19.42, 21.90), (22.38, 26.10)]
STARTS = np.cumsum([0] + [b - a for a, b in KEEP]).tolist()
SPEECH_END = STARTS[-1]
TAIL = 2.6
DUR = SPEECH_END + TAIL
def src2out(t):
    for (a, b), s in zip(KEEP, STARTS):
        if a - 0.3 <= t <= b + 0.3: return s + min(max(t, a), b) - a
    raise ValueError(t)

# ---------------------------------------------------------------- words (corrected text) ------
# (text, src_start, src_end); timings from Whisper, text corrected by hand
WORDS = [
 ('Бір', 0.00, .66), ('айда', .66, 1.04), ('15 кг', 1.04, 2.20), ('салмақ', 2.20, 2.46), ('тастау', 2.46, 2.72), ('үшін', 2.72, 3.24),
 ('Funbody', 3.24, 3.88), ('кофесін', 3.88, 4.50), ('іше', 4.50, 4.84), ('отырып,', 4.84, 5.30),
 ('мына', 5.30, 5.78), ('істерді', 5.78, 6.54), ('әдетке', 6.54, 7.12), ('айналдырар', 7.12, 7.68), ('едім.', 7.68, 8.0),
 ('Майлы', 9.18, 9.46), ('тамақты', 9.46, 9.90), ('жеуді', 9.90, 10.40), ('мүлдем', 10.40, 10.88), ('азайтар', 10.88, 11.40), ('едім.', 11.40, 11.74),
 ('Күнделікті', 12.08, 12.60), ('жүруді', 12.60, 13.22), ('әдетке', 13.22, 13.88), ('айналдыратын', 13.88, 14.50), ('едім.', 14.50, 14.64),
 ('Суды', 16.34, 16.96), ('көп', 16.96, 17.50), ('мөлшерде', 17.50, 18.02), ('ішіп', 18.02, 18.28), ('отыратын', 18.28, 18.68), ('едім.', 18.68, 18.94),
 ('Тәтті', 19.50, 19.86), ('жеуден', 19.86, 20.36), ('мүлдем', 20.36, 21.00), ('бас', 21.00, 21.36), ('тартатын', 21.36, 21.66), ('едім.', 21.66, 21.90),
 ('Ал', 22.42, 22.80), ('сіз', 22.80, 23.42), ('арықтау', 23.42, 23.96), ('үшін', 23.96, 24.16),
 ('қандай', 24.16, 24.56), ('әдеттерді', 24.56, 25.16), ('қолданатын', 25.16, 25.70), ('едіңіз?', 25.70, 26.10),
]
WORDS = [(w, src2out(a), src2out(b)) for w, a, b in WORDS]
# chunks: (first word idx, last word idx, accent word idxs)  -> pre line / accent line / post line
CHUNKS = [(0, 5, {2}), (6, 9, {6}), (10, 14, {12}), (15, 20, {18, 19}), (21, 25, {22}),
          (26, 31, {27, 28}), (32, 37, {34, 35, 36}), (38, 41, {40, 41}), (42, 45, {42, 43})]
def T(i): return WORDS[i][1]

# ---------------------------------------------------------------- style -----------------------
FONT = os.path.join(ROOT, 'fonts/Montserrat.ttf')
SYM = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_fc = {}
def font(size, weight='Bold'):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); _fc[k] = f
    return _fc[k]
PURPLE = (176, 120, 255); PURPLE_D = (110, 58, 220); LILAC = (214, 180, 255)
WHITE = (255, 255, 255); RED = (255, 84, 112)

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x):  # overshoot pop
    x = min(max(x, 0), 1); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, a, d=.35): return min(max((t - a) / d, 0), 1)

# background: dark violet gradient with soft glows (like the reference, in brand purple)
def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32) + np.array([11, 8, 16], np.float32)
    for cx, cy, r, col, k in [(.22, .74, 520, (120, 50, 210), .42), (.88, .18, 480, (160, 90, 255), .22), (.5, .45, 800, (50, 25, 90), .18)]:
        d = np.exp(-(((x - cx * W) ** 2 + (y - cy * H) ** 2) / (2 * r * r)))
        img += d[..., None] * np.array(col, np.float32) * k
    noise = np.random.default_rng(1).normal(0, 3, (H, W, 1))
    return Image.fromarray(np.clip(img + noise, 0, 255).astype(np.uint8))
BG = make_bg()
BG_BLUR = BG.filter(ImageFilter.GaussianBlur(30))

def rmask(w, h, r):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); return m

def glass(canvas, box, r=34, alpha=1.0, tint=(255, 255, 255)):
    """frosted glass panel: blurred backdrop + light tint + border + top highlight + shadow"""
    x0, y0, x1, y1 = [int(v) for v in box]; w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4 or alpha <= 0: return
    pad = 40
    # shadow
    sh = Image.new('L', (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 14, pad + w, pad + h + 14], r, fill=int(140 * alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas.paste((0, 0, 0), (x0 - pad, y0 - pad), sh)
    # blurred backdrop
    reg = canvas.crop((x0, y0, x1, y1))
    small = reg.resize((max(w // 6, 1), max(h // 6, 1)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    reg = small.resize((w, h), Image.BILINEAR)
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # vertical sheen
    g = np.linspace(46, 14, h).astype(np.uint8)
    sheen = Image.fromarray(np.repeat(g[:, None], w, 1), 'L')
    tintimg = Image.new('RGBA', (w, h), tint + (0,)); tintimg.putalpha(sheen)
    reg = Image.alpha_composite(reg.convert('RGBA'), Image.new('RGBA', (w, h), (20, 14, 34, 70)))
    reg = Image.alpha_composite(reg, tintimg)
    d.rounded_rectangle([0, 0, w - 1, h - 1], r, outline=(255, 255, 255, 70), width=2)
    d.line([(r, 2), (w - r, 2)], fill=(255, 255, 255, 120), width=2)
    reg = Image.alpha_composite(reg, lay)
    m = rmask(w, h, r)
    if alpha < 1: m = m.point(lambda v: int(v * alpha))
    canvas.paste(reg.convert('RGB'), (x0, y0), m)

def text(d, xy, s, size, fill=WHITE, weight='Bold', anchor='la', **kw):
    d.text(xy, s, font=font(size, weight), fill=fill, anchor=anchor, **kw)

def glow_text(canvas, xy, s, size, col=PURPLE, weight='Black', anchor='mm', strength=1.0):
    lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text(xy, s, font=font(size, weight), fill=col + (255,), anchor=anchor)
    gl = lay.filter(ImageFilter.GaussianBlur(26))
    a = np.array(gl); a[..., 3] = np.clip(a[..., 3] * 1.6 * strength, 0, 255).astype(np.uint8)
    canvas.paste(Image.fromarray(a), (0, 0), Image.fromarray(a))
    canvas.paste(lay, (0, 0), lay)

def check_badge(canvas, cx, cy, r, kind, p=1.0, col=None):
    if p <= 0: return
    rr = r * back(p)
    d = ImageDraw.Draw(canvas, 'RGBA')
    col = col or (RED if kind == 'x' else PURPLE)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
    k = rr / r
    if kind == 'v':
        d.line([(cx - 9 * k, cy + 1 * k), (cx - 2 * k, cy + 8 * k), (cx + 10 * k, cy - 7 * k)], fill=WHITE, width=max(int(5 * k), 1), joint='curve')
    else:
        d.line([(cx - 7 * k, cy - 7 * k), (cx + 7 * k, cy + 7 * k)], fill=WHITE, width=max(int(5 * k), 1))
        d.line([(cx - 7 * k, cy + 7 * k), (cx + 7 * k, cy - 7 * k)], fill=WHITE, width=max(int(5 * k), 1))

# ---------------------------------------------------------------- icons (drawn) ---------------
def icon(d, kind, cx, cy, s, col=WHITE):
    if kind == 'fat':      # fries
        for k, ox in enumerate((-.45, -.15, .15, .45)):
            d.rectangle([cx + ox * s - s * .1, cy - s * (.9 - .12 * (k % 2)), cx + ox * s + s * .1, cy], fill=(255, 205, 80))
        d.polygon([(cx - s * .75, cy - s * .2), (cx + s * .75, cy - s * .2), (cx + s * .55, cy + s * .8), (cx - s * .55, cy + s * .8)], fill=RED)
    elif kind == 'walk':   # footsteps
        for ox, oy in [(-.35, .25), (.35, -.25)]:
            x, y = cx + ox * s, cy + oy * s
            d.ellipse([x - s * .22, y - s * .42, x + s * .22, y + s * .2], fill=col)
            d.ellipse([x - s * .16, y + s * .26, x + s * .16, y + s * .5], fill=col)
    elif kind == 'water':  # drop
        pts = []
        for a in np.linspace(0, 2 * math.pi, 40):
            r = s * .62; x = cx + r * math.sin(a) * .85; y = cy + s * .25 + r * math.cos(a) * .8
            pts.append((x, y))
        d.polygon([(cx, cy - s * .85)] + [p for p in pts if p[1] > cy - s * .1], fill=(120, 190, 255))
    elif kind == 'sweet':  # cake slice
        d.polygon([(cx - s * .8, cy + s * .5), (cx + s * .8, cy + s * .5), (cx + s * .8, cy - s * .2), (cx - s * .8, cy + s * .05)], fill=(255, 170, 200))
        d.line([(cx - s * .8, cy + s * .15), (cx + s * .8, cy - .02 * s)], fill=WHITE, width=4)
        d.ellipse([cx + s * .35, cy - s * .55, cx + s * .65, cy - s * .25], fill=RED)
    elif kind == 'cup':
        d.rounded_rectangle([cx - s * .6, cy - s * .45, cx + s * .4, cy + s * .55], 10, fill=col)
        d.arc([cx + s * .15, cy - s * .25, cx + s * .8, cy + s * .3], -90, 90, fill=col, width=6)
        for ox in (-.3, 0):
            d.arc([cx + ox * s - 8, cy - s * 1.05, cx + ox * s + 8, cy - s * .6], 90, 270, fill=col, width=4)

HABITS = [('fat', 'Майлы тамақ', 'азайту'), ('walk', 'Күнделікті жүру', 'әдет'), ('water', 'Көп су ішу', '2 л / күн'), ('sweet', 'Тәтті', 'бас тарту')]

# ---------------------------------------------------------------- source video ---------------
def prepare_cut():
    v = os.path.join(TMP, 'cut.mp4'); a = os.path.join(TMP, 'cut.wav')
    if os.path.exists(v) and os.path.exists(a): return v, a
    fc = []
    for i, (s, e) in enumerate(KEEP):
        fc.append(f'[0:v]trim={s}:{e},setpts=PTS-STARTPTS,scale={W}:{H},fps={FPS}[v{i}]')
        fc.append(f'[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={e - s - 0.03}:d=0.03[a{i}]')
    n = len(KEEP)
    fc.append(''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.src, '-filter_complex', ';'.join(fc), '-map', '[v]',
                    '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', v, '-map', '[a]', '-ar', '48000', '-ac', '2', a], check=True)
    return v, a

# ---------------------------------------------------------------- SFX (synthesized) -----------
SR = 48000
def sfx_pop(f0=900, d=.09, vol=.22):
    t = np.arange(int(SR * d)) / SR
    return vol * np.sin(2 * np.pi * (f0 + 600 * np.exp(-t * 40)) * t) * np.exp(-t * 45)
def sfx_whoosh(d=.35, vol=.12):
    n = int(SR * d); x = np.random.default_rng(3).normal(0, 1, n)
    x = np.convolve(x, np.ones(30) / 30, 'same'); env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return vol * x * env / (np.abs(x).max() + 1e-9) * 3
def sfx_ding(vol=.18):
    t = np.arange(int(SR * .7)) / SR
    return vol * (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 1976 * t)) * np.exp(-t * 6)

# ---------------------------------------------------------------- timeline of the edit --------
SEG = [(STARTS[i], STARTS[i + 1]) for i in range(len(KEEP))]
CTA_START = T(42)              # "қандай" -> switch to CTA layout
EVENTS = []                    # (time, sound)
def ev(t, s): EVENTS.append((t, s))

# hook
HOOK_KG = T(2); HOOK_CHIP = T(6); HOOK_4 = T(11)
ev(HOOK_KG, 'pop'); ev(HOOK_CHIP, 'pop'); ev(HOOK_4, 'pop')
for i in range(1, 5): ev(SEG[i][0], 'whoosh')
ev(CTA_START, 'whoosh')
CHECK_T = [T(18), T(22), T(27), T(35)]
for t in CHECK_T: ev(t, 'pop2')
ev(T(36) + .2, 'ding'); ev(SPEECH_END + .2, 'pop');
for k in range(4): ev(SPEECH_END + .35 + k * .16, 'tick')

# ---------------------------------------------------------------- per-frame drawing ----------
FACE_CROP = {1: (.49, .50, .58), 3: (.50, .45, .72), 4: (.50, .42, .76)}   # cx, cy, width fraction
CARD = (70, 330, 500, 900)

def seg_of(t):
    for i, (a, b) in enumerate(SEG):
        if t < b: return i
    return len(SEG) - 1

def full_face(frame, t, i):
    a, b = SEG[i]; lt = t - a
    z = 1.0 + .05 * (lt / max(b - a, .1))
    if i == 0: z += .10 * math.exp(-max(t - HOOK_KG, 0) * 5) * (t >= HOOK_KG)   # punch-in on "15 кг"
    if i == 0: z += .00
    w, h = int(W / z), int(H / z)
    x0, y0 = (W - w) // 2, int((H - h) * .35)
    return frame.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.BILINEAR)

def face_card(canvas, frame, i, t, box=CARD, r=46):
    cx, cy, fw = FACE_CROP[i]
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    cw = fw * W; ch = cw * bh / bw
    crop = frame.crop((int(cx * W - cw / 2), int(cy * H - ch / 2), int(cx * W + cw / 2), int(cy * H + ch / 2))).resize((bw, bh), Image.BILINEAR)
    p = ease(prog(t, SEG[i][0], .4))
    off = int((1 - p) * 60)
    # glow behind card
    gl = Image.new('L', (bw + 160, bh + 160), 0)
    ImageDraw.Draw(gl).rounded_rectangle([80, 80, 80 + bw, 80 + bh], r, fill=int(150 * p))
    canvas.paste(PURPLE_D, (x0 - 80, y0 - 80 + off), gl.filter(ImageFilter.GaussianBlur(40)))
    canvas.paste(crop, (x0, y0 + off), rmask(bw, bh, r))
    ImageDraw.Draw(canvas, 'RGBA').rounded_rectangle([x0, y0 + off, x1, y1 + off], r, outline=(255, 255, 255, 150), width=3)

def habit_list(canvas, box, t, shown_from, checked, title='МЕНІҢ ӘДЕТТЕРІМ', active=None):
    x0, y0, x1, y1 = box
    p = ease(prog(t, shown_from, .4))
    if p <= 0: return
    off = int((1 - p) * 80)
    glass(canvas, (x0 + off, y0, x1 + off, y1), 40, alpha=p)
    d = ImageDraw.Draw(canvas, 'RGBA')
    text(d, (x0 + off + 30, y0 + 34), title, 24, LILAC, 'ExtraBold')
    n_ok = sum(1 for c in checked if c is not None and t >= c)
    text(d, (x1 + off - 30, y0 + 34), f'{n_ok}/4', 24, LILAC, 'ExtraBold', anchor='ra')
    rh = (y1 - y0 - 90) / 4
    for k, (ic, name, sub) in enumerate(HABITS):
        ry = y0 + 80 + k * rh
        pk = ease(prog(t, shown_from + .12 * (k + 1), .3))
        if pk <= 0: continue
        on = checked[k] is not None and t >= checked[k]
        hi = active == k
        dim = 1.0 if (on or hi) else .45
        row = (x0 + off + 18, int(ry + 6), x1 + off - 18, int(ry + rh - 6))
        fill = (255, 255, 255, 34) if hi else (255, 255, 255, 16)
        lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle(row, 22, fill=fill, outline=(176, 120, 255, 160) if hi else None, width=2)
        canvas.paste(lay, (0, 0), lay)
        d = ImageDraw.Draw(canvas, 'RGBA')
        c = tuple(int(v * dim + 20 * (1 - dim)) for v in WHITE)
        icon(d, ic, row[0] + 42, (row[1] + row[3]) / 2, 22, c)
        text(d, (row[0] + 84, (row[1] + row[3]) / 2 - 2), name, 28, c, 'Bold', anchor='lb')
        text(d, (row[0] + 84, (row[1] + row[3]) / 2 + 4), sub, 21, tuple(int(v * dim) for v in LILAC), 'SemiBold', anchor='lt')
        if checked[k] is not None:
            check_badge(canvas, row[2] - 36, (row[1] + row[3]) / 2, 20, 'v', prog(t, checked[k], .25))

def subtitles(canvas, t):
    if t >= SPEECH_END + .05: return
    for a, b, acc in CHUNKS:
        st = T(a) - .05; en = T(b + 1) - .05 if b + 1 < len(WORDS) else SPEECH_END
        if not (st <= t < en): continue
        lines = [[], [], []]
        for k in range(a, b + 1):
            ln = 1 if k in acc else (0 if k < min(acc) else 2)
            lines[ln].append(k)
        d = ImageDraw.Draw(canvas, 'RGBA')
        y = 1250 if seg_of(t) != 5 or t < CTA_START else 1330
        sizes = [50, 84, 50]
        for ln, idxs in enumerate(lines):
            if not idxs: continue
            sz = sizes[ln]; wgt = 'ExtraBold' if ln == 1 else 'Bold'
            words = [WORDS[k][0] for k in idxs]
            while ln == 1 and d.textlength(' '.join(words), font=font(sz, wgt)) > W - 120: sz -= 4
            f = font(sz, wgt); sp = d.textlength(' ', font=f)
            total = sum(d.textlength(w, font=f) for w in words) + sp * (len(words) - 1)
            x = (W - total) / 2
            for k, w in zip(idxs, words):
                ws = WORDS[k][1]; pw = prog(t, ws - .04, .14)
                wl = d.textlength(w, font=f)
                if True:
                    ghost = .22
                    col = PURPLE if ln == 1 else WHITE
                    lay = Image.new('RGBA', (int(wl) + 40, sz + 60), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                    ld.text((20, 20), w, font=f, fill=(0, 0, 0, 200))
                    shadow = lay.filter(ImageFilter.GaussianBlur(8))
                    ld2 = Image.new('RGBA', lay.size, (0, 0, 0, 0)); ImageDraw.Draw(ld2).text((20, 20), w, font=f, fill=col + (255,))
                    if ln == 1 and pw > 0:
                        g = ld2.filter(ImageFilter.GaussianBlur(14)); shadow = Image.alpha_composite(shadow, g)
                    out = Image.alpha_composite(shadow, ld2)
                    ef = ghost + (1 - ghost) * ease(pw); a_ = out.getchannel('A').point(lambda v: int(v * ef))
                    dy = int((1 - ease(pw)) * 10)
                    canvas.paste(out, (int(x) - 20, int(y) - 20 + dy), a_)
                x += wl + sp
            y += sz + (14 if ln != 1 else 8)
        break

def draw_hook(c, t):
    d = ImageDraw.Draw(c, 'RGBA')
    # -15 kg widget
    p = prog(t, HOOK_KG, .35)
    if p > 0:
        s = back(p); bx, by, bw, bh = 70, 300, 330, 210
        cx, cy = bx + bw / 2, by + bh / 2
        box = (cx - bw / 2 * s, cy - bh / 2 * s, cx + bw / 2 * s, cy + bh / 2 * s)
        glass(c, box, 40)
        if p > .6:
            d = ImageDraw.Draw(c, 'RGBA')
            n = int(round(15 * ease(prog(t, HOOK_KG + .1, .9))))
            glow_text(c, (cx, cy - 18), f'−{n} кг', 78, PURPLE, 'Black', strength=.6)
            d = ImageDraw.Draw(c, 'RGBA'); text(d, (cx, cy + 52), '1 айда', 30, LILAC, 'SemiBold', anchor='mm')
    # Funbody chip
    p = prog(t, HOOK_CHIP, .35)
    if p > 0:
        off = int((1 - ease(p)) * 260)
        box = (600 + off, 560, 1010 + off, 680)
        glass(c, box, 60, alpha=ease(p))
        d = ImageDraw.Draw(c, 'RGBA')
        d.ellipse([box[0] + 18, 578, box[0] + 102, 662], fill=PURPLE_D)
        icon(d, 'cup', box[0] + 58, 628, 26)
        text(d, (box[0] + 124, 598), 'Funbody', 40, WHITE, 'ExtraBold')
        text(d, (box[0] + 124, 644), 'кофе', 26, LILAC, 'SemiBold')
    # "4 әдет" pill
    p = prog(t, HOOK_4, .35)
    if p > 0:
        s = back(p); cx, cy = 790, 790
        glass(c, (cx - 200 * s, cy - 50 * s, cx + 200 * s, cy + 50 * s), 50)
        if p > .6:
            d = ImageDraw.Draw(c, 'RGBA')
            for k, ic in enumerate(['fat', 'walk', 'water', 'sweet']):
                icon(d, ic, cx - 150 + k * 52, cy, 17)
            text(d, (cx + 115, cy), '4 әдет', 30, WHITE, 'ExtraBold', anchor='mm')

def draw_timeline(c, t, i):
    a, _ = SEG[i]
    p = ease(prog(t, a + .1, .45))
    off = int((1 - p) * 300)
    box = (690 + off, 330, 1020 + off, 900)
    glass(c, box, 40, alpha=p)
    d = ImageDraw.Draw(c, 'RGBA')
    text(d, (box[0] + 30, 366), 'ЖОЛ КАРТАСЫ', 22, LILAC, 'ExtraBold')
    nodes = [(HABITS[0][1], CHECK_T[0]), ('Жүру', CHECK_T[1]), ('Су', CHECK_T[2]), ('Тәтті', CHECK_T[3])]
    x = box[0] + 48; ys = [470 + k * 120 for k in range(4)]
    d.line([(x, ys[0]), (x, ys[-1])], fill=(255, 255, 255, 60), width=4)
    fill_to = ys[0] + (ys[1] - ys[0]) * ease(prog(t, CHECK_T[1] - .2, .5))
    d.line([(x, ys[0]), (x, fill_to)], fill=PURPLE, width=6)
    for k, ((name, ct), y) in enumerate(zip(nodes, ys)):
        on = t >= ct
        if on:
            gl = Image.new('L', (120, 120), 0); ImageDraw.Draw(gl).ellipse([35, 35, 85, 85], fill=200)
            c.paste(PURPLE, (int(x - 60), int(y - 60)), gl.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(c, 'RGBA')
            rr = 16 * back(prog(t, ct, .3)); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=PURPLE)
        else:
            d.ellipse([x - 14, y - 14, x + 14, y + 14], outline=LILAC, width=4)
        text(d, (x + 36, y), name if k else 'Майлы ↓', 30, WHITE if on else (150, 140, 170), 'Bold', anchor='lm')
    # steps counter
    ps = prog(t, CHECK_T[1], .35)
    if ps > 0:
        s = back(ps); cx, cy = 235, 420
        glass(c, (cx - 165 * s, cy - 95 * s, cx + 165 * s, cy + 95 * s), 40)
        if ps > .6:
            n = int(10000 * ease(prog(t, CHECK_T[1] + .1, 1.3)) // 10 * 10)
            d = ImageDraw.Draw(c, 'RGBA')
            text(d, (cx, cy - 18), f'{n:,}'.replace(',', ' '), 64, WHITE, 'Black', anchor='mm')
            text(d, (cx, cy + 44), 'қадам / күн', 26, LILAC, 'SemiBold', anchor='mm')

def draw_water(c, t):
    a, _ = SEG[3]
    p = ease(prog(t, a + .1, .4)); off = int((1 - p) * 200)
    box = (550 + off, 330, 1010 + off, 900)
    glass(c, box, 40, alpha=p)
    d = ImageDraw.Draw(c, 'RGBA')
    cx = (box[0] + box[2]) / 2
    # glass of water filling
    fill = ease(prog(t, CHECK_T[2] - .3, 1.6))
    gx0, gx1, gy0, gy1 = cx - 75, cx + 75, 390, 600
    lvl = gy1 - (gy1 - gy0 - 14) * fill
    d.polygon([(gx0 + 10 + (gx1 - gx0) * .0, lvl), (gx1 - 10, lvl), (gx1 - 22, gy1), (gx0 + 22, gy1)], fill=(120, 170, 255))
    d.line([(gx0, gy0), (gx0 + 20, gy1), (gx1 - 20, gy1), (gx1, gy0)], fill=WHITE, width=6, joint='curve')
    litres = 2.0 * fill
    text(d, (cx, 680), f'{litres:.1f} литр', 64, WHITE, 'Black', anchor='mm')
    bx0, bx1 = box[0] + 50, box[2] - 50
    d.rounded_rectangle([bx0, 740, bx1, 762], 11, fill=(255, 255, 255, 40))
    if fill > 0: d.rounded_rectangle([bx0, 740, bx0 + (bx1 - bx0) * fill, 762], 11, fill=PURPLE)
    text(d, (cx, 795), 'күніне', 24, LILAC, 'SemiBold', anchor='mm')
    # done list under face card
    p2 = ease(prog(t, a + .25, .4))
    if p2 > 0:
        bb = (70, 940, 500, 1130)
        glass(c, bb, 34, alpha=p2)
        d = ImageDraw.Draw(c, 'RGBA')
        for k, nm in enumerate(['Майлы тамақ ↓', 'Күнделікті жүру']):
            y = 990 + k * 80
            check_badge(c, bb[0] + 48, y + 6, 18, 'v', 1)
            text(d, (bb[0] + 82, y + 6), nm, 30, WHITE, 'Bold', anchor='lm')

def draw_cta(c, t, frame):
    d = ImageDraw.Draw(c, 'RGBA')
    # round face
    p = ease(prog(t, CTA_START, .45))
    R = 175; cx, cy = 820, 520
    cxx = .61 * W; cyy = .38 * H; cw = .62 * W
    crop = frame.crop((int(cxx - cw / 2), int(cyy - cw / 2), int(cxx + cw / 2), int(cyy + cw / 2))).resize((2 * R, 2 * R), Image.BILINEAR)
    m = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=int(255 * p))
    gl = Image.new('L', (2 * R + 200, 2 * R + 200), 0); ImageDraw.Draw(gl).ellipse([100, 100, 100 + 2 * R, 100 + 2 * R], fill=int(170 * p))
    c.paste(PURPLE_D, (cx - R - 100, cy - R - 100), gl.filter(ImageFilter.GaussianBlur(40)))
    c.paste(crop, (cx - R, cy - R), m)
    d = ImageDraw.Draw(c, 'RGBA'); d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(230, 210, 255), width=4)
    # Funbody card left
    pc = ease(prog(t, CTA_START + .15, .4))
    if pc > 0:
        off = int((1 - pc) * -250)
        box = (70 + off, 400, 560 + off, 640)
        glass(c, box, 36, alpha=pc)
        d = ImageDraw.Draw(c, 'RGBA')
        d.ellipse([box[0] + 28, 450, box[0] + 168, 590], fill=PURPLE_D); icon(d, 'cup', box[0] + 96, 532, 42)
        text(d, (box[0] + 192, 470), 'Funbody', 50, WHITE, 'Black')
        text(d, (box[0] + 192, 534), 'кофе + 4 әдет', 30, LILAC, 'SemiBold')
    # comment bar
    pb = ease(prog(t, CTA_START + .3, .4))
    if pb > 0:
        box = (70, 760, 1010, 880)
        glass(c, box, 60, alpha=pb)
        d = ImageDraw.Draw(c, 'RGBA')
        # speech bubble icon
        d.rounded_rectangle([110, 795, 160, 835], 10, outline=LILAC, width=4); d.polygon([(122, 833), (122, 850), (138, 833)], fill=LILAC)
        typed = 'КОФЕ'[:max(0, min(4, int((t - SPEECH_END - .35) / .16) + 1))] if t >= SPEECH_END + .35 else ''
        if typed:
            text(d, (190, 820), typed, 44, WHITE, 'ExtraBold', anchor='lm')
            if int(t * 2) % 2 == 0 and len(typed) < 4 or len(typed) == 4 and int(t * 2.5) % 2:
                tw = d.textlength(typed, font=font(44, 'ExtraBold')); d.line([(196 + tw, 798), (196 + tw, 842)], fill=LILAC, width=4)
        else:
            text(d, (190, 820), 'Комментарий...', 36, (200, 190, 220), 'SemiBold', anchor='lm')
        send_on = t >= SPEECH_END + 1.2
        d.ellipse([925, 785, 995, 855], fill=PURPLE if send_on else (90, 70, 120))
        d.polygon([(948, 800), (948, 840), (978, 820)], fill=WHITE)
    # big CTA words (only after the question is asked)
    if t >= SPEECH_END + .05:
        lt = t - SPEECH_END
        d = ImageDraw.Draw(c, 'RGBA')
        pa = ease(prog(lt, 0, .3))
        text(d, (W / 2, 1010), 'Комментарийге', 54, tuple(int(255 * pa) for _ in range(3)), 'ExtraBold', anchor='mm')
        word = 'КОФЕ'; f = font(230, 'Black'); total = d.textlength(word, font=f); x = (W - total) / 2
        for k, ch in enumerate(word):
            pk = prog(lt, .35 + k * .16, .25)
            if pk > 0:
                lay = Image.new('RGBA', c.size, (0, 0, 0, 0))
                glow_text(lay, (x + d.textlength(word[:k], font=f) + d.textlength(ch, font=f) / 2, 1170 + (1 - ease(pk)) * 40), ch, 230, PURPLE, 'Black', anchor='mm', strength=.9 + .3 * math.sin(lt * 4))
                a_ = lay.getchannel('A').point(lambda v: int(v * ease(pk)))
                c.paste(lay, (0, 0), a_)
        d = ImageDraw.Draw(c, 'RGBA')
        pd = ease(prog(lt, 1.0, .3))
        if pd > 0:
            text(d, (W / 2, 1335), 'деп жазыңыз', 54, tuple(int(255 * pd) for _ in range(3)), 'ExtraBold', anchor='mm')
            for k in range(3):
                yy = 1420 + k * 30 + 8 * math.sin(lt * 6 - k)
                aa = int(255 * pd * (.4 + .3 * k))
                col = tuple(int(v * aa / 255) for v in PURPLE)
                d.line([(W / 2 - 34, yy), (W / 2, yy + 26), (W / 2 + 34, yy)], fill=col, width=9, joint='curve')

def compose(frame, t):
    i = seg_of(t) if t < SPEECH_END else 5
    if i in (0, 2) or (i == 5 and t < CTA_START):
        c = full_face(frame, t, i)
        # darken lower part slightly for subtitle legibility
        grad = Image.fromarray(np.tile(np.clip((np.arange(H) - 900) / 900, 0, 1)[:, None] * 120, (1, W)).astype(np.uint8), 'L')
        c.paste((10, 6, 18), (0, 0), grad)
        if i == 0: draw_hook(c, t)
        if i == 2: draw_timeline(c, t, i)
    elif i == 5:
        c = Image.new('RGB', (W, H), (6, 4, 10))
        dk = Image.blend(Image.new('RGB', (W, H), (6, 4, 10)), BG, .55 * (1 - ease(prog(t, SPEECH_END, .5))) + .25)
        c = dk
        draw_cta(c, t, frame)
    else:
        c = BG.copy()
        face_card(c, frame, i, t)
        if i == 1: habit_list(c, (540, 330, 1010, 900), t, SEG[1][0] + .1, [CHECK_T[0], None, None, None], active=0)
        if i == 3: draw_water(c, t)
        if i == 4: habit_list(c, (540, 330, 1010, 900), t, SEG[4][0] + .05, CHECK_T, active=3)
        if i == 4 and t >= CHECK_T[3] + .2:   # 4/4 celebration
            pp = prog(t, CHECK_T[3] + .2, .35)
            s = back(pp); cx, cy = 285, 1030
            glass(c, (cx - 200 * s, cy - 80 * s, cx + 200 * s, cy + 80 * s), 40)
            if pp > .6:
                glow_text(c, (cx, cy), '4/4 ✓', 80, PURPLE, 'Black', strength=.7)
    # transition flash between segments
    for a, _ in SEG[1:]:
        if 0 <= t - a < .12:
            c = Image.blend(c, Image.new('RGB', (W, H), (235, 220, 255)), .35 * (1 - (t - a) / .12))
    subtitles(c, t)
    return c

# ---------------------------------------------------------------- main ------------------------
def main():
    v, a = prepare_cut()
    if args.still:
        cap = {}
        for t in args.still:
            ft = min(t, SPEECH_END - 1 / FPS)
            fr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ft), '-i', v, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            im = compose(Image.frombytes('RGB', (W, H), fr), t)
            p = os.path.join(TMP, f'still_{t:.2f}.jpg'); im.save(p, quality=90); print(p)
        return
    dur = args.preview or DUR
    nfr = int(round(dur * FPS))
    # audio: voice + sfx
    voice = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.int16).reshape(-1, 2).astype(np.float32) / 32768
    mix = np.zeros((int(DUR * SR) + SR, 2), np.float32); mix[:len(voice)] += voice
    snd = {'pop': sfx_pop(), 'pop2': sfx_pop(1300, .07, .18), 'whoosh': sfx_whoosh(), 'ding': sfx_ding(), 'tick': sfx_pop(2200, .03, .10)}
    for t, s in EVENTS:
        x = snd[s]; k = int((t - (.12 if s == 'whoosh' else 0)) * SR); k = max(k, 0)
        mix[k:k + len(x)] += x[:, None]
    mix = mix[:int(dur * SR)]
    pk = np.abs(mix).max(); mix = np.tanh(mix * (0.95 / pk) * 1.1) / np.tanh(1.1) * 0.89   # gentle limiter, peak ~ -1 dB
    wav = os.path.join(TMP, 'mix.f32'); mix.astype(np.float32).tofile(wav)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', wav,
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', args.out], stdin=subprocess.PIPE)
    last = None
    for n in range(nfr):
        t = n / FPS
        if t < SPEECH_END:
            buf = rd.stdout.read(W * H * 3)
            if len(buf) == W * H * 3: last = Image.frombytes('RGB', (W, H), buf)
        wr.stdin.write(compose(last, t).tobytes())
        if n % 60 == 0: print(f'{t:5.1f}/{dur:.1f}s', flush=True)
    wr.stdin.close(); wr.wait(); rd.kill()
    # SRT
    def ts(x): return f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x * 1000 % 1000):03d}'
    with open(os.path.join(ROOT, 'out/funbody_subtitles.srt'), 'w') as f:
        for n, (a_, b_, _) in enumerate(CHUNKS, 1):
            en = T(b_ + 1) if b_ + 1 < len(WORDS) else SPEECH_END
            f.write(f'{n}\n{ts(T(a_))} --> {ts(en)}\n{" ".join(w for w, _, _ in WORDS[a_:b_ + 1])}\n\n')
    print('done', args.out)

main()
