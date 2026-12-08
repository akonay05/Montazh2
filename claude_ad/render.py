"""«Бұл видеоны Claude жасады» — Instagram Reels ad, 1080x1920, kinetic typography.

python3 claude_ad/tts.py       # voice + word timings (claude_ad/voice.mp3, words.json)
python3 claude_ad/render.py    # -> out/claude_ad.mp4 (+ out/claude_ad.srt)
python3 claude_ad/render.py --preview 6 --still 3.9   # quick checks
"""
import json, math, argparse, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('--preview', type=float)
ap.add_argument('--still', type=float, nargs='*')
args = ap.parse_args()

W, H, FPS = 1080, 1920, 30
F = 'fonts/'
F_BOLD = F + 'MontserratAlt-ExtraBold.ttf'
F_SEMI = F + 'MontserratAlt-SemiBold.ttf'
F_HAND = F + 'Caveat-Bold.ttf'
F_LOGO = F + 'Unbounded-Black.ttf'
F_EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'

CORAL = (232, 116, 79); PEACH = (255, 178, 122); CREAM = (250, 240, 228)
INK = (18, 14, 20); LIME = (198, 255, 92); PURPLE = (150, 110, 255)

VO = 0.25  # voice offset
words = json.load(open('claude_ad/words.json'))
for w in words: w['start'] += VO; w['end'] += VO
T = lambda i: words[i]['start']
TE = lambda i: words[i]['end']
DUR = TE(44) + 3.6
if args.preview: DUR = args.preview


def disp(w):
    w = w.replace('Клодпен', 'Claude-пен').replace('Клод', 'Claude')
    return w if 'Claude' in w else w.upper()


# ---------------------------------------------------------------- helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d) if d > 0 else float(t >= a)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_io(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x, s=2.2): x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def elastic(x):
    if x <= 0: return 0.
    if x >= 1: return 1.
    return 2 ** (-10 * x) * math.sin((x * 10 - .75) * 2 * math.pi / 3) + 1
def lerp(a, b, x): return a + (b - a) * x


_fonts = {}
def font(p, s):
    k = (p, s)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(p, s)
    return _fonts[k]


_cache = {}
def text_layer(txt, fp, size, fill=CREAM, stroke=0, sfill=INK, grad=None, glow=None, shadow=10):
    """RGBA image of styled text. grad=(c1,c2) vertical gradient; glow=(color, radius)."""
    key = (txt, fp, size, fill, stroke, sfill, grad, glow, shadow)
    if key in _cache: return _cache[key]
    f = font(fp, size)
    x0, y0, x1, y1 = f.getbbox(txt, stroke_width=stroke)
    pad = 30 + (glow[1] * 2 if glow else 0) + shadow
    w, h = x1 - x0 + pad * 2, y1 - y0 + pad * 2
    ox, oy = pad - x0, pad - y0
    mask = Image.new('L', (w, h)); ImageDraw.Draw(mask).text((ox, oy), txt, font=f, fill=255)
    out = Image.new('RGBA', (w, h))
    if glow:
        g = Image.new('L', (w, h)); ImageDraw.Draw(g).text((ox, oy), txt, font=f, fill=255, stroke_width=stroke)
        g = g.filter(ImageFilter.GaussianBlur(glow[1]))
        out.alpha_composite(Image.merge('RGBA', [*(Image.new('L', (w, h), c) for c in glow[0]), g.point(lambda v: min(255, v * 2))]))
    if shadow:
        s = Image.new('L', (w, h)); ImageDraw.Draw(s).text((ox, oy + shadow), txt, font=f, fill=150, stroke_width=stroke)
        s = s.filter(ImageFilter.GaussianBlur(shadow * .8))
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (w, h), 0)] * 3 + [s]))
    if stroke:
        st = Image.new('L', (w, h)); ImageDraw.Draw(st).text((ox, oy), txt, font=f, fill=255, stroke_width=stroke)
        out.alpha_composite(Image.merge('RGBA', [*(Image.new('L', (w, h), c) for c in sfill), st]))
    if grad:
        ys = np.linspace(0, 1, h)[:, None, None]
        c = (np.array(grad[0]) * (1 - ys) + np.array(grad[1]) * ys).repeat(w, 1).astype(np.uint8)
        fillimg = Image.fromarray(c, 'RGB')
    else:
        fillimg = Image.new('RGB', (w, h), fill)
    fl = fillimg.convert('RGBA'); fl.putalpha(mask)
    out.alpha_composite(fl)
    _cache[key] = out
    return out


def emoji(ch, size):
    key = ('emoji', ch, size)
    if key in _cache: return _cache[key]
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new('RGBA', (160, 160))
    ImageDraw.Draw(im).text((8, 8), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); r = size / im.height
    im = im.resize((max(1, int(im.width * r)), size), Image.LANCZOS)
    _cache[key] = im
    return im


def place(frame, img, cx, cy, scale=1., rot=0., alpha=1.):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > .005:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if abs(rot) > .1: img = img.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < .995:
        a = img.getchannel('A').point(lambda v: int(v * alpha)); img = img.copy(); img.putalpha(a)
    x, y = int(cx - img.width / 2), int(cy - img.height / 2)
    # clip to frame
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(img.width, W - x), min(img.height, H - y)
    if ex <= sx or ey <= sy: return
    if (sx, sy, ex, ey) != (0, 0, img.width, img.height): img = img.crop((sx, sy, ex, ey))
    frame.alpha_composite(img, (x + sx, y + sy))


def rrect(size, r, fill, outline=None, width=0, shadow=0):
    key = ('rr', size, r, fill, outline, width, shadow)
    if key in _cache: return _cache[key]
    w, h = size; p = shadow * 2 + 4
    im = Image.new('RGBA', (w + p * 2, h + p * 2))
    if shadow:
        s = Image.new('RGBA', im.size); ImageDraw.Draw(s).rounded_rectangle((p, p + shadow // 2, p + w, p + h + shadow // 2), r, fill=(0, 0, 0, 140))
        im.alpha_composite(s.filter(ImageFilter.GaussianBlur(shadow)))
    ImageDraw.Draw(im).rounded_rectangle((p, p, p + w, p + h), r, fill=fill, outline=outline, width=width)
    _cache[key] = im
    return im


def spark(size, color=CORAL, rays=12):
    """Generic radial spark/starburst."""
    key = ('spark', size, color, rays)
    if key in _cache: return _cache[key]
    s = size * 4; im = Image.new('L', (s, s)); d = ImageDraw.Draw(im); c = s / 2
    for k in range(rays):
        a = 2 * math.pi * k / rays; L = s * (.48 if k % 2 == 0 else .36); wdt = s * .045
        px, py = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        tx, ty = c + math.cos(a) * L, c + math.sin(a) * L
        d.polygon([(c + px * wdt, c + py * wdt), (tx + px * wdt * .35, ty + py * wdt * .35), (tx - px * wdt * .35, ty - py * wdt * .35), (c - px * wdt, c - py * wdt)], fill=255)
        d.ellipse((tx - wdt * .35, ty - wdt * .35, tx + wdt * .35, ty + wdt * .35), fill=255)
    d.ellipse((c - s * .09, c - s * .09, c + s * .09, c + s * .09), fill=255)
    im = im.resize((size, size), Image.LANCZOS)
    out = Image.new('RGBA', (size, size), color); out.putalpha(im)
    _cache[key] = out
    return out


# ---------------------------------------------------------------- background
SW, SH = 270, 480
yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
rng = np.random.default_rng(1)
GRAIN = [Image.fromarray((rng.normal(0, 9, (H // 2, W // 2)) + 128).clip(0, 255).astype(np.uint8)).resize((W, H)) for _ in range(6)]
VIGN = None


def scene_palette(t):
    """Background mood per scene."""
    keys = [(0, (CORAL, PURPLE)), (T(6) - .2, (CORAL, PEACH)), (T(9) - .2, (PURPLE, CORAL)), (T(17) - .2, ((60, 150, 255), PURPLE)),
            (T(23) - .2, (LIME, (60, 150, 255))), (T(28) - .2, (PEACH, PURPLE)), (T(33) - .2, (CORAL, PURPLE)), (T(39) - .3, (CORAL, PEACH))]
    cur = keys[0][1]; prev = cur; x = 1
    for i, (k, p) in enumerate(keys):
        if t >= k:
            prev = keys[i - 1][1] if i else p; cur = p; x = prog(t, k, .6)
    mixc = lambda a, b: tuple(lerp(a[j], b[j], x) for j in range(3))
    return mixc(prev[0], cur[0]), mixc(prev[1], cur[1])


def background(t):
    c1, c2 = scene_palette(t)
    img = np.zeros((SH, SW, 3), np.float32)
    img[:] = np.array([14, 11, 18], np.float32)
    blobs = [(c1, .3 + .18 * math.sin(t * .7), .25 + .08 * math.cos(t * .5), .55, .55),
             (c2, .75 + .15 * math.cos(t * .6), .7 + .1 * math.sin(t * .8), .6, .45),
             (c1, .5 + .3 * math.sin(t * .35 + 2), .95, .5, .25)]
    for col, bx, by, r, k in blobs:
        d2 = ((xx / SW - bx) ** 2 + ((yy / SH - by) * 1.78) ** 2) / (r * r)
        img += np.exp(-d2 * 2.2)[..., None] * np.array(col, np.float32) * k
    # perspective grid floor
    g = np.zeros((SH, SW), np.float32)
    hz = SH * .62
    m = yy > hz
    depth = (yy - hz) / (SH - hz) + 1e-3
    gx = ((xx - SW / 2) / (depth * SW) * 6) % 1
    gz = (1 / depth * .6 + t * 1.2) % 1
    line = (np.minimum(gx, 1 - gx) < .03 * (1 + depth)) | (np.minimum(gz, 1 - gz) < .04)
    g[m & line] = 1
    img += (g * depth * 55)[..., None] * np.array(c1, np.float32) / 255
    big = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    big = Image.blend(big, Image.merge('RGB', [GRAIN[int(t * 12) % 6]] * 3), .06)
    return big.convert('RGBA')


# particles
PN = 46
P = rng.random((PN, 4))
def particles(frame, t):
    d = ImageDraw.Draw(frame)
    for i, (x, y, s, ph) in enumerate(P):
        yy_ = (y - t * (.02 + s * .04)) % 1.1 - .05
        xx_ = x + .015 * math.sin(t * 1.3 + ph * 6)
        r = 1.5 + s * 4; a = int(60 + 120 * (.5 + .5 * math.sin(t * 3 + ph * 9)))
        cx, cy = xx_ * W, yy_ * H
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 220, 190, a))


# ---------------------------------------------------------------- subtitles
GROUPS = [[1, 2], [3, 4, 5], [6, 7, 8], [9, 10], [11], [12], [13], [14, 15, 16], [17, 18, 19, 20], [21, 22],
          [23, 24, 25], [26, 27], [28, 29, 30], [31, 32], [33, 34, 35], [36, 37, 38], [39, 40], [41, 42], [43, 44]]
SUB_Y = 1380
HILITE = {7, 10, 16, 35, 42, 3, 27, 30, 22, 13, 11, 12, 9}


def subtitles(frame, t):
    for gi, g in enumerate(GROUPS):
        a = T(g[0]) - .05
        b = T(GROUPS[gi + 1][0]) - .05 if gi + 1 < len(GROUPS) else TE(g[-1]) + 1.2
        b = min(b, TE(g[-1]) + .9)
        if not (a <= t < b): continue
        size = 84
        layers = []
        for i in g:
            active = T(i) - .03 <= t
            col = CORAL if (i in HILITE and active) else CREAM
            if i in (7, 10, 16, 35, 42): lay = text_layer(disp(words[i]['w']), F_BOLD, size + 6, fill=None, grad=(PEACH, CORAL), stroke=9, sfill=INK, shadow=8)
            else: lay = text_layer(disp(words[i]['w']), F_BOLD, size, fill=col, stroke=9, sfill=INK, shadow=8)
            layers.append((i, lay))
        sp = 6
        widths = [l.width - 60 for _, l in layers]
        # wrap into lines if too wide
        lines, cur, cw = [], [], 0
        for (i, l), wdt in zip(layers, widths):
            if cur and cw + wdt > W - 140: lines.append(cur); cur, cw = [], 0
            cur.append((i, l, wdt)); cw += wdt + sp
        lines.append(cur)
        gin = ease_out(prog(t, a, .18))
        for li, line in enumerate(lines):
            tot = sum(wd for _, _, wd in line) + sp * (len(line) - 1)
            x = W / 2 - tot / 2
            y = SUB_Y + (li - (len(lines) - 1) / 2) * 100
            for i, l, wd in line:
                k = prog(t, T(i) - .05, .22)
                sc = (.75 + .25 * back(k)) if k > 0 else .75
                if T(i) - .05 > t: sc, al = .92, .45 * gin
                else: al = 1
                bob = -10 * math.sin(math.pi * k) if 0 < k < 1 else 0
                place(frame, l, x + wd / 2, y + bob + (1 - gin) * 40, sc, 0, al)
                x += wd + sp


# ---------------------------------------------------------------- scenes
def pill_header(frame, t):
    """Persistent top badge: «Бұл видеоны Claude жасады»."""
    k = ease_out(prog(t, .35, .5))
    if k <= 0: return
    lab = text_layer('БҰЛ ВИДЕОНЫ CLAUDE ЖАСАДЫ', F_SEMI, 34, fill=CREAM, shadow=0)
    bw = lab.width - 30; bh = 74
    bg = rrect((bw + 70, bh), bh // 2, (20, 16, 24, 200), outline=(255, 255, 255, 60), width=2)
    y = 250 - (1 - k) * 80
    place(frame, bg, W / 2, y, 1, 0, k)
    sp_ = spark(40, CORAL)
    place(frame, sp_, W / 2 - bw / 2 + 8, y, 1, t * 90, k)
    place(frame, lab, W / 2 + 22, y + 2, 1, 0, k)
    # REC dot
    if int(t * 2) % 2 == 0:
        ImageDraw.Draw(frame).ellipse((W / 2 + bw / 2 + 22, y - 7, W / 2 + bw / 2 + 36, y + 7), fill=(255, 70, 70, int(255 * k)))


def s_stop(frame, t):
    a, b = 0, T(1) - .1
    if not (a <= t < b + .25): return
    k = elastic(prog(t, .05, .7))
    out = prog(t, b, .25)
    sh = 14 * math.exp(-t * 5) * math.sin(t * 90)
    lay = text_layer('ТОҚТА!', F_BOLD, 220, fill=CREAM, stroke=14, sfill=CORAL, glow=(CORAL, 30), shadow=16)
    place(frame, lay, W / 2 + sh, 860, lerp(2.4, 1, k) * (1 + out * .6), -4 + sh * .2, 1 - out)
    e = emoji('✋', 190)
    place(frame, e, W / 2, 610, back(prog(t, .2, .35)), 10 * math.sin(t * 12), 1 - out)


def s_human(frame, t):
    a, b = T(1) - .1, T(6) - .15
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    k = back(prog(t, a, .35))
    lab = text_layer('БҰЛ ВИДЕОНЫ', F_SEMI, 64, fill=CREAM, shadow=6)
    place(frame, lab, W / 2, 610 - out * 200, k, 0, 1 - out)
    k2 = back(prog(t, T(3) - .08, .35))
    human = text_layer('АДАМ', F_BOLD, 250, fill=CREAM, stroke=12, sfill=INK, shadow=14)
    place(frame, human, W / 2, 830 - out * 200, k2, 0, 1 - out)
    e = emoji('🧑', 150)
    place(frame, e, W / 2 + 330, 690 - out * 200, back(prog(t, T(3), .3)), 12 * math.sin(t * 4), 1 - out)
    # strike
    s = ease_out(prog(t, T(4), .35))
    if s > 0:
        d = ImageDraw.Draw(frame)
        x0, x1 = W / 2 - 330, W / 2 - 330 + 660 * s
        yc = 830 - out * 200
        d.line((x0, yc + 25, x1, yc - 25 + 50 * (1 - s) * 0), fill=CORAL + (int(255 * (1 - out)),), width=26)
    n = back(prog(t, T(5) - .05, .3))
    no = text_layer('ЖАСАҒАН ЖОҚ', F_BOLD, 92, fill=None, grad=(PEACH, CORAL), stroke=8, shadow=8)
    place(frame, no, W / 2, 1045 - out * 200, n, -3, 1 - out)


def s_claude(frame, t):
    a, b = T(6) - .15, T(9) - .15
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    k = elastic(prog(t, T(7) - .25, .9))
    # burst ring
    r = ease_out(prog(t, T(7) - .1, .7))
    if 0 < r < 1:
        d = ImageDraw.Draw(frame); R = 120 + r * 520
        d.ellipse((W / 2 - R, 780 - R, W / 2 + R, 780 + R), outline=PEACH + (int(200 * (1 - r)),), width=int(14 * (1 - r)) + 1)
    sp_ = spark(300, CORAL)
    place(frame, sp_, W / 2, 610, k * (1 + .04 * math.sin(t * 6)), t * 40, 1 - out)
    logo = text_layer('Claude', F_LOGO, 190, fill=None, grad=(CREAM, PEACH), glow=(CORAL, 26), shadow=12)
    place(frame, logo, W / 2, 900, k * (1 + out * .3), 0, 1 - out)
    lab = text_layer('МҰНЫ', F_SEMI, 60, fill=CREAM, shadow=6)
    place(frame, lab, W / 2, 400, ease_out(prog(t, T(6) - .1, .3)), 0, 1 - out)
    hand = text_layer('жасады!', F_HAND, 130, fill=LIME, shadow=8)
    place(frame, hand, W / 2 + 170, 1075, back(prog(t, T(8) - .05, .35)), -7, 1 - out)


CARDS = [(9, 'СЦЕНАРИЙ', '📝'), (11, 'МОНТАЖ', '🎬'), (12, 'АНИМАЦИЯ', '✨'), (13, 'СУБТИТР', '💬')]


def s_cards(frame, t):
    a, b = T(9) - .15, T(17) - .12
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    for n, (wi, txt, em) in enumerate(CARDS):
        k = ease_out(prog(t, T(wi) - .1, .4))
        if k <= 0: continue
        y = 470 + n * 165
        x = lerp(W + 500, W / 2, k) - out * (W + 200) * ease_io(clamp(out * 1.6 - n * .12))
        card = rrect((820, 135), 36, (255, 255, 255, 30), outline=(255, 255, 255, 70), width=2, shadow=14)
        place(frame, card, x, y, 1, 0, 1)
        place(frame, emoji(em, 70), x - 330, y)
        place(frame, text_layer(txt, F_BOLD, 66, fill=CREAM, shadow=4), x - 40, y + 2)
        c = back(prog(t, T(wi) + .15, .3))
        chk = rrect((84, 84), 42, CORAL + (255,))
        place(frame, chk, x + 320, y, c)
        place(frame, text_layer('✓', 'fonts/Montserrat.ttf', 60, fill=INK, shadow=0) if False else text_layer('OK', F_BOLD, 34, fill=INK, shadow=0), x + 320, y + 2, c)
    st = elastic(prog(t, T(14) - .05, .7))
    if st > 0:
        stamp = text_layer('бәрінің авторы — Claude', F_HAND, 108, fill=PEACH, glow=(CORAL, 14), shadow=8)
        place(frame, stamp, W / 2, 1165, st * (1 - out * .5), -5, 1 - out)


def s_chat(frame, t):
    a, b = T(17) - .12, T(23) - .15
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    k = back(prog(t, a, .45), 1.4)
    yoff = (1 - k) * 700 + out * -300
    panel = rrect((880, 760), 56, (24, 20, 30, 235), outline=(255, 255, 255, 50), width=2, shadow=22)
    place(frame, panel, W / 2, 770 + yoff, 1, 0, 1 - out)
    # header
    place(frame, rrect((70, 70), 35, CORAL + (255,)), W / 2 - 350, 450 + yoff, 1, 0, 1 - out)
    place(frame, spark(50, CREAM), W / 2 - 350, 450 + yoff, 1, t * 60, 1 - out)
    place(frame, text_layer('Claude', F_LOGO, 46, fill=CREAM, shadow=0), W / 2 - 190, 452 + yoff, 1, 0, 1 - out)
    online = text_layer('онлайн', F_SEMI, 30, fill=LIME, shadow=0)
    place(frame, online, W / 2 + 310, 452 + yoff, 1, 0, 1 - out)
    if out < 1: ImageDraw.Draw(frame).ellipse((W / 2 + 222, 444 + yoff, W / 2 + 238, 460 + yoff), fill=LIME)
    # typed message
    msg = 'Инстаграмға заманауи, өтімді реклама видео жасап бер 🙏'
    lines = ['Инстаграмға заманауи,', 'өтімді реклама', 'видео жасап бер']
    total = sum(len(l) for l in lines)
    typed = int(total * ease_io(prog(t, T(17), T(21) - T(17))))
    bub = rrect((740, 270), 42, (CORAL[0], CORAL[1], CORAL[2], 255))
    bk = back(prog(t, T(17) - .05, .3))
    place(frame, bub, W / 2 + 40, 700 + yoff, bk, 0, 1 - out)
    left = typed
    for i, l in enumerate(lines):
        s = l[:max(0, left)]; left -= len(l)
        if s:
            lay = text_layer(s, F_SEMI, 48, fill=INK, shadow=0)
            place(frame, lay, W / 2 - 290 + lay.width / 2 - 30, 620 + i * 72 + yoff, 1, 0, 1 - out)
    if typed < total and int(t * 4) % 2 == 0 and bk >= 1:
        pass
    # sent badge
    s = back(prog(t, T(21) - .05, .35))
    if s > 0:
        badge = text_layer('1 ХАБАРЛАМА', F_BOLD, 64, fill=None, grad=(CREAM, PEACH), stroke=7, shadow=8)
        place(frame, badge, W / 2, 965 + yoff, s, -4, 1 - out)
        place(frame, emoji('📩', 90), W / 2 + 330, 940 + yoff, s, 14 * math.sin(t * 8), 1 - out)


def s_ready(frame, t):
    a, b = T(23) - .15, T(28) - .15
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    k = back(prog(t, a, .4))
    cx, cy, R = W / 2, 760, 250
    p = ease_io(prog(t, T(23), T(26) - T(23) + .05))
    d = ImageDraw.Draw(frame)
    sc = k * (1 - out * .4); al = 1 - out
    Rr = R * sc
    d.ellipse((cx - Rr, cy - Rr, cx + Rr, cy + Rr), outline=(255, 255, 255, int(40 * al)), width=max(1, int(30 * sc)))
    if p > 0:
        d.arc((cx - Rr, cy - Rr, cx + Rr, cy + Rr), -90, -90 + 360 * p, fill=LIME + (int(255 * al),), width=max(1, int(30 * sc)))
    if p < 1:
        pct = text_layer(f'{int(p * 100)}%', F_BOLD, 120, fill=CREAM, shadow=6)
        place(frame, pct, cx, cy, sc, 0, al)
        lab = text_layer('рендер...', F_HAND, 70, fill=PEACH, shadow=4)
        place(frame, lab, cx, cy + 130 * sc, sc, 0, al)
    else:
        e = emoji('✅', 200)
        place(frame, e, cx, cy, elastic(prog(t, T(26) - .1, .7)) * sc, 0, al)
    lab = text_layer('БІРНЕШЕ МИНУТ', F_SEMI, 60, fill=CREAM, shadow=6)
    place(frame, lab, W / 2, 420, ease_out(prog(t, a, .3)) * sc, 0, al)
    r = elastic(prog(t, T(26) - .1, .7))
    if r > 0:
        ready = text_layer('ДАЙЫН РЕКЛАМА', F_BOLD, 104, fill=None, grad=(LIME, (120, 230, 80)), stroke=9, glow=(LIME, 18), shadow=10)
        place(frame, ready, W / 2, 1115, r * (1 - out * .4), -3, al)


def s_idea(frame, t):
    a, b = T(28) - .15, T(33) - .15
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    k = elastic(prog(t, a, .8))
    q = text_layer('?', F_BOLD, 520, fill=None, grad=(PEACH, CORAL), glow=(CORAL, 30), shadow=14)
    place(frame, q, W / 2 + 230, 700, k * (1 + out), 12 * math.sin(t * 3), (1 - out) * .9)
    bulb = emoji('💡', 260)
    pulse = 1 + .07 * math.sin(t * 10)
    place(frame, bulb, W / 2 - 200, 650, back(prog(t, T(30) - .1, .4)) * pulse * (1 - out), -8 * math.sin(t * 4), 1 - out)
    lab = text_layer('ИДЕЯҢ', F_BOLD, 160, fill=CREAM, stroke=10, sfill=INK, shadow=12)
    place(frame, lab, W / 2, 1000, back(prog(t, T(30) - .1, .35)) * (1 - out), -4, 1 - out)
    lab2 = text_layer('бар ма?', F_HAND, 120, fill=PEACH, shadow=8)
    place(frame, lab2, W / 2 + 200, 1125, back(prog(t, T(31) - .05, .35)), -6, 1 - out)


def s_together(frame, t):
    a, b = T(33) - .15, T(39) - .25
    if not (a <= t < b + .3): return
    out = prog(t, b, .3)
    al = 1 - out
    k1 = back(prog(t, a, .35))
    k2 = back(prog(t, T(35) - .1, .35))
    k3 = elastic(prog(t, T(37) - .1, .8))
    i1 = text_layer('СЕНІҢ ИДЕЯҢ', F_BOLD, 96, fill=CREAM, stroke=8, sfill=INK, shadow=8)
    place(frame, i1, W / 2, 480, k1, 0, al)
    plus = text_layer('+', F_BOLD, 130, fill=CORAL, shadow=6)
    place(frame, plus, W / 2, 615, k2, t * 50, al)
    lg = text_layer('Claude', F_LOGO, 150, fill=None, grad=(CREAM, PEACH), glow=(CORAL, 22), shadow=10)
    place(frame, lg, W / 2, 760, k2, 0, al)
    eq = text_layer('=', F_BOLD, 130, fill=CORAL, shadow=6)
    place(frame, eq, W / 2, 905, k3, 0, al)
    res = text_layer('НӘТИЖЕ', F_BOLD, 130, fill=None, grad=(LIME, (120, 230, 80)), stroke=9, glow=(LIME, 16), shadow=10)
    place(frame, res, W / 2 - 50, 1060, k3, -3, al)
    place(frame, emoji('🚀', 140), W / 2 + 310, 1040 - 30 * math.sin(t * 6), k3, 30, al)


def s_cta(frame, t):
    a = T(39) - .25
    if t < a: return
    k = back(prog(t, a, .4))
    head = text_layer('ҮЙРЕНГІҢ КЕЛСЕ', F_BOLD, 104, fill=CREAM, stroke=9, sfill=INK, shadow=10)
    place(frame, head, W / 2, 470, k, 0, 1)
    sub = text_layer('комментарийге жаз', F_HAND, 104, fill=PEACH, shadow=8)
    place(frame, sub, W / 2, 600, back(prog(t, T(41) - .1, .35)), -4, 1)
    # comment box
    kb = back(prog(t, T(41), .4), 1.5)
    yb = 830 + (1 - kb) * 120
    box = rrect((900, 170), 85, (255, 255, 255, 240), shadow=20)
    place(frame, box, W / 2, yb, 1, 0, kb)
    av = rrect((104, 104), 52, CORAL + (255,))
    place(frame, av, W / 2 - 360, yb, 1, 0, kb)
    place(frame, spark(70, CREAM), W / 2 - 360, yb, 1, t * 40, kb)
    word = 'Claude'
    n = int(len(word) * prog(t, T(42) - .05, .45))
    typed = word[:n]
    if typed:
        tl = text_layer(typed, F_LOGO, 80, fill=INK, shadow=0)
        place(frame, tl, W / 2 - 280 + tl.width / 2 - 40, yb + 2, 1, 0, kb)
        cx_ = W / 2 - 280 + tl.width - 75
    else:
        cx_ = W / 2 - 285
        ph = text_layer('Комментарий...', F_SEMI, 46, fill=(150, 150, 160), shadow=0)
        place(frame, ph, W / 2 - 280 + ph.width / 2 - 30, yb + 2, 1, 0, kb * .9)
    if kb > .5 and int(t * 3) % 2 == 0:
        ImageDraw.Draw(frame).rectangle((cx_ + 8, yb - 42, cx_ + 15, yb + 42), fill=CORAL)
    send = rrect((96, 96), 48, (60, 140, 255, 255) if n == len(word) else (180, 180, 190, 255))
    place(frame, send, W / 2 + 370, yb, 1, 0, kb)
    place(frame, text_layer('➤', 'fonts/Montserrat.ttf', 1, fill=CREAM) if False else text_layer('>', F_BOLD, 56, fill=(255, 255, 255), shadow=0), W / 2 + 374, yb, 1, 0, kb)
    # click ripple after typed
    ck = prog(t, T(44) + .5, .5)
    if 0 < ck < 1:
        R = 50 + 80 * ck
        ImageDraw.Draw(frame).ellipse((W / 2 + 370 - R, yb - R, W / 2 + 370 + R, yb + R), outline=(255, 255, 255, int(255 * (1 - ck))), width=6)
    # bouncing arrows
    for j in range(3):
        aa = prog(t, T(41) + j * .1, .3)
        bounce = 22 * abs(math.sin(t * 5 + j * .6))
        place(frame, emoji('👇', 110), W / 2 + (j - 1) * 230, 1040 + bounce, back(aa), 0, aa)
    # final big Claude at the bottom
    fk = elastic(prog(t, TE(44) + .3, .9))
    if fk > 0:
        glowp = 1 + .05 * math.sin(t * 6)
        place(frame, spark(150, CORAL), W / 2 - 330, 1390, fk, t * 70, 1)
        big = text_layer('Claude', F_LOGO, 170, fill=None, grad=(CREAM, PEACH), glow=(CORAL, 34), shadow=14)
        place(frame, big, W / 2 + 60, 1390, fk * glowp, 0, 1)


def flashes(frame, t):
    """Quick white flash + zoom punch at scene changes."""
    for c in CUTS:
        x = (t - c) / .14
        if 0 <= x < 1:
            ov = Image.new('RGBA', (W, H), (255, 245, 235, int(70 * (1 - x))))
            frame.alpha_composite(ov)


CUTS = [T(1) - .1, T(6) - .15, T(9) - .15, T(17) - .12, T(23) - .15, T(28) - .15, T(33) - .15, T(39) - .25]
POPS = [T(w) for w, *_ in CARDS] + [T(14), T(21), T(26), T(30), T(37), T(42), TE(44) + .3]


def camera(t):
    """Zoom punch on cuts."""
    z = 1.0
    for c in [0.05] + CUTS:
        x = prog(t, c, .45)
        if 0 < x < 1: z = max(z, 1 + .06 * (1 - ease_out(x)))
    return z


def render_frame(t):
    fr = background(t)
    particles(fr, t)
    for s in (s_stop, s_human, s_claude, s_cards, s_chat, s_ready, s_idea, s_together, s_cta):
        s(fr, t)
    z = camera(t)
    if z > 1.001:
        cw, ch = W / z, H / z
        fr = fr.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BILINEAR)
    pill_header(fr, t)
    if t < TE(44) + .2: subtitles(fr, t)
    flashes(fr, t)
    return fr.convert('RGB')


os.makedirs('out', exist_ok=True)
if args.still:
    for s in args.still:
        render_frame(s).save(f'/tmp/claude-0/s/646480641497/scratchpad/still_{s:05.2f}.png')
    raise SystemExit

# audio
subprocess.run(['python3', 'claude_ad/music.py', f'{DUR:.2f}', ','.join(f'{c:.3f}' for c in CUTS), ','.join(f'{p:.3f}' for p in POPS)], check=True)
nframes = int(DUR * FPS)
silent = 'claude_ad/frames_tmp.mp4'
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', silent], stdin=subprocess.PIPE)
for i in range(nframes):
    p.stdin.write(render_frame(i / FPS).tobytes())
    if i % 60 == 0: print(f'{i}/{nframes}', flush=True)
p.stdin.close(); p.wait()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', 'claude_ad/voice.mp3', '-i', 'claude_ad/music.wav',
                '-filter_complex',
                f'[1:a]adelay={int(VO * 1000)}|{int(VO * 1000)},aformat=channel_layouts=stereo,highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,volume=1.6[v];'
                '[2:a]volume=0.16[m];[v][m]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]',
                '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', 'out/claude_ad.mp4'], check=True)
os.remove(silent)

# SRT
def ts(x):
    ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
with open('out/claude_ad.srt', 'w', encoding='utf-8') as f:
    for n, g in enumerate([[0]] + GROUPS, 1):
        f.write(f"{n}\n{ts(T(g[0]))} --> {ts(TE(g[-1]) + .1)}\n{' '.join(disp(words[i]['w']) for i in g)}\n\n")
print('done -> out/claude_ad.mp4')
