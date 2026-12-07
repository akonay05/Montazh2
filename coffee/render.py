"""FunBody COFFEE DTX — сатылымдық Reels монтажы.
python3 coffee/render.py SRC.mov OUT.mp4 [--preview t1,t2,...]
Бәрі осы файлда: субтитр, тақырыптар, анимациялық стикерлер, зум/фокус эффектілері, музыка микс."""
import sys, os, json, math, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FONT = os.path.join(ROOT, 'fonts', 'Rubik.ttf')
BROLL = os.path.join(HERE, 'broll')
W, H, FPS = 1080, 1920, 30
SRC, OUT = sys.argv[1], sys.argv[2]
PREVIEW = [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')] if '--preview' in sys.argv else None
DUR = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC]))
NF = int(DUR * FPS)

YEL = (255, 222, 60); LIME = (190, 255, 70); RED = (255, 59, 59); PURP = (128, 60, 200); WHITE = (255, 255, 255); BLACK = (0, 0, 0)

# ------------------------------------------------------------------ мәтін (дауыспен синхрон)
# Сөз уақыттары: Whisper (сөйлем бойынша) + дауыс энергиясына туралау (align_words).
# Фразалар: (энергия бойынша басы, соңы, [(сөз, whisper_басы, whisper_соңы, ерекше?)])
# «|» — субтитр экранын бөлу
PHRASES = [
    (0.36, 2.90, [('Бір', .2, .52), ('айда', .52, .8), ('|',), ('15', .8, 1.22, 1), ('килограмм', 1.22, 2.06, 1), ('|',),
                  ('салмақ', 2.06, 2.34), ('тастау', 2.34, 2.62), ('үшін', 2.62, 2.98)]),
    (3.24, 5.04, [('FunBody', 2.98, 3.7, 1), ('кофесін', 3.7, 4.3, 1), ('|',), ('іше', 4.3, 4.68), ('отырып,', 4.68, 5.08)]),
    (5.28, 6.30, [('мына', 5.08, 5.56), ('істерді', 5.56, 6.26)]),
    (6.50, 7.92, [('әдетке', 6.26, 6.94, 1), ('айналдырған', 6.94, 7.6), ('едім', 7.6, 7.82)]),
    (9.04, 11.60, [('Майлы', 8.8, 9.38, 1), ('тамақты', 9.38, 9.72, 1), ('|',), ('жеуді', 9.72, 10.08), ('мүлдем', 10.14, 10.64, 1), ('|',),
                   ('азайтқан', 10.74, 11.3), ('едім', 11.3, 11.52)]),
    (12.00, 14.58, [('Күнделікті', 11.8, 12.44, 1), ('жүруді', 12.44, 12.98, 1), ('|',), ('әдетке', 12.98, 13.62),
                    ('айналдыратын', 13.62, 14.34), ('едім', 14.34, 14.54)]),
    (16.38, 17.00, [('Суды', 16.0, 16.74, 1), ('көп', 16.74, 17.4, 1)]),
    (17.08, 18.88, [('мөлшерде', 17.4, 17.78), ('ішіп', 17.78, 18.12), ('|',), ('отыратын', 18.12, 18.54), ('едім', 18.54, 18.74)]),
    (19.48, 21.84, [('Тәтті', 19.25, 19.69, 1), ('жеуден', 19.69, 20.09), ('|',), ('мүлдем', 20.19, 20.79, 1), ('|',),
                    ('бас', 20.79, 21.0, 1), ('тартатын', 21.0, 21.45, 1), ('едім', 21.45, 21.69)]),
    (22.62, 23.20, [('Ал', 22.2, 22.84), ('сіз', 22.84, 23.22, 1)]),
    (23.42, 25.90, [('арықтау', 23.22, 23.74, 1), ('үшін', 23.74, 24.0), ('|',), ('қандай', 24.0, 24.48, 1), ('әдеттерді', 24.48, 25.0), ('|',),
                    ('қолданатын', 25.0, 25.56), ('едіңіз?', 25.56, 25.9)]),
]
def align_words():
    words, chunks = [], [[]]
    for ps, pe, ws in PHRASES:
        real = [w for w in ws if len(w) > 1]
        w0, w1 = real[0][1], real[-1][2]
        for w in ws:
            if len(w) == 1:
                if chunks[-1]: chunks.append([])
                continue
            st = ps + (w[1] - w0) / (w1 - w0) * (pe - ps); en = ps + (w[2] - w0) / (w1 - w0) * (pe - ps)
            words.append(dict(w=w[0], s=st, e=en, hl=len(w) > 3)); chunks[-1].append(len(words) - 1)
        if chunks[-1]: chunks.append([])
    return words, [c for c in chunks if c]
WORDS, CHUNKS = align_words()
# Сценаның бөлімдері (тақырып + стикер)
SECTIONS = [
    (8.30, 11.75, 1, 'МАЙЛЫ ТАМАҚ', 'АЗАЙТУ', 'food'),
    (11.75, 15.40, 2, 'КҮНДЕЛІКТІ', 'ЖҮРУ', 'walk'),
    (15.40, 19.15, 3, 'СУ', 'КӨП ІШУ', 'water'),
    (19.15, 22.20, 4, 'ТӘТТІГЕ', 'СТОП', 'sweets'),
]
HARD_CUTS = [8.233, 19.1]
SOFT_CUTS = [11.8, 15.27, 22.15]
# (уақыт, күші) — сөзге «соққы» зум
PUNCH = [(0.91, .14), (9.04, .10), (10.18, .08), (12.0, .08), (16.38, .10), (16.72, .07),
         (19.48, .10), (20.35, .09), (22.62, .14), (24.1, .06)]
# Өнімге фокус: банка орны (бастапқы кадр координаты)
CAN_KF = [(2.9, 350, 1275), (3.5, 300, 1175), (4.0, 300, 1100), (4.5, 225, 1025), (5.0, 300, 1175), (5.3, 320, 1200)]
FOCUS = (3.20, 5.15)

# ------------------------------------------------------------------ көмекші функциялар
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def spring(x):  # 0 -> 1 серіппемен (overshoot)
    if x <= 0: return 0.0
    if x >= 1.2: return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x)
def win(t, a, b, fi=.15, fo=.15):
    if t < a or t > b: return 0.0
    return min(1, (t - a) / fi if fi else 1, (b - t) / fo if fo else 1)
_fc = {}
def font(sz, wt='Black'):
    k = (sz, wt)
    if k not in _fc:
        f = ImageFont.truetype(FONT, sz); f.set_variation_by_name(wt); _fc[k] = f
    return _fc[k]

def text_img(txt, sz, fill=WHITE, stroke=10, sc=BLACK, wt='Black', shadow=True, track=0):
    f = font(sz, wt)
    bb = f.getbbox(txt, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    im = Image.new('RGBA', (w, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((20 - bb[0], 32 - bb[1]), txt, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8))); d = ImageDraw.Draw(im)
    d.text((20 - bb[0], 20 - bb[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sc)
    return im

def pill(txt, sz, bg, fg=WHITE, padx=34, pady=18, wt='Black', radius=None):
    f = font(sz, wt); bb = f.getbbox(txt)
    w, h = bb[2] - bb[0] + padx * 2, bb[3] - bb[1] + pady * 2
    im = Image.new('RGBA', (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 21, 15 + w, 21 + h), radius or h // 2, fill=(0, 0, 0, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), radius or h // 2, fill=bg)
    d.text((15 + padx - bb[0], 15 + pady - bb[1]), txt, font=f, fill=fg)
    return im

def to_np(im): return np.asarray(im, dtype=np.float32) / 255.0

def paste(frame, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """RGBA спрайтты кадрға (float32 HxWx3, 0..1) центрі (cx,cy) бойынша қою."""
    if alpha <= 0.003 or scale <= 0.01: return
    a = im if isinstance(im, np.ndarray) else to_np(im)
    h, w = a.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    # шығатын аймақ
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(corners.min(0)).astype(int); x1, y1 = np.ceil(corners.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    warped = cv2.warpAffine(a, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    al = warped[..., 3:4] * alpha
    reg = frame[y0:y1, x0:x1]
    reg[:] = reg * (1 - al) + warped[..., :3] * al

# ------------------------------------------------------------------ B-roll (Pinterest т.б. өз суреттеріңіз/видеоларыңыз)
# coffee/broll/ ішіне: hook.*, food.*, walk.*, water.*, sweets.*, cta.*  (jpg/png/webp/mp4/mov)
BROLL_SLOTS = {'hook': (0.45, 2.95), 'food': (9.0, 11.75), 'walk': (12.0, 15.25), 'water': (16.3, 19.1),
               'sweets': (19.45, 22.1), 'cta': (23.4, 26.6)}
BW, BH = 360, 470
_br = {}
def broll_src(key):
    if key in _br: return _br[key]
    _br[key] = None
    if os.path.isdir(BROLL):
        for fn in sorted(os.listdir(BROLL)):
            stem, ext = os.path.splitext(fn)
            if stem.lower() == key and ext.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
                _br[key] = ('img', np.asarray(Image.open(os.path.join(BROLL, fn)).convert('RGB'))); break
            if stem.lower() == key and ext.lower() in ('.mp4', '.mov', '.webm'):
                _br[key] = ('vid', cv2.VideoCapture(os.path.join(BROLL, fn))); break
    return _br[key]
_mask = Image.new('L', (BW, BH), 0); ImageDraw.Draw(_mask).rounded_rectangle((0, 0, BW - 1, BH - 1), 34, fill=255)
_frame_bg = Image.new('RGBA', (BW + 60, BH + 60), (0, 0, 0, 0))
_sh = Image.new('RGBA', _frame_bg.size, (0, 0, 0, 0))
ImageDraw.Draw(_sh).rounded_rectangle((22, 34, 38 + BW, 50 + BH), 42, fill=(0, 0, 0, 140))
_frame_bg = Image.alpha_composite(_frame_bg, _sh.filter(ImageFilter.GaussianBlur(12)))
ImageDraw.Draw(_frame_bg).rounded_rectangle((22, 22, 38 + BW, 38 + BH), 42, fill=WHITE)
def broll_card(key, t):
    src = broll_src(key)
    if src is None: return None
    a, b = BROLL_SLOTS[key]; k = (t - a) / (b - a)
    if src[0] == 'img': im = src[1]
    else:
        cap = src[1]; ok, fr = cap.read()
        if not ok: cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, fr = cap.read()
        im = fr[..., ::-1]
    h, w = im.shape[:2]; z = 1.0 + .12 * k   # Ken Burns
    sc = max(BW / w, BH / h) * z; nw, nh = int(w * sc) + 1, int(h * sc) + 1
    r = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA)
    x0 = int((nw - BW) * (.5 + .2 * (k - .5))); y0 = int((nh - BH) * .4)
    crop = Image.fromarray(np.ascontiguousarray(r[y0:y0 + BH, x0:x0 + BW]))
    out = _frame_bg.copy(); ph = Image.new('RGBA', (BW, BH)); ph.paste(crop, (0, 0)); ph.putalpha(_mask)
    out.alpha_composite(ph, (30, 30))
    return out

# ------------------------------------------------------------------ бетті бақылау (субтитр/мәтін бетті жаппау үшін)
CASC = cv2.CascadeClassifier(os.path.join(HERE, 'models', 'haarcascade_frontalface_default.xml'))
FACE = {}
def track_face(src):
    g = cv2.cvtColor(cv2.resize(src, (W // 4, H // 4)), cv2.COLOR_RGB2GRAY)
    fs = CASC.detectMultiScale(g, 1.1, 5, minSize=(40, 40))
    if len(fs):
        x, y, w, h = max(fs, key=lambda r: r[2] * r[3]) * 4
        c = np.array([x + w / 2, y + h / 2, w, h], np.float32)
        p = FACE.get('p'); FACE['p'] = c if p is None or np.abs(c[:2] - p[:2]).max() > 250 else p * .75 + c * .25
    return FACE.get('p')

# ------------------------------------------------------------------ субтитрлер: сөз-сөзімен, дауыспен бірге шығады
CAP_SZ = 100; CAP_Y = 1500; BOXC = (139, 61, 255)
_wc = {}
def word_imgs(i):
    if i not in _wc:
        w = WORDS[i]['w'].upper(); col = YEL if WORDS[i]['hl'] else WHITE
        n = to_np(text_img(w, CAP_SZ, col, 10))
        act = text_img(w, CAP_SZ, WHITE, 0, shadow=False)
        box = Image.new('RGBA', (act.width + 10, act.height + 6), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
        bd.rounded_rectangle((12, 14, box.width - 12, box.height - 6), 26, fill=BOXC)
        box.alpha_composite(act, (5, 0))
        _wc[i] = (n, to_np(box))
    return _wc[i]
_lay = {}
def chunk_layout(ci):
    if ci in _lay: return _lay[ci]
    ids = CHUNKS[ci]; ws = [word_imgs(i)[0].shape[1] - 6 for i in ids]
    lines, cur, cw = [], [], 0
    for i, w in zip(ids, ws):
        if cur and cw + w > 980: lines.append(cur); cur, cw = [], 0
        cur.append((i, w)); cw += w
    lines.append(cur); LH = 118; pos = {}
    for li, l in enumerate(lines):
        x = W / 2 - sum(w for _, w in l) / 2
        for i, w in l: pos[i] = (x + w / 2, (li - (len(lines) - 1) / 2) * LH); x += w
    _lay[ci] = (pos, len(lines) * LH)
    return _lay[ci]
def chunk_span(ci):
    st = WORDS[CHUNKS[ci][0]]['s'] - .06
    en = WORDS[CHUNKS[ci][-1]]['e'] + .35
    if ci + 1 < len(CHUNKS): en = min(en, WORDS[CHUNKS[ci + 1][0]]['s'] - .07)
    return st, en


# ------------------------------------------------------------------ статикалық мәтін-спрайттар
HOOK_TOP = text_img('1 АЙДА', 96, WHITE, 10)
KG = {n: text_img(f'−{n} КГ', 190, YEL, 14) for n in range(0, 16)}
PRODUCT_TAG = pill('FunBody • COFFEE DTX', 58, PURP)
HABITS_T = text_img('4 ӘДЕТ', 130, YEL, 14)
def fit(txt, sz, col, maxw=820):
    im = text_img(txt, sz, col, 12)
    while im.width > maxw: sz -= 4; im = text_img(txt, sz, col, 12)
    return im
SEC_IMG = {n: (pill(f'{n}', 76, YEL, BLACK, 34, 12), fit(a, 86, WHITE), fit(b, 86, YEL if n != 4 else RED))
           for _, _, n, a, b, _ in SECTIONS}
CTA1 = text_img('АЛ СІЗ ШЕ?', 140, YEL, 14)
CTA2 = pill('ПІКІРДЕ ЖАЗЫҢЫЗ!', 66, YEL, BLACK, 48, 26)
END_TAG = pill('FunBody • COFFEE DTX', 52, PURP)

def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * .75)) ** 2 + ((y - H / 2) / (H * .7)) ** 2)
    return (1 - .38 * np.clip(r - .45, 0, 1) ** 1.4)[..., None]
VIG = vignette()
# жоғары/төменгі жұмсақ қараңғылау (мәтін оқылуы үшін)
_g = np.ones((H, 1, 1), np.float32)
_g[:420, 0, 0] = 1 - .35 * (1 - np.linspace(0, 1, 420)) ** 1.5
_g[1250:, 0, 0] = 1 - .42 * np.linspace(0, 1, H - 1250) ** 1.2
GRAD = _g

def lerp_kf(kf, t):
    if t <= kf[0][0]: return kf[0][1:]
    for (t0, *a), (t1, *b) in zip(kf, kf[1:]):
        if t <= t1:
            k = ease_io((t - t0) / (t1 - t0)); return tuple(x + (y - x) * k for x, y in zip(a, b))
    return kf[-1][1:]

TRACK = {}
def track_can(src, t):
    """күлгін банканың ортасын табу (HSV маска), тегістеумен"""
    sm = cv2.resize(src, (W // 4, H // 4)); hsv = cv2.cvtColor(sm, cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, (120, 70, 35), (165, 255, 255))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    prev = TRACK.get('p')
    if n > 1:
        i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        if st[i, cv2.CC_STAT_AREA] > 300:
            c = cen[i] * 4
            c = c - np.array([0, 45]); TRACK['p'] = c if prev is None else prev * .6 + c * .4
    return TRACK.get('p')
def can_pos(t):
    p = TRACK.get('p')
    return (p[0], p[1]) if p is not None else lerp_kf(CAN_KF, t)

# ------------------------------------------------------------------ камера (зум/фокус)
def camera(t):
    """қайтарады: scale, (cx, cy) бастапқы кадрдағы фокус нүктесі, shake (dx,dy)"""
    seg_starts = [0] + HARD_CUTS + SOFT_CUTS; seg_starts.sort()
    st = max(s for s in seg_starts if s <= t)
    s = 1.03 + .035 * min(1, (t - st) / 4)  # баяу push-in
    for pt, amp in PUNCH:
        if amp and pt - .05 <= t < pt + 1.4:
            x = (t - pt + .05) / .35
            s += amp * (spring(x) if x < 1 else 1) * (1 - ease_io((t - pt - .6) / .8))
    fp = FACE.get('p')
    cx, cy = (fp[0], fp[1] + fp[3] * .3) if fp is not None else (W / 2, H * .45)
    # өнімге фокус
    fw = win(t, FOCUS[0], FOCUS[1], .35, .35)
    if fw > 0:
        px, py = can_pos(t)
        fe = ease_io(fw)
        s += .22 * fe; cx += (px + 80 - cx) * fe * .6; cy += (py - 250 - cy) * fe * .7
    # шайқалу
    dx = dy = 0
    for st_t, amp, dur in [(0.91, 16, .45), (20.35, 14, .4)] + [(c, 22, .3) for c in HARD_CUTS]:
        if st_t <= t < st_t + dur:
            k = 1 - (t - st_t) / dur
            dx += amp * k * math.sin(t * 95); dy += amp * k * math.cos(t * 77)
    return s, cx, cy, dx, dy

def cam_matrix(s, cx, cy, dx, dy):
    # бастапқы (cx,cy) -> шығыс ортасы; кадр шетінен шықпайтындай шектеу
    hx, hy = W / 2 / s, H / 2 / s
    cx = min(max(cx, hx), W - hx); cy = min(max(cy, hy), H - hy)
    return np.array([[s, 0, W / 2 - s * cx + dx], [0, s, H / 2 - s * cy + dy]], np.float32)

def grade(f):
    f = (f - .5) * 1.08 + .5 + .01           # контраст
    l = f.mean(2, keepdims=True); f = l + (f - l) * 1.15   # қанықтық
    f[..., 0] *= 1.015; f[..., 2] *= .985   # сәл жылы
    return f

# ------------------------------------------------------------------ бір кадр
def render(src, t):
    if FOCUS[0] - .4 <= t <= FOCUS[1] + .4: track_can(src, t)
    track_face(src)
    s, cx, cy, dx, dy = camera(t)
    M = cam_matrix(s, cx, cy, dx, dy)
    fr = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # кесу кезіндегі zoom-blur
    zb = 0
    for c in HARD_CUTS + SOFT_CUTS:
        if c - .1 <= t < c + .2: zb = max(zb, 1 - abs(t - c - .03) / .17)
    if zb > 0.05:
        acc = fr.astype(np.float32); n = 6
        for i in range(1, n):
            k = 1 + .025 * zb * i
            Mi = M.copy(); Mi[:, :2] *= k; Mi[0, 2] = W / 2 - k * (W / 2 - M[0, 2]); Mi[1, 2] = H / 2 - k * (H / 2 - M[1, 2])
            acc += cv2.warpAffine(src, Mi, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        fr = acc / n
    f = fr.astype(np.float32) / 255.0
    f = grade(f)
    # өнім фокусы: айналасын бұлдырату
    fw = win(t, FOCUS[0], FOCUS[1], .3, .35)
    if fw > 0:
        px, py = can_pos(t)
        ox, oy = M @ np.array([px, py, 1.0])
        small = cv2.resize(f, (W // 6, H // 6)); bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.5), (W, H))
        y, x = np.ogrid[0:H, 0:W]
        rr = np.sqrt(((x - ox) / 380.0) ** 2 + ((y - oy) / 480.0) ** 2)
        m = (np.clip((rr - 1.1) / .8, 0, 1) * fw * .5)[..., None].astype(np.float32)
        f = f * (1 - m) + (bl * .8) * m
    f = f * VIG * GRAD
    f = np.clip(f, 0, 1)

    # --- HOOK 0–2.9
    hk = win(t, 0, 2.95, .01, .25)
    if hk:
        paste(f, HOOK_TOP, W / 2, 100, spring((t - .3) / .5), hk)
        t15 = WORDS[2]['s']
        if t >= t15:
            n = int(min(15, 15 * ease_out((t - t15) / .9)))
            paste(f, KG[n], W / 2, 240, spring((t - t15) / .45) * (1 + .04 * math.sin(t * 8)), hk, -3)
    # --- өнім тегі + сақина
    if fw > 0:
        px, py = can_pos(t); ox, oy = M @ np.array([px, py, 1.0])
        k = spring((t - FOCUS[0]) / .4)
        ring = Image.new('RGBA', (520, 620), (0, 0, 0, 0)); g = ImageDraw.Draw(ring)
        sweep = 360 * ease_out((t - FOCUS[0]) / .6)
        g.arc((60, 60, 460, 560), -90, -90 + sweep, fill=YEL, width=14)
        paste(f, ring, ox, oy, k * (1 + .03 * math.sin(t * 7)), fw)
        paste(f, PRODUCT_TAG, min(max(ox + 120, 360), W - 360), oy - 380, spring((t - FOCUS[0] - .25) / .4), fw, 4)
    # шығыстағы бет орны
    fp = FACE.get('p')
    if fp is not None:
        fcx, fcy = M @ np.array([fp[0], fp[1], 1.0]); fh = fp[3] * M[0, 0] * 1.25
        face_bot = fcy + fh * .62; face_top = fcy - fh * .75
    else: fcx, face_bot, face_top = W / 2, 1100, 400
    # --- «4 әдет» тизер
    tz = win(t, 5.28, 8.22, .01, .2)
    if tz:
        paste(f, HABITS_T, W / 2, 175, spring((t - 5.28) / .4) * (1 + .03 * math.sin(t * 6)), tz, -2)
        dots = Image.new('RGBA', (300, 50), (0, 0, 0, 0)); g = ImageDraw.Draw(dots)
        for i in range(4):
            on = t > 5.6 + i * .3
            g.rounded_rectangle((i * 75, 10, i * 75 + 60, 38), 14, fill=YEL if on else (255, 255, 255, 110))
        paste(f, dots, W / 2, 290, 1, tz)
    # --- бөлімдер (тақырып)
    for a, b, n, t1, t2, kind in SECTIONS:
        sw = win(t, a, b, .01, .18)
        if not sw: continue
        num, l1, l2 = SEC_IMG[n]
        k1 = spring((t - a - .05) / .35); k2 = spring((t - a - .2) / .35); k3 = spring((t - a - .35) / .35)
        paste(f, num, 110, 165, k1, sw, -6)
        paste(f, l1, 160 + l1.width / 2, 160, k2, sw)
        paste(f, l2, 160 + l2.width / 2, 250, k3, sw)
        dots = Image.new('RGBA', (220, 40), (0, 0, 0, 0)); g = ImageDraw.Draw(dots)
        for i in range(4):
            g.rounded_rectangle((i * 55, 8, i * 55 + 44, 30), 11, fill=YEL if i < n else (255, 255, 255, 120))
        paste(f, dots, W - 150, 72, 1, sw)
    # --- CTA
    ct = win(t, 22.55, DUR + 1, .01, .1)
    if ct:
        paste(f, CTA1, W / 2, 200, spring((t - 22.55) / .4) * (1 + .03 * math.sin(t * 6)), ct, -3)
        paste(f, CTA2, W / 2, 1755 + 8 * math.sin(t * 5), spring((t - 23.4) / .4), ct)
    # --- B-roll карточкалары (беттен алыс жаққа)
    for key, (a, b) in BROLL_SLOTS.items():
        bw = win(t, a, b, .01, .2)
        if not bw: continue
        im = broll_card(key, t)
        if im is None: continue
        side = 1 if fcx < W / 2 + 40 else -1
        bx = W / 2 + side * (W / 2 - BW / 2 - 40); by = 760
        paste(f, im, bx, by + 8 * math.sin(t * 2.5), spring((t - a) / .45), bw, -4 * side)
    # --- субтитр (сөз-сөзімен)
    for ci in range(len(CHUNKS)):
        st, en = chunk_span(ci)
        if not (st <= t < en): continue
        pos, bh = chunk_layout(ci)
        cy0 = max(CAP_Y, face_bot + 70 + bh / 2); cy0 = min(cy0, 1690 - bh / 2 + 59)
        if ct: cy0 = min(cy0, 1620 - bh / 2)
        out_a = min(1, (en - t) / .08)
        for i in CHUNKS[ci]:
            w = WORDS[i]
            if t < w['s'] - .04: continue
            x, y = pos[i]; k = (t - w['s'] + .04) / .22
            sc = .45 + .55 * spring(k); yo = 26 * (1 - ease_out(k * 1.4))
            norm, act = word_imgs(i)
            on = w['s'] - .04 <= t < max(w['e'], w['s'] + .18)
            if on: paste(f, act, x, cy0 + y + yo + 2, sc * 1.06, out_a, -2)
            else: paste(f, norm, x, cy0 + y + yo, sc, out_a * min(1, k * 4))
        break
    # --- ақ жарқыл (hard cut)
    for c in HARD_CUTS:
        if c - .03 <= t < c + .22:
            a = .85 * (1 - (t - c + .03) / .25); f = f + (1 - f) * a
    if 22.45 <= t < 22.7:
        a = .5 * (1 - (t - 22.45) / .25); f = f + (1 - f) * a
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)

# ------------------------------------------------------------------ SFX тізімі
SFXL = [dict(t=0.86, k='boom', g=.9), dict(t=3.1, k='whoosh', g=.8), dict(t=3.25, k='ding', g=.9)]
SFXL += [dict(t=5.6 + i * .3, k='pop', g=.7) for i in range(4)]
SFXL += [dict(t=c - .25, k='whoosh') for c in HARD_CUTS + SOFT_CUTS]
SFXL += [dict(t=a + .2, k='pop') for a, *_ in SECTIONS]
SFXL += [dict(t=k[0] + .05, k='pop', g=.8) for k in BROLL_SLOTS.values()]
SFXL += [dict(t=20.35, k='boom', g=.7), dict(t=21.9, k='riser', g=.6), dict(t=22.6, k='ding', g=.9), dict(t=23.4, k='pop')]

def main():
    tmp = os.path.join(os.path.dirname(os.path.abspath(OUT)), '_tmp'); os.makedirs(tmp, exist_ok=True)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-r', str(FPS), '-'], stdout=subprocess.PIPE)
    if PREVIEW:
        want = {int(round(x * FPS)): x for x in PREVIEW}; i = 0
        while want:
            buf = rd.stdout.read(W * H * 3)
            if not buf: break
            if i in want:
                TRACK.clear(); FACE.clear()
                src = np.frombuffer(buf, np.uint8).reshape(H, W, 3)[..., ::-1].copy()
                Image.fromarray(render(src, i / FPS)).save(os.path.join(tmp, f'p_{want.pop(i):05.2f}.jpg'), quality=88)
            i += 1
        rd.kill(); print('preview ok'); return
    json.dump(SFXL, open(os.path.join(tmp, 'sfx.json'), 'w'))
    subprocess.check_call([sys.executable, os.path.join(HERE, 'music.py'), str(DUR), os.path.join(tmp, 'music.wav'), os.path.join(tmp, 'sfx.json')])
    vid = os.path.join(tmp, 'video_only.mp4')
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = rd.stdout.read(W * H * 3)
        if not buf or i >= NF: break
        src = np.frombuffer(buf, np.uint8).reshape(H, W, 3)[..., ::-1].copy()
        wr.stdin.write(render(src, i / FPS).tobytes()); i += 1
        if i % 60 == 0: print(f'{i}/{NF}', flush=True)
    wr.stdin.close(); wr.wait(); rd.wait()
    # Дыбыс: дауыс (тазартылған, қаттылығы теңестірілген) + музыка (дауыс астында басылады) + SFX
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', SRC, '-i', os.path.join(tmp, 'music.wav'), '-i', os.path.join(tmp, 'music_sfx.wav'),
        '-filter_complex',
        '[1:a]highpass=f=80,afftdn=nf=-30,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-15:TP=-1.5:LRA=7,aresample=44100,asplit=2[v][sc];'
        '[2:a]volume=0.32,apad[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];'
        '[3:a]volume=0.55[s];[v][md][s]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.95,apad[a]',
        '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{NF / FPS:.3f}', '-movflags', '+faststart', OUT])
    print('done', OUT)

if __name__ == '__main__':
    main()
