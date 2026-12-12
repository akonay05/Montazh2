import numpy as np, subprocess, sys, math, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '.')
from timeline import PAGES, Z, WHIP, DUR

W, H, FPS = 1080, 1920, 30
NF = int(round(DUR * FPS))
SRC = '../vid/v.mov'
FD = 'fonts/'
BOR = (110, 20, 35); CREAM = (244, 236, 225); PEACH = (246, 220, 192); ESP = (42, 30, 26)

_fc = {}
def F(w, s):
    k = (w, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + {9: 'Montserrat_900Black.ttf', 8: 'Montserrat_800ExtraBold.ttf', 7: 'Montserrat_700Bold.ttf'}[w], s)
    return _fc[k]

# ---------------- easing ----------------
def cl(x, a=0., b=1.): return max(a, min(b, x))
def e_out(x): x = cl(x); return 1 - (1 - x) ** 3
def e_inout(x): x = cl(x); return 3 * x * x - 2 * x ** 3
def e_back(x, k=1.7):
    x = cl(x); x -= 1; return x * x * ((k + 1) * x + k) + 1
def prog(t, t0, d): return cl((t - t0) / d)

# ---------------- sprite helpers ----------------
def shadowed(img, blur=10, off=(0, 6), alpha=0.55, pad=30):
    w, h = img.size
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: int(v * alpha))
    blk = Image.new('RGBA', img.size, (25, 12, 10, 255)); blk.putalpha(a)
    sh.paste(blk, (pad + off[0], pad + off[1]), blk)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.alpha_composite(out, sh)
    out.alpha_composite(img, (pad, pad))
    return out

def icon(kind, s, col):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lw = max(3, s // 7)
    if kind == 'check':
        d.line([(s*.15, s*.55), (s*.42, s*.8), (s*.88, s*.22)], fill=col, width=lw, joint='curve')
    elif kind == 'star':
        c = s / 2; pts = []
        for i in range(8):
            r = s * .5 if i % 2 == 0 else s * .16; a = i * math.pi / 4 - math.pi / 2
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=col)
    elif kind == 'sun':
        c = s / 2; d.ellipse([c - s*.2, c - s*.2, c + s*.2, c + s*.2], fill=col)
        for i in range(8):
            a = i * math.pi / 4
            d.line([(c + s*.3*math.cos(a), c + s*.3*math.sin(a)), (c + s*.47*math.cos(a), c + s*.47*math.sin(a))], fill=col, width=max(2, lw - 2))
    elif kind == 'arrow':
        d.line([(s*.12, s*.5), (s*.8, s*.5)], fill=col, width=lw)
        d.polygon([(s*.55, s*.2), (s*.92, s*.5), (s*.55, s*.8)], fill=col)
    elif kind == 'heart':
        heart_draw(d, s, col)
    return im

def heart_draw(d, s, col):
    pts = []
    for i in range(120):
        t = i / 120 * 2 * math.pi
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        pts.append((s/2 + x * s / 36, s/2 - y * s / 36 - s * .03))
    d.polygon(pts, fill=col)

def pill(text, size=40, bg=BOR, fg=(255, 255, 255), ic=None, ic_right=False, rot=0, padx=None, pady=None, w=8, border=None, sh=True, radius=None):
    f = F(w, size)
    bb = f.getbbox(text); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    padx = padx if padx is not None else int(size * .55); pady = pady if pady is not None else int(size * .38)
    isz = int(size * .95) if ic else 0; gap = int(size * .3) if ic else 0
    Wd = tw + 2 * padx + isz + gap; Ht = int(size * 1.0) + 2 * pady
    im = Image.new('RGBA', (Wd, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = radius if radius is not None else Ht // 2
    d.rounded_rectangle([0, 0, Wd - 1, Ht - 1], r, fill=bg, outline=border, width=3 if border else 0)
    x = padx + (0 if ic_right or not ic else isz + gap)
    ty = (Ht - size) // 2 - int(size * .02)
    d.text((x - bb[0], ty + (size - th) // 2 - bb[1] + int(size*.02)), text, font=f, fill=fg)
    if ic:
        ix = Wd - padx - isz if ic_right else padx
        ii = icon(ic, isz, fg); im.alpha_composite(ii, (ix, (Ht - isz) // 2))
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return shadowed(im, 12, (0, 8), .45) if sh else im

def text_spr(text, size, fill=(255, 255, 255), w=8, stroke_col=None, offset_col=None, off=10, shadow=True):
    f = F(w, size); bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = 8
    im = Image.new('RGBA', (tw + 2 * pad + off, th + 2 * pad + off), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if offset_col: d.text((pad - bb[0], pad - bb[1] + off), text, font=f, fill=offset_col)
    d.text((pad - bb[0], pad - bb[1]), text, font=f, fill=fill)
    return shadowed(im, 14, (0, 5), .7) if shadow else im

def sphere(col, d, ring=True):
    n = d * 2
    y, x = np.mgrid[0:n, 0:n] / n * 2 - 1
    r = np.sqrt(x ** 2 + y ** 2)
    lx, ly = -.4, -.45
    shade = np.clip(1 - .55 * np.sqrt((x - lx) ** 2 + (y - ly) ** 2), 0.25, 1)
    spec = np.exp(-(((x + .35) ** 2 + (y + .4) ** 2) / .03)) * .55
    c = np.array(col, float)
    rgb = c * shade[..., None] + 255 * spec[..., None]
    if ring:
        rgb = np.where((r > .86)[..., None], 255, rgb)
    a = np.clip((1 - r) * n * .5, 0, 1) * 255
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), 'RGBA').resize((d, d), Image.LANCZOS)
    return shadowed(im, 10, (0, 8), .45, 24)

def heart_spr(s):
    im = Image.new('RGBA', (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    heart_draw(d, s * 2, (176, 40, 62))
    hl = Image.new('RGBA', im.size, (0, 0, 0, 0)); dh = ImageDraw.Draw(hl)
    dh.ellipse([s * .55, s * .45, s * .95, s * .85], fill=(255, 200, 210, 150))
    hl = hl.filter(ImageFilter.GaussianBlur(s * .08))
    a = im.split()[3]; hl2 = Image.new('RGBA', im.size, (0, 0, 0, 0)); hl2.paste(hl, (0, 0), a)
    im = Image.alpha_composite(im, hl2).resize((s, s), Image.LANCZOS)
    return shadowed(im, 10, (0, 8), .45)

def cloud_spr(s):
    im = Image.new('RGBA', (s * 2, int(s * 1.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for cx, cy, r in [(.55, .75, .38), (.95, .55, .5), (1.4, .72, .4), (1.0, .85, .42)]:
        d.ellipse([s * (cx - r), s * (cy - r), s * (cx + r), s * (cy + r)], fill=(255, 255, 255, 245))
    im = im.filter(ImageFilter.GaussianBlur(2))
    return shadowed(im, 14, (0, 10), .35)

def feather_spr(s, ang):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([s * .38, s * .05, s * .62, s * .85], fill=(255, 250, 244, 235))
    d.line([(s * .5, s * .1), (s * .5, s * .97)], fill=(220, 200, 185, 255), width=max(2, s // 30))
    im = im.filter(ImageFilter.GaussianBlur(1)).rotate(ang, resample=Image.BICUBIC, expand=True)
    return shadowed(im, 8, (0, 5), .3, 16)

def star_spr(s):
    im = icon('star', s, (255, 255, 255))
    g = im.filter(ImageFilter.GaussianBlur(s * .12))
    out = Image.new('RGBA', (s, s), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(g); out.alpha_composite(im)
    return out

def ring_spr(d):
    n = d + 80; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([40, 40, 40 + d, 40 + d], outline=(255, 255, 255, 255), width=10)
    g = im.filter(ImageFilter.GaussianBlur(14))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    gb = Image.new('RGBA', im.size, BOR + (0,)); gb.putalpha(g.split()[3]); out.alpha_composite(gb); out.alpha_composite(gb)
    out.alpha_composite(im)
    return out

def cta_spr():
    Wc, Hc = 780, 360
    im = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, Wc - 1, Hc - 1], 48, fill=CREAM + (255,))
    f1 = F(8, 44); t1 = 'Тапсырыс беру үшін'
    bb = f1.getbbox(t1); d.text(((Wc - (bb[2] - bb[0])) // 2 - bb[0], 40 - bb[1]), t1, font=f1, fill=ESP)
    f2 = F(9, 104); t2 = 'жекеге'
    bb = f2.getbbox(t2); d.text(((Wc - (bb[2] - bb[0])) // 2 - bb[0], 108 - bb[1]), t2, font=f2, fill=BOR)
    return shadowed(im, 22, (0, 16), .5, 40)

def btn_spr(): return pill('Direct', 46, BOR, (255, 255, 255), ic='arrow', ic_right=True, padx=44, pady=22, sh=False)

def plane_spr(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(s * .05, s * .45), (s * .95, s * .1), (s * .6, s * .92), (s * .45, s * .58)], fill=(255, 255, 255))
    d.polygon([(s * .45, s * .58), (s * .95, s * .1), (s * .38, s * .85)], fill=(225, 215, 205))
    return shadowed(im, 8, (0, 6), .4, 16)

# ---------------- compositor ----------------
class Canvas:
    def __init__(s): s.im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s.bb = None
    def put(s, spr, cx, cy, sc=1., al=1., rot=0., anchor='c'):
        if al <= 0.003 or sc <= 0.01: return
        if abs(sc - 1) > 1e-3:
            spr = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BILINEAR)
        if rot: spr = spr.rotate(rot, resample=Image.BILINEAR, expand=True)
        if al < 0.999:
            a = np.asarray(spr.split()[3], np.float32) * al
            spr = spr.copy(); spr.putalpha(Image.fromarray(a.astype(np.uint8)))
        if anchor == 'c': x, y = int(cx - spr.width / 2), int(cy - spr.height / 2)
        elif anchor == 'lc': x, y = int(cx), int(cy - spr.height / 2)
        else: x, y = int(cx), int(cy)
        x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + spr.width), min(H, y + spr.height)
        if x1 <= x0 or y1 <= y0: return
        spr = spr.crop((x0 - x, y0 - y, x1 - x, y1 - y))
        s.im.alpha_composite(spr, (x0, y0))
        b = (x0, y0, x1, y1)
        s.bb = b if s.bb is None else (min(s.bb[0], b[0]), min(s.bb[1], b[1]), max(s.bb[2], b[2]), max(s.bb[3], b[3]))
    def draw(s): return ImageDraw.Draw(s.im)
    def mark(s, b):
        b = (max(0, b[0]), max(0, b[1]), min(W, b[2]), min(H, b[3]))
        s.bb = b if s.bb is None else (min(s.bb[0], b[0]), min(s.bb[1], b[1]), max(s.bb[2], b[2]), max(s.bb[3], b[3]))

# ---------------- camera ----------------
def cam(t):
    for (t0, t1, s0, s1, c0, c1, e) in Z:
        if t0 <= t < t1 or (t >= t1 and (t0, t1) == Z[-1][:2]):
            p = cl((t - t0) / (t1 - t0))
            p = {'lin': p, 'out': e_out(p), 'inout': e_inout(p)}[e]
            s = s0 + (s1 - s0) * p; cx = c0[0] + (c1[0] - c0[0]) * p; cy = c0[1] + (c1[1] - c0[1]) * p
            break
    hw, hh = .5 / s, .5 / s
    cx = cl(cx, hw, 1 - hw); cy = cl(cy, hh, 1 - hh)
    dx = 0.; blur = 0.
    if WHIP[0] <= t < WHIP[1]:
        m = (WHIP[0] + WHIP[1]) / 2
        if t < m: p = (t - WHIP[0]) / (m - WHIP[0]); dx = -W * .45 * p ** 2; blur = p
        else: p = (WHIP[1] - t) / (WHIP[1] - m); dx = W * .45 * p ** 2; blur = p
    return s, cx * W, cy * H, dx, blur

def s2s(x, y, c):  # source px -> screen px
    s, cx, cy, dx, _ = c
    return (x - cx) * s + W / 2 + dx, (y - cy) * s + H / 2

def transform(fr, c):
    s, cx, cy, dx, blur = c
    M = np.float32([[s, 0, W / 2 - s * cx + dx], [0, s, H / 2 - s * cy]])
    out = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if blur > 0.02:
        k = int(9 + 140 * blur) | 1
        ker = np.zeros((1, k), np.float32); ker[0, :] = 1 / k
        out = cv2.filter2D(out, -1, ker)
    return out

# ---------------- grade ----------------
x = np.arange(256, dtype=np.float32)
def curve(v):
    v = v / 255; s = v * v * (3 - 2 * v); v = v * .78 + s * .22
    v = v * 255; v = v - np.maximum(0, v - 205) * .3
    return v
LUT = np.stack([np.clip(curve(np.clip(x * 1.025 + 3 + 0.2 * 255 * .04, 0, 255)), 0, 255),
                np.clip(curve(np.clip(x * 1.0 + 2 + 0.2 * 255 * .04, 0, 255)), 0, 255),
                np.clip(curve(np.clip(x * .965 + 0.2 * 255 * .04, 0, 255)), 0, 255)], 1).astype(np.uint8)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
VIG = (1 - .12 * np.clip(rr, 0, 1.4) ** 2)[..., None].astype(np.float32)
EDGE = np.clip((rr - .55) / .6, 0, 1)[..., None].astype(np.float32)
LEAK = np.exp(-(((xx - W * .05) / (W * .55)) ** 2 + ((yy - H * .04) / (H * .35)) ** 2))[..., None].astype(np.float32)
LEAKC = np.array([255, 196, 150], np.float32)
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 2.6, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1) for _ in range(6)]

def grade(fr, t, i):
    out = cv2.LUT(fr, LUT.reshape(1, 256, 3)) if False else np.dstack([cv2.LUT(fr[..., k], LUT[:, k]) for k in range(3)])
    f = out.astype(np.float32)
    lum = f @ np.array([.299, .587, .114], np.float32)
    f = lum[..., None] + (f - lum[..., None]) * .92
    f *= VIG
    la = 0.
    if t < 2.2: la = .16 * (1 - e_inout(prog(t, 1.5, .7)))
    if t >= 28.4: la = .14 * e_inout(prog(t, 28.4, .5))
    if la > 0:
        drift = 1 + .08 * math.sin(t * 2.1)
        f += LEAK * LEAKC * la * drift
    if 21.92 <= t < 22.8:
        p = t - 21.92; env = min(1, p / .08) * math.exp(-max(0, p - .1) / .3) * .5
        f = f * (1 - EDGE * env) + np.array(BOR, np.float32) * EDGE * env
    f += GRAIN[i % 6]
    return np.clip(f, 0, 255)

# ---------------- pre-built sprites ----------------
SP = {}
SP['hook1'] = text_spr('балаклава', 180, (255, 255, 255), 9, offset_col=BOR, off=12)
SP['hook2'] = text_spr('на завязках', 150, PEACH, 9, offset_col=BOR, off=10)
def fitw(spr, w): return w / spr.width
HK1 = min(1, fitw(SP['hook1'], 900)); HK2 = min(1, fitw(SP['hook2'], 900))
SP['tagtop'] = pill('балаклава на завязках', 34, BOR, w=8)
SP['bau'] = pill('бау', 40, CREAM, BOR, ic='star', ic_right=True)
SP['bau1'] = pill('бау 1', 38, CREAM, BOR)
SP['bau2'] = pill('бау 2', 38, CREAM, BOR)
SP['heart'] = heart_spr(120)
SP['star'] = star_spr(70)
SP['udobno'] = pill('удобно', 44, BOR, ic='check')
SP['kys'] = pill('қыспайды', 44, BOR, ic='check')
SP['kysh'] = pill('қышытпайды', 44, BOR, ic='check')
SP['cloud'] = cloud_spr(110)
SP['ring'] = ring_spr(250)
SP['stamp'] = pill('И ВСЁ', 64, BOR, ic='check', ic_right=True, rot=6, padx=40, pady=26, w=9)
glass_bg = (255, 255, 255, 60)
SP['kundel'] = pill('күнделікті', 42, glass_bg, (255, 255, 255), border=(255, 255, 255, 200))
SP['jazga'] = pill('жазға', 42, glass_bg, (255, 255, 255), ic='sun', border=(255, 255, 255, 200))
SP['feathers'] = [feather_spr(110, a) for a in (-30, 20, -55)]
SWC = [('беж', (217, 195, 165)), ('мокко', (139, 111, 90)), ('сұр', (142, 143, 146)), ('қара', (34, 31, 31)), ('ақ', (250, 250, 248)), ('бордовый', (128, 22, 42))]
SP['sw'] = [sphere(c, 110) for _, c in SWC]
SP['swl'] = [text_spr(n, 30, (255, 255, 255), 8) for n, _ in SWC]
SP['dot'] = [sphere(c, 56, False) for c in [(217, 195, 165), (139, 111, 90), (142, 143, 146), (250, 250, 248), (128, 22, 42)]]
SP['obraz'] = pill('образға сай', 40, CREAM, BOR, ic='star', ic_right=True)
SP['cta'] = cta_spr(); SP['btn'] = btn_spr(); SP['plane'] = plane_spr(90)

# ---------------- subtitles ----------------
SUB_MAXW, SUB_X0, SUB_X1, SUB_Y0, SIZE = 820, 90, 930, 1330, 66
def tok_spr(text, st, size):
    if st == 'k': return pill(text, size, BOR, (255, 255, 255), rot=2, padx=int(size * .32), pady=int(size * .16), radius=int(size * .32))
    if st == 'w': return pill(text, size, (255, 255, 255), BOR, rot=2, padx=int(size * .32), pady=int(size * .16), radius=int(size * .32))
    return text_spr(text, size, (255, 255, 255), 8)
LAY = []
for toks, end in PAGES:
    size = SIZE
    while True:
        sprs = [tok_spr(tx, st, size) for tx, _, st in toks]
        if max(s.width for s in sprs) <= SUB_MAXW + 60: break
        size -= 4
    lines, cur, cw = [], [], 0
    gap = -12
    for i, s in enumerate(sprs):
        w = s.width + (gap if cur else 0)
        if cur and cw + w > SUB_MAXW + 60: lines.append(cur); cur, cw = [], 0; w = s.width
        cur.append(i); cw += w
    lines.append(cur)
    pos = [None] * len(sprs); lh = int(size * 1.42)
    for li, ln in enumerate(lines):
        tot = sum(sprs[i].width for i in ln) + gap * (len(ln) - 1)
        x = (SUB_X0 + SUB_X1) / 2 - tot / 2
        for i in ln:
            pos[i] = (x + sprs[i].width / 2, SUB_Y0 + li * lh + lh / 2); x += sprs[i].width + gap
    LAY.append((toks, end, sprs, pos))

def draw_subs(cv, t):
    for toks, end, sprs, pos in LAY:
        st0 = toks[0][1]
        if not (st0 - .03 <= t < end): continue
        fade = 1 - prog(t, end - .08, .08)
        for (tx, ts, sty), spr, (px, py) in zip(toks, sprs, pos):
            if t < ts - .03: continue
            p = prog(t, ts - .03, .16 if sty == 'n' else .24)
            sc = .6 + .4 * e_back(p, 2.2 if sty != 'n' else 1.5)
            al = cl(p * 2.5) * fade
            dy = 0
            if tx == 'жеп-жеңіл': dy = -18 * math.sin(max(0, t - ts) * 4)
            cv.put(spr, px, py + dy, sc, al)

# ---------------- graphic timeline ----------------
def bez(p0, p1, p2, n=60):
    return [((1-u)**2*p0[0]+2*(1-u)*u*p1[0]+u*u*p2[0], (1-u)**2*p0[1]+2*(1-u)*u*p1[1]+u*u*p2[1]) for u in np.linspace(0, 1, n)]

def dashed(cv, pts, prog_, col=(255, 255, 255, 255), wd=8, dash=3, head=True):
    d = cv.draw(); n = max(2, int(len(pts) * prog_))
    for i in range(0, n - 1):
        if (i // dash) % 2 == 0: d.line([pts[i], pts[i + 1]], fill=col, width=wd)
    xs = [p[0] for p in pts[:n]]; ys = [p[1] for p in pts[:n]]
    cv.mark((int(min(xs)) - 40, int(min(ys)) - 40, int(max(xs)) + 40, int(max(ys)) + 40))
    if head and prog_ >= .999:
        (x1, y1), (x2, y2) = pts[-6], pts[-1]; a = math.atan2(y2 - y1, x2 - x1); L = 34
        for da in (2.6, -2.6):
            d.line([(x2, y2), (x2 + L * math.cos(a + da), y2 + L * math.sin(a + da))], fill=col, width=wd)

def life(t, t0, t1, din=.22, dout=.18):
    """returns (in-progress, alpha) for an element living in [t0,t1)"""
    if t < t0 or t >= t1: return None
    return prog(t, t0, din), 1 - prog(t, t1 - dout, dout)

ARROW1 = bez((250, 640), (170, 950), (330, 1170))
HEADARC = None

def draw_gfx(cv, t, c):
    s = c[0]
    # ---- HOOK ----
    if t < 2.05:
        p1 = prog(t, 0, .18); sc1 = HK1 * (1.45 - .45 * e_back(p1, 1.2)); al1 = cl(t / .06)
        shake = 6 * math.sin(t * 90) * (1 - prog(t, .15, .2)) if t > .12 else 0
        x0, y0 = 70, 215
        h1 = SP['hook1'].height * HK1; h2 = SP['hook2'].height * HK2
        fly = e_inout(prog(t, 1.70, .30))
        tx, ty = 60 + SP['tagtop'].width / 2, 250
        c1 = (x0 + SP['hook1'].width * HK1 / 2, y0 + h1 / 2); c2 = (x0 + SP['hook2'].width * HK2 / 2, y0 + h1 - 20 + h2 / 2)
        fa = 1 - cl((fly - .4) / .6)
        cx1 = c1[0] + (tx - c1[0]) * fly + shake; cy1 = c1[1] + (ty - c1[1]) * fly
        cv.put(SP['hook1'], cx1, cy1, sc1 * (1 - .78 * fly), al1 * fa)
        if t >= .30:
            p2 = prog(t, .30, .2); dy = 40 * (1 - e_out(p2))
            cx2 = c2[0] + (tx - c2[0]) * fly; cy2 = c2[1] + dy + (ty - c2[1]) * fly
            cv.put(SP['hook2'], cx2, cy2, HK2 * (.8 + .2 * e_back(p2)) * (1 - .78 * fly), cl(p2 * 3) * fa)
    if 1.85 <= t < 6.6:
        pin, al = life(t, 1.85, 6.6, .2, .25)
        cv.put(SP['tagtop'], 60, 250, .7 + .3 * e_back(pin), al, anchor='lc')
    # arrow + бау tag
    if .55 <= t < 1.85:
        al = 1 - prog(t, 1.65, .2)
        if al > 0:
            tmp = Canvas(); dashed(tmp, ARROW1, e_out(prog(t, .55, .3)))
            if tmp.bb: cv.put(tmp.im.crop(tmp.bb), tmp.bb[0], tmp.bb[1], 1, al, anchor='tl')
    if .85 <= t < 1.85:
        pin, al = life(t, .85, 1.85)
        cv.put(SP['bau'], 150, 860, .5 + .5 * e_back(pin, 2.5), al)
    # heart
    if 2.45 <= t < 3.38:
        pin, al = life(t, 2.45, 3.38)
        cv.put(SP['heart'], 800, 930 - 14 * math.sin((t - 2.45) * 5), .3 + .7 * e_back(pin, 2.5), al)
    # бау 1 / бау 2 + lines
    for key, t0, sx, ex in (('bau1', 3.65, 170, 380), ('bau2', 3.85, 900, 700)):
        if t0 <= t < 5.6:
            pin, al = life(t, t0, 5.6)
            tmp = Canvas(); d = tmp.draw()
            pe = e_out(pin); x2 = sx + (ex - sx) * pe; y2 = 1010 + 80 * pe
            d.line([(sx, 1010), (x2, y2)], fill=(255, 255, 255, 255), width=5); d.ellipse([x2 - 9, y2 - 9, x2 + 9, y2 + 9], fill=(255, 255, 255, 255))
            tmp.mark((min(sx, ex) - 20, 990, max(sx, ex) + 20, 1110))
            cv.put(tmp.im.crop(tmp.bb), tmp.bb[0], tmp.bb[1], 1, al, anchor='tl')
            cv.put(SP[key], sx, 960, .5 + .5 * e_back(pin, 2.5), al)
    # shine on the ties
    for t0, x, y in ((4.20, 470, 1150), (4.40, 650, 1240), (4.58, 420, 1330)):
        if t0 <= t < t0 + .5:
            p = (t - t0) / .5; cv.put(SP['star'], x, y, math.sin(p * math.pi) * 1.1, 1, rot=p * 90)
    # удобно
    if 6.72 <= t < 8.35:
        pin, al = life(t, 6.72, 8.35)
        cv.put(SP['udobno'], 60, 820, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    # қыспайды / қышытпайды / cloud
    if 8.40 <= t < 9.88:
        pin, al = life(t, 8.40, 9.88); cv.put(SP['kys'], 60, 300, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    if 9.20 <= t < 9.88:
        pin, al = life(t, 9.20, 9.88); cv.put(SP['kysh'], 60, 410, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    if 8.75 <= t < 9.88:
        pin, al = life(t, 8.75, 9.88); cv.put(SP['cloud'], 860, 330 - 10 * math.sin((t - 8.75) * 4), .4 + .6 * e_back(pin, 2), al)
    # head arc (tying path)
    if 10.05 <= t < 10.6:
        al = 1 - prog(t, 10.42, .15)
        cx, cy = s2s(600, 470, c)
        pts = [(cx + 240 * s * math.cos(a), cy + 190 * s * math.sin(a)) for a in np.linspace(math.pi * .85, math.pi * 2.15, 70)]
        tmp = Canvas(); dashed(tmp, pts, e_out(prog(t, 10.05, .32)), wd=7)
        if tmp.bb: cv.put(tmp.im.crop(tmp.bb), tmp.bb[0], tmp.bb[1], 1, al, anchor='tl')
    # knot ring (tracked)
    if 10.85 <= t < 11.80:
        pin, al = life(t, 10.85, 11.80)
        x, y = s2s(455, 890, c)
        cv.put(SP['ring'], x, y, (.6 + .4 * e_back(pin, 2)) * (1 + .03 * math.sin(t * 9)), al)
    # stamp
    if 12.26 <= t < 12.86:
        pin, al = life(t, 12.26, 12.86, .12, .15)
        sh = 5 * math.sin(t * 120) * (1 - prog(t, 12.30, .15))
        cv.put(SP['stamp'], 790 + sh, 1060, 1.6 - .6 * e_out(pin), cl(pin * 3) * al)
    # glass tags
    if 13.05 <= t < 16.15:
        pin, al = life(t, 13.05, 16.15); cv.put(SP['kundel'], 60, 300, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    if 13.90 <= t < 16.15:
        pin, al = life(t, 13.90, 16.15); cv.put(SP['jazga'], 60, 410, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    # feathers + particles
    if 15.30 <= t < 16.9:
        p = (t - 15.30) / 1.6
        for k, (x0, ph) in enumerate(((260, 0), (820, 1.3), (560, 2.2))):
            pk = cl(p * 1.15 - k * .1)
            if pk <= 0: continue
            y = 1250 - 650 * e_out(pk); x = x0 + 45 * math.sin(t * 3 + ph)
            cv.put(SP['feathers'][k], x, y, .8 + .2 * k / 2, math.sin(pk * math.pi), rot=20 * math.sin(t * 2 + ph))
        d = cv.draw()
        for k in range(18):
            r = np.random.default_rng(k)
            x = r.uniform(120, 960); sp = r.uniform(250, 500); yy0 = r.uniform(1100, 1500)
            y = yy0 - sp * (t - 15.30); a = int(200 * math.sin(p * math.pi))
            rad = r.uniform(3, 7)
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(255, 250, 240, a))
        cv.mark((100, 0, 980, 1520))
    # colour dots row
    if 18.05 <= t < 19.12:
        for k in range(5):
            pin, al = life(t, 18.05 + k * .07, 19.12, .18, .1)  if t >= 18.05 + k * .07 else (None, None)
            if pin is None: continue
            cv.put(SP['dot'][k], 100 + k * 76, 300, .3 + .7 * e_back(pin, 2.5), al)
    # swatches
    if 19.24 <= t < 27.45:
        gat = e_inout(prog(t, 22.60, .5))
        out = 1 - prog(t, 27.25, .2)
        times = [19.24, 19.42, 19.60, 19.78, 20.44, 21.92]
        for k in range(6):
            if t < times[k]: continue
            pin = prog(t, times[k], .22)
            sc = .1 + .9 * e_back(pin, 2.2)
            big = 0
            if k == 4: big = math.sin(cl((t - 20.44) / 1.2) * math.pi) * .3 if t < 21.64 else 0
            if k == 5: big = math.sin(cl((t - 21.92) / 1.2) * math.pi) * .3 if t < 23.12 else 0
            dim = 1.
            if 20.44 <= t < 21.64 and k != 4: dim = .55
            if 21.92 <= t < 23.12 and k != 5: dim = .55
            x = 120 + k * 128; y = 310
            xg = 110 + k * 96; yg = 290
            x = x + (xg - x) * gat; y = y + (yg - y) * gat
            scg = 1 - .3 * gat
            cv.put(SP['sw'][k], x, y, sc * (1 + big) * scg, dim * out)
            if gat < .99 and k < 4 and t < 20.44:
                cv.put(SP['swl'][k], x, y + 88, 1, cl(pin * 2) * (1 - gat) * out)
            if k == 4 and 20.44 <= t < 21.64:
                cv.put(SP['swl'][4], x, y + 100, 1, cl(pin * 2) * (1 - prog(t, 21.4, .24)))
            if k == 5 and 21.92 <= t < 23.0:
                cv.put(SP['swl'][5], x - 20, y + 100, 1, cl(pin * 2) * (1 - prog(t, 22.8, .2)))
    if 24.70 <= t < 27.45:
        pin, al = life(t, 24.70, 27.45); cv.put(SP['obraz'], 60, 400, .5 + .5 * e_back(pin, 2.5), al, anchor='lc')
    # CTA
    if t >= 28.40:
        p = prog(t, 28.40, .45); y = 1080 + (1 - e_back(p, 1.3)) * 1000
        cv.put(SP['cta'], 540, y, 1, cl(p * 3))
        bx, by = 540, y + 105
        if t >= 28.88:
            pin = prog(t, 28.88, .2); pul = 1 + .04 * math.sin((t - 28.88) * 8)
            # pulse rings
            d = cv.draw()
            for k in range(3):
                q = ((t - 28.88) - k * .6) / 1.2
                if 0 <= q < 1:
                    r = 1 - q; bw = SP['btn'].width / 2 + 30 * q; bh = SP['btn'].height / 2 + 30 * q
                    d.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], int(bh), outline=BOR + (int(180 * r),), width=6)
            cv.mark((int(bx - 300), int(by - 100), int(bx + 300), int(by + 100)))
            cv.put(SP['btn'], bx, by, (.5 + .5 * e_back(pin, 2.5)) * pul, 1)
        else:
            pass
        if 29.45 <= t < 30.0:
            q = (t - 29.45) / .55; d = cv.draw(); fx, fy = bx + 140, by + 20
            r = 26 + 50 * q
            d.ellipse([fx - r, fy - r, fx + r, fy + r], outline=(255, 255, 255, int(230 * (1 - q))), width=6)
            d.ellipse([fx - 24, fy - 24, fx + 24, fy + 24], fill=(255, 255, 255, int(200 * (1 - q))))
            cv.mark((int(fx - 90), int(fy - 90), int(fx + 90), int(fy + 90)))
        if 30.0 <= t:
            q = e_inout(prog(t, 30.0, .6))
            px, py = bx + 160 + 380 * q, by - 40 - 900 * q
            cv.put(SP['plane'], px, py, 1 - .4 * q, 1 - prog(t, 30.45, .2), rot=15)

# ---------------- main loop ----------------
def main(only=None, out='out_video.mp4'):
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = None
    if only is None:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-i', 'mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                                '-profile:v', 'high', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-t', str(DUR), out], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = i / FPS
        if only is not None and i not in only: i += 1; continue
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        c = cam(t)
        f = grade(transform(fr, c), t, i)
        cv = Canvas(); draw_gfx(cv, t, c); draw_subs(cv, t)
        if cv.bb:
            x0, y0, x1, y1 = cv.bb
            ov = np.asarray(cv.im.crop(cv.bb), np.float32)
            a = ov[..., 3:] / 255
            f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - a) + ov[..., :3] * a
        o = f.astype(np.uint8)
        if enc: enc.stdin.write(o.tobytes())
        else: Image.fromarray(o).save(f'prev/{i:04d}.jpg', quality=88)
        if i % 60 == 0: print('frame', i, flush=True)
        i += 1
    dec.stdout.close(); dec.wait()
    if enc: enc.stdin.close(); enc.wait()
    print('frames', i)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'prev':
        ts = [float(v) for v in sys.argv[2:]]
        main(only={int(round(v * FPS)) for v in ts})
    else:
        main()
