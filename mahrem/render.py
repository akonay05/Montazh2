"""Mahrem Dopamine — Instagram Reels (1080x1920) selling video.
Inputs : src/poster.jpg, words.json + voice.wav (python3 tts.py), tmp/music.wav (python3 music.py)
Output : out/mahrem_reels.mp4, out/mahrem_subtitles.srt
  python3 render.py [--preview SECONDS] [--still T1,T2,...]
"""
import json, math, argparse, subprocess, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS = 1080, 1920, 30
ap = argparse.ArgumentParser(); ap.add_argument('--preview', type=float); ap.add_argument('--still')
args = ap.parse_args()
os.makedirs('out', exist_ok=True)
ROOT = os.path.dirname(os.path.abspath(__file__)) + '/..'
SANS, SCRIPT = ROOT + '/fonts/Montserrat.ttf', ROOT + '/fonts/BadScript-Regular.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
RED = (190, 22, 48); DARK = (70, 30, 40); PINK = (236, 92, 128); WHITE = (255, 255, 255)

def sans(size, weight='Bold'):
    f = ImageFont.truetype(SANS, size); f.set_variation_by_name(weight); return f

V = json.load(open('words.json', encoding='utf-8'))
LINES = V['lines']; VOICE_END = V['total']; DUR = VOICE_END + 2.6
LS = [l['start'] for l in LINES] + [DUR]
def wt(li, k): return LINES[li]['words'][k][0]          # start time of k-th word of line li

# ---------------------------------------------------------------- helpers
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3
def back(x):
    x = min(max(x, 0), 1); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def shadowed(im, radius=34, shadow=28, border=0):
    """rounded corners + soft drop shadow"""
    im = im.convert('RGBA'); w, h = im.size
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    im.putalpha(m); p = shadow * 2
    out = Image.new('RGBA', (w + 2 * p, h + 2 * p), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0); ImageDraw.Draw(sh).rounded_rectangle((p, p + 14, p + w, p + h + 14), radius, fill=95)
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    out = Image.composite(Image.new('RGBA', out.size, (150, 30, 60, 255)), out, sh)
    out.putalpha(sh)
    out.alpha_composite(im, (p, p))
    return out

POSTER = Image.open('src/poster.jpg').convert('RGB')
def crop(box, width, sharpen=True, pad=0):
    c = POSTER.crop(box); s = width / c.width
    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    if sharpen: c = c.filter(ImageFilter.UnsharpMask(2, 70, 2))
    c = ImageEnhance.Color(c).enhance(1.08)
    if pad:
        bg = Image.new('RGB', (c.width + 2 * pad, c.height + 2 * pad), WHITE); bg.paste(c, (pad, pad)); c = bg
    return c

def text_img(txt, font, color, stroke=0, stroke_col=None, glow=None, shadow=True):
    bb = font.getbbox(txt, stroke_width=stroke); pad = 40
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    base = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(base)
    d.text((pad - bb[0], pad - bb[1]), txt, font=font, fill=color, stroke_width=stroke, stroke_fill=stroke_col or color)
    a = base.split()[3]; out = Image.new('RGBA', (w, h))
    if shadow:
        s = Image.new('RGBA', (w, h), (90, 10, 30, 0)); s.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * .35)); out = s
    if glow:
        g = Image.new('RGBA', (w, h), glow + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(18)).point(lambda v: min(255, v * 1.1)))
        out = Image.alpha_composite(out, g)
    return Image.alpha_composite(out, base)

def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new('RGBA', (180, 180)); ImageDraw.Draw(im).text((20, 20), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); s = size / im.height
    return im.resize((max(1, int(im.width * s)), size), Image.LANCZOS)

def hstack(parts, gap=14):
    w = sum(p.width for p in parts) + gap * (len(parts) - 1); h = max(p.height for p in parts)
    out = Image.new('RGBA', (w, h)); x = 0
    for p in parts: out.alpha_composite(p, (x, (h - p.height) // 2)); x += p.width + gap
    return out

def pill(txt, font, fg, bg, padx=48, pady=26, icon=None):
    t = text_img(txt, font, fg, shadow=False)
    if icon: t = hstack([icon, t], 4)
    w, h = t.width + 2 * padx - 60, t.height + 2 * pady - 60
    out = Image.new('RGBA', (w, h)); ImageDraw.Draw(out).rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=bg)
    out.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
    return shadowed(out, radius=h // 2, shadow=18)

def paste(frame, sp, cx, cy, alpha=1., scale=1., rot=0.):
    if alpha <= .01 or scale <= .01: return
    if rot: sp = sp.rotate(rot, Image.BICUBIC, expand=True)
    if abs(scale - 1) > .003: sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BILINEAR)
    if alpha < .99:
        sp = sp.copy(); sp.putalpha(sp.split()[3].point(lambda v: int(v * alpha)))
    frame.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))

# ---------------------------------------------------------------- assets
TITLE = shadowed(crop((0, 425, 1186, 800), 1000))
CAN = shadowed(crop((25, 800, 720, 1480), 900))
CAN_S = shadowed(crop((25, 800, 720, 1480), 640))
FLOWER = shadowed(crop((600, 400, 1186, 1070), 880))
NOTE = shadowed(crop((800, 1050, 1170, 1300), 800), radius=12)
BRAIN = shadowed(crop((720, 1310, 1170, 1500), 960))
SUPPORT = shadowed(crop((35, 1715, 425, 2000), 980))
USAGE = shadowed(crop((430, 1715, 765, 2000), 860))
ADV = shadowed(crop((760, 1715, 1160, 2000), 940))
BADGES = shadowed(crop((40, 2005, 1150, 2085), 1010, pad=10), radius=26)
FOOTER = shadowed(crop((250, 2085, 940, 2168), 1000), radius=40)
ING = [shadowed(crop((cx - 92, 1545, cx + 92, 1702), 300, pad=8), radius=30) for cx in (175, 360, 527, 690, 857, 1022)]

F_HEAD = sans(78, 'ExtraBold'); F_HEAD_S = sans(60, 'ExtraBold'); F_SCRIPT = ImageFont.truetype(SCRIPT, 96)
def headline(txt, col=RED, f=None): return text_img(txt, f or F_HEAD, col)
def script(txt, col=PINK, size=96): return text_img(txt, ImageFont.truetype(SCRIPT, size), col, glow=(255, 200, 215))

# hook
F_HOOK = sans(92, 'ExtraBold')
HOOK1 = [text_img('Көңіл-күй жоқ,', F_HOOK, WHITE, shadow=True), text_img('бәрі шаршатты ма?', F_HOOK, WHITE, shadow=True)]
HOOK_TIRED = emoji('😮‍💨', 120)
HOOK2a = text_img('Әйелге керегі —', sans(84, 'Bold'), WHITE)
HOOK2b = text_img('тыныштық', ImageFont.truetype(SCRIPT, 140), WHITE, stroke=1, glow=(230, 60, 120))
HOOK2c = text_img('пен', sans(70, 'Bold'), WHITE)
HOOK2d = text_img('ДОФАМИН', sans(150, 'Black'), WHITE, glow=(255, 60, 120))
T_REVEAL = wt(1, 4)              # word «дофамин» — colours burst in

# per-scene extras
SPARK = emoji('✨', 90); HEART = emoji('💗', 100); TEA = emoji('☕', 70); MAIL = emoji('📩', 72); POINT = emoji('👇', 90)
CTA = pill('ДИРЕКТКЕ ЖАЗЫҢЫЗ', sans(64, 'ExtraBold'), WHITE, RED, icon=MAIL)
PILL_USE = pill('1 саше  =  1 кесе', sans(56, 'ExtraBold'), WHITE, PINK, icon=TEA)
PILL_DAY = pill('күніне 1 рет', sans(52, 'Bold'), RED, WHITE)
TAGS = [pill(s, sans(44, 'Bold'), RED, WHITE, padx=40, pady=20, icon=emoji(e, 52)) for e, s in (('🌿', 'Табиғи құрам'), ('🚫', 'Қантсыз'), ('🚫', 'ГМО-сыз'))]

# ---------------------------------------------------------------- background
BW, BH = 540, 960
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
top, bot = np.array((255, 241, 244), np.float32), np.array((247, 200, 212), np.float32)
tt = (yy / BH)[..., None]
PINKBG = top * (1 - tt) + bot * tt
d = np.sqrt(((xx - BW * .5) / BW) ** 2 + ((yy - BH * .42) / BH) ** 2)[..., None]
PINKBG = PINKBG + np.array((10, 6, 6)) * np.exp(-(d / .3) ** 2)
PINK_BG = Image.fromarray(np.clip(PINKBG, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert('RGBA')
# sad/grey hook background from the flower photo
g = POSTER.crop((560, 380, 1186, 1100)); g = g.resize((W, int(W * g.height / g.width)), Image.LANCZOS)
g = g.crop((0, 0, W, min(g.height, H))).resize((int(W * 1.25), int(H * 1.25)), Image.BICUBIC)
SAD = ImageEnhance.Brightness(ImageEnhance.Color(g.filter(ImageFilter.GaussianBlur(14))).enhance(.08)).enhance(.42).convert('RGBA')
COLOR_HOOK = ImageEnhance.Brightness(g.filter(ImageFilter.GaussianBlur(10))).enhance(.85).convert('RGBA')

def bubble(r):
    s = int(r * 2 + 8); im = Image.new('RGBA', (s, s)); d = ImageDraw.Draw(im); c = s / 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 50), outline=(255, 255, 255, 150), width=max(2, r // 10))
    d.ellipse((c - r * .55, c - r * .65, c - r * .15, c - r * .3), fill=(255, 255, 255, 190))
    return im.filter(ImageFilter.GaussianBlur(1))
def petal(r, col):
    im = Image.new('RGBA', (r * 3, r * 3)); d = ImageDraw.Draw(im)
    for k in range(5):
        a = k * 2 * math.pi / 5; x, y = 1.5 * r + math.cos(a) * r * .55, 1.5 * r + math.sin(a) * r * .55
        d.ellipse((x - r * .55, y - r * .55, x + r * .55, y + r * .55), fill=col)
    d.ellipse((1.2 * r, 1.2 * r, 1.8 * r, 1.8 * r), fill=(170, 20, 40, 230))
    return im.filter(ImageFilter.GaussianBlur(1.2))
rng = np.random.default_rng(3)
PARTS = []
for i in range(22):
    r = int(rng.uniform(14, 46)); kind = 'b' if i < 15 else 'p'
    sp = bubble(r) if kind == 'b' else petal(r // 2 + 8, (230, 60, 90, 200) if i % 2 else (245, 140, 170, 210))
    PARTS.append(dict(sp=sp, x=rng.uniform(0, W), y=rng.uniform(0, H), vy=rng.uniform(-60, -18), vx=rng.uniform(-12, 12),
                      ph=rng.uniform(0, 6.3), rot=rng.uniform(-40, 40), kind=kind))
def particles(frame, t, alpha):
    for p in PARTS:
        y = (p['y'] + p['vy'] * t) % (H + 200) - 100; x = p['x'] + p['vx'] * t + 30 * math.sin(t * .7 + p['ph'])
        sp = p['sp'] if p['kind'] == 'b' else p['sp'].rotate(p['rot'] * t, Image.BILINEAR)
        paste(frame, sp, x % W, y, alpha * (.9 if p['kind'] == 'b' else .75))

# ---------------------------------------------------------------- scenes
# each scene: list of (sprite, cx, cy, appear_time, anim, extra) ; anim in pop/up/left/right/fade
def S(i): return LS[i] - .12
SCENES = [
  # 2: product reveal
  dict(t0=S(2), t1=S(3), items=[
    (script('Таныс болыңыз', RED, 100), W / 2, 150, S(2) + .05, 'up', 0),
    (TITLE, W / 2, 400, S(2) + .3, 'up', 0),
    (CAN, W / 2, 1010, wt(2, 2) - .15, 'pop', 1),
    (SPARK, 930, 640, wt(2, 2) + .3, 'pop', 0), (SPARK, 150, 1300, wt(2, 3), 'pop', 0)]),
  # 3: ingredients — tiles pop on each word
  dict(t0=S(3), t1=S(4), items=[
    (headline('ҚҰРАМЫ'), W / 2, 170, S(3), 'up', 0),
    (script('табиғи күш', PINK, 90), W / 2, 285, S(3) + .3, 'up', 0),
    (ING[0], 205, 520, wt(3, 1), 'pop', 0), (ING[1], 540, 520, wt(3, 2), 'pop', 0), (ING[2], 875, 520, wt(3, 4), 'pop', 0),
    (ING[3], 205, 830, wt(3, 6), 'pop', 0), (ING[4], 540, 830, wt(3, 6) + .25, 'pop', 0), (ING[5], 875, 830, wt(3, 7), 'pop', 0),
    (CAN_S, W / 2, 1335, wt(3, 7) + .4, 'up', 1)]),
  # 4: mood / dopamine complex
  dict(t0=S(4), t1=S(5), items=[
    (headline('КӨҢІЛ-КҮЙ  ↑'), W / 2, 160, S(4), 'up', 0),
    (BRAIN, W / 2, 420, S(4) + .15, 'left', 1),
    (NOTE, W / 2, 960, wt(4, 3) - .1, 'pop', 2),
    (SPARK, 890, 700, wt(4, 5), 'pop', 0)]),
  # 5: hormones, skin, hair, nails
  dict(t0=S(5), t1=S(6), items=[
    (script('Ішкі сұлулық', PINK, 104), W / 2, 150, S(5), 'up', 0),
    (headline('пен ГАРМОНИЯ', RED, F_HEAD_S), W / 2, 260, S(5) + .2, 'up', 0),
    (SUPPORT, W / 2, 900, S(5) + .2, 'wipe', 1),
    (HEART, 910, 470, wt(5, 3), 'pop', 0)]),
  # 6: usage
  dict(t0=S(6), t1=S(7), items=[
    (headline('ҚОЛДАНУ ОҢАЙ'), W / 2, 160, S(6), 'up', 0),
    (USAGE, W / 2, 740, S(6) + .2, 'pop', 1),
    (PILL_USE, W / 2, 1240, wt(6, 2), 'up', 0),
    (PILL_DAY, W / 2, 1370, wt(6, 8), 'up', 0)]),
  # 7: natural, no sugar
  dict(t0=S(7), t1=S(8), items=[
    (headline('НЕГІЗГІ АРТЫҚШЫЛЫҚ'), W / 2, 160, S(7), 'up', 0),
    (ADV, W / 2, 620, S(7) + .1, 'right', 1),
    (BADGES, W / 2, 1010, S(7) + .5, 'up', 0),
    (TAGS[0], 330, 1200, wt(7, 1), 'pop', 0), (TAGS[1], 760, 1200, wt(7, 2), 'pop', 0), (TAGS[2], W / 2, 1320, wt(7, 3) + .3, 'pop', 0)]),
  # 8: love yourself
  dict(t0=S(8), t1=S(9), items=[
    (script('Өзіңізге махаббат', RED, 108), W / 2, 190, S(8), 'up', 0),
    (script('— күн сайын!', PINK, 100), W / 2 + 60, 320, wt(8, 2), 'up', 0),
    (CAN, W / 2, 990, S(8) + .1, 'fade', 1),
    (HEART, 880, 470, wt(8, 1), 'pop', 0)]),
  # 9: life becomes lovelier
  dict(t0=S(9), t1=S(10), items=[
    (FLOWER, W / 2, 700, S(9), 'fade', 1),
    (FOOTER, W / 2, 1290, wt(9, 2), 'up', 0)]),
  # 10: CTA
  dict(t0=S(10), t1=DUR + 1, items=[
    (TITLE, W / 2, 330, S(10), 'up', 0),
    (CAN_S, W / 2, 870, S(10) + .15, 'pop', 1),
    (text_img('Тапсырыс беру үшін', sans(62, 'Bold'), DARK), W / 2, 1265, wt(10, 0), 'up', 0),
    (CTA, W / 2, 1400, wt(10, 3), 'pop', 3),
    (POINT, W / 2, 1560, wt(10, 4) + .3, 'up', 4)]),
]

def draw_item(frame, it, t, sa, scene_len_t):
    sp, cx, cy, ta, anim, extra = it
    p = (t - ta) / (.55 if anim in ('pop', 'fade') else .5)
    if p <= 0: return
    a = ease(p) * sa; sc = 1; dx = dy = 0; rot = 0
    if anim == 'pop': sc = .55 + .45 * back(p); a = min(1, p * 2.5) * sa
    elif anim == 'up': dy = (1 - ease(p)) * 60
    elif anim == 'left': dx = -(1 - ease(p)) * 250
    elif anim == 'right': dx = (1 - ease(p)) * 250
    elif anim == 'fade': sc = 1.08 - .08 * ease(p)
    if extra == 1: sc *= 1 + .035 * min(scene_len_t, 6) / 6               # slow ken-burns push-in
    if extra == 2: rot = 3 * math.sin(t * 1.3) * .4 - 2                     # pinned note sway
    if extra == 3: sc *= 1 + .045 * max(0, math.sin((t - ta) * 5.5)) if p >= 1 else 1   # CTA pulse
    if extra == 4: dy += 16 * math.sin((t - ta) * 6)
    if anim == 'wipe':
        k = ease((t - ta) / 5.2); sp = sp.copy(); m = Image.new('L', sp.size, 0)
        hh = int(sp.height * (.22 + .78 * k)); ImageDraw.Draw(m).rectangle((0, 0, sp.width, hh), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(24)); sp.putalpha(Image.fromarray(np.minimum(np.asarray(sp.split()[3]), np.asarray(m))))
        a = min(1, p * 2) * sa
    paste(frame, sp, cx + dx, cy + dy, a, sc, rot)

# ---------------------------------------------------------------- subtitles (word-by-word karaoke)
F_SUB = sans(52, 'Bold'); SUB_Y = 1700; SUB_MAXW = 900
DISPLAY = {'Махрем': 'Mahrem', 'Дофамин': 'Dopamine'}
sub_chunks = []
for li, L in enumerate(LINES):
    if li < 2: continue                               # hook lines are shown as big titles
    ws = L['words']; cur = []
    for k, (s, e, w) in enumerate(ws):
        cur.append((s, e, DISPLAY.get(w, w)))
        txt = ' '.join(x[2] for x in cur)
        if len(cur) >= 4 or len(txt) > 19 or k == len(ws) - 1:
            sub_chunks.append(dict(words=cur, li=li)); cur = []
for c in sub_chunks: c['t0'] = c['words'][0][0] - .08
for i, c in enumerate(sub_chunks):
    nxt = sub_chunks[i + 1]['t0'] if i + 1 < len(sub_chunks) else DUR
    c['t1'] = min(nxt - .14, c['words'][-1][1] + .6)
    # pre-render normal + active versions of each word
    c['spr'] = [(text_img(w, F_SUB, DARK, shadow=False), text_img(w, F_SUB, RED, shadow=False)) for _, _, w in c['words']]
SPACE = 4
def draw_sub(frame, t):
    for c in sub_chunks:
        if not (c['t0'] <= t <= c['t1'] + .15): continue
        a = ease((t - c['t0']) / .15) * (1 - ease((t - c['t1']) / .15))
        widths = [s[0].width - 80 for s in c['spr']]; tw = sum(widths) + 22 * (len(widths) - 1)
        ph = 112; pw = tw + 90
        box = Image.new('RGBA', (pw, ph)); ImageDraw.Draw(box).rounded_rectangle((0, 0, pw - 1, ph - 1), 56, fill=(255, 255, 255, 235))
        x = 45
        for (s, e, w), (n, act), ww in zip(c['words'], c['spr'], widths):
            sp = act if s - .05 <= t else n
            if s - .05 <= t < e + .1 and t < c['t1']:
                hl = Image.new('RGBA', (ww + 24, ph - 30)); ImageDraw.Draw(hl).rounded_rectangle((0, 0, ww + 23, ph - 31), 30, fill=(255, 214, 224, 255))
                box.alpha_composite(hl, (x - 12, 15))
            box.alpha_composite(sp, (x - 40, (ph - sp.height) // 2))
            x += ww + 22
        paste(frame, shadowed(box, radius=56, shadow=14), W / 2, SUB_Y + (1 - a) * 20, a)

# SRT
def ts(t): t = max(t, 0); return f"{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(t*1000%1000):03}"
with open('out/mahrem_subtitles.srt', 'w', encoding='utf-8') as f:
    for i, L in enumerate(LINES, 1):
        txt = ' '.join(DISPLAY.get(w[2], w[2]) for w in L['words'])
        f.write(f"{i}\n{ts(L['start'])} --> {ts(L['start'] + L['dur'] + .2)}\n{txt}\n\n")

# ---------------------------------------------------------------- frame
def render(t):
    # -------- background
    if t < T_REVEAL:
        z = 1 + .04 * t / T_REVEAL
        frame = Image.new('RGBA', (W, H)); paste(frame, SAD, W / 2, H / 2, 1, z * .85)
    else:
        frame = PINK_BG.copy()
        k = ease((t - T_REVEAL) / .5)
        hook_end = S(2)
        if t < hook_end + .5:   # coloured flower bg during the "dopamine" moment, then fade into pink
            fa = (1 - ease((t - hook_end) / .5))
            paste(frame, COLOR_HOOK, W / 2, H / 2, fa, 1.04 + .03 * (t - T_REVEAL))
        particles(frame, t, k)
    # -------- hook text
    if t < S(2) + .4:
        out = 1 - ease((t - S(2)) / .4)
        if t < LS[1] + .1:
            for k, sp in enumerate(HOOK1):
                st = (wt(0, 0) - .1) if k == 0 else wt(0, 2) - .1
                p = ease((t - st) / .45)
                paste(frame, sp, W / 2, 780 + k * 130 + (1 - p) * 40, p * (1 - ease((t - LS[1] + .1) / .3)))
            p = ease((t - wt(0, 3)) / .5); paste(frame, HOOK_TIRED, W / 2, 1100, p * (1 - ease((t - LS[1] + .1) / .3)), .7 + .3 * back((t - wt(0, 3)) / .5))
        else:
            if t > T_REVEAL - .02 and t < T_REVEAL + .35:   # flash
                fl = Image.new('RGBA', (W, H), (255, 255, 255, int(220 * (1 - (t - T_REVEAL) / .35)))); frame.alpha_composite(fl)
            items = [(HOOK2a, 640, wt(1, 0)), (HOOK2b, 790, wt(1, 2)), (HOOK2c, 900, wt(1, 3))]
            for sp, y, st in items:
                p = ease((t - st + .05) / .4); paste(frame, sp, W / 2, y + (1 - p) * 40, p * out)
            p = (t - T_REVEAL) / .6
            if p > 0:
                paste(frame, HOOK2d, W / 2, 1060, min(1, p * 2) * out, (.5 + .5 * back(p)) * (1 + .02 * math.sin(t * 6)))
                paste(frame, SPARK, 870, 960, min(1, p * 2) * out, .6 + .4 * back(p))
                paste(frame, SPARK, 210, 1170, min(1, p * 1.5) * out, .5 + .4 * back(p - .3))
    # -------- scenes
    for sc in SCENES:
        if not (sc['t0'] - .01 <= t <= sc['t1'] + .35): continue
        sa = 1 - ease((t - sc['t1']) / .35)
        for it in sc['items']: draw_item(frame, it, t, sa, t - sc['t0'])
    draw_sub(frame, t)
    # -------- final soft fade
    if t > DUR - .6:
        frame.alpha_composite(Image.new('RGBA', (W, H), (255, 240, 244, int(255 * ease((t - DUR + .6) / .6)))))
    return frame.convert('RGB')

if args.still:
    for s in args.still.split(','):
        render(float(s)).save(f'tmp/still_{s}.jpg', quality=85)
    raise SystemExit

dur = min(DUR, args.preview) if args.preview else DUR
nf = int(dur * FPS)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'voice.wav', '-i', 'tmp/music.wav', '-filter_complex',
    f'[1]volume=0.16,atrim=0:{DUR:.2f}[m];[0]volume=1.6,apad=pad_dur=4,atrim=0:{DUR:.2f}[v];'
    f'[m][v]sidechaincompress=threshold=0.05:ratio=3:attack=20:release=400[md];[0]volume=1.6,apad=pad_dur=4,atrim=0:{DUR:.2f}[v2];'
    f'[md][v2]amix=inputs=2:normalize=0,alimiter=limit=0.95,afade=t=out:st={DUR-1.2:.2f}:d=1.2[o]', '-map', '[o]', '-ar', '44100', 'tmp/mix.wav'], check=True)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', 'tmp/mix.wav', '-t', f'{dur:.2f}', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
    '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', 'out/mahrem_reels.mp4'],
    stdin=subprocess.PIPE)
for fi in range(nf):
    enc.stdin.write(render(fi / FPS).tobytes())
    if fi % 300 == 0: print(f'{fi}/{nf}', flush=True)
enc.stdin.close(); enc.wait()
print('done out/mahrem_reels.mp4', round(dur, 1), 's')
