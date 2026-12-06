import sys, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = '/tmp/claude-0/s/063943370956/scratchpad/'
SRC = S + 'dl/src.mov'
OUT = sys.argv[1] if len(sys.argv) > 1 else S + 'out.mp4'
PREVIEW = len(sys.argv) > 2  # preview: list of times -> png
W, H, FPS = 1080, 1920, 30
DUR = 35.766

F_SCRIPT = S + 'fonts/BadScript-Regular.ttf'
F_BOLD = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
F_MED = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
F_SEMI = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'

PINK = (244, 160, 182)
WHITE = (255, 255, 255)
BLACK = (12, 12, 12)

STYLES = {  # font, size, tracking(em)
    'script': (F_SCRIPT, 108, 0.0),
    'bold': (F_BOLD, 120, -0.03),
    'huge': (F_BOLD, 230, -0.04),
    'spaced': (F_MED, 52, 0.42),
    'small': (F_SEMI, 64, 0.0),
}

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------------- text rendering ----------------
class Word:
    def __init__(self, text, t0, style, color, size, shadow):
        self.text, self.t0, self.style, self.color, self.shadow = text, t0, style, color, shadow
        fp, _, tr = STYLES[style]
        self.f = font(fp, size)
        self.size = size
        self.track = tr * size
        # per-letter advance
        self.letters = []
        x = 0
        for ch in text:
            self.letters.append((ch, x))
            x += self.f.getlength(ch) + self.track
        self.w = x - self.track if text else 0
        if style == 'script':
            self.w = self.f.getlength(text)
        asc, desc = self.f.getmetrics()
        self.asc, self.desc = asc, desc
        self.pad = int(size * 0.5)
        self._img = None
        self._blur = {}

    def img(self, track_extra=0.0):
        pad = self.pad
        extra = track_extra * self.size * max(0, len(self.text) - 1)
        im = Image.new('RGBA', (int(self.w + extra) + 2 * pad, self.asc + self.desc + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if self.style == 'script':
            d.text((pad, pad), self.text, font=self.f, fill=self.color + (255,))
        else:
            for i, (ch, x) in enumerate(self.letters):
                d.text((pad + x + i * track_extra * self.size, pad), ch, font=self.f, fill=self.color + (255,))
        if self.shadow:
            a = im.split()[3].filter(ImageFilter.GaussianBlur(self.size * 0.09))
            sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
            sh.putalpha(a.point(lambda v: int(v * 0.55)))
            base = Image.new('RGBA', im.size, (0, 0, 0, 0))
            base.alpha_composite(sh, (0, int(self.size * 0.03)))
            base.alpha_composite(im)
            im = base
        return im

    def full(self):
        if self._img is None:
            self._img = self.img()
        return self._img

    def blurred(self, r):
        r = int(round(r))
        if r <= 0:
            return self.full()
        if r not in self._blur:
            self._blur[r] = self.full().filter(ImageFilter.GaussianBlur(r))
        return self._blur[r]

    def draw(self, canvas, t, cx, base_y, exit_k):
        """cx: left x of word, base_y: baseline y"""
        lt = t - self.t0
        if lt < 0:
            return
        pad = self.pad
        if self.style == 'script':
            k = ease(lt / 0.38)
            im = self.full()
            if k < 1:
                # left-to-right wipe with soft edge
                wpx = im.width
                edge = pad + self.w * k
                ramp = np.clip((edge - np.arange(wpx)) / 25.0 + 0.0, 0, 1)
                a = np.array(im.split()[3], dtype=np.float32) * ramp[None, :]
                im = im.copy(); im.putalpha(Image.fromarray(a.astype(np.uint8)))
            dy = int((1 - k) * 12)
            self._paste(canvas, im, cx - pad, base_y - self.asc - pad + dy, 1.0, 1.0, exit_k)
        elif self.style == 'spaced':
            k = ease(lt / 0.45)
            if k < 1:
                im = self.img(track_extra=(1 - k) * 0.5)
                al = min(1, lt / 0.2)
                off = (im.width - self.full().width) / 2
                self._paste(canvas, im, cx - pad - off, base_y - self.asc - pad, al, 1.0, exit_k)
            else:
                self._paste(canvas, self.full(), cx - pad, base_y - self.asc - pad, 1, 1, exit_k)
        else:
            k = ease(lt / 0.26)
            sc = 1.35 - 0.35 * k
            im = self.blurred((1 - k) * 14)
            al = min(1, lt / 0.14)
            self._paste(canvas, im, cx - pad, base_y - self.asc - pad, al, sc, exit_k)

    def _paste(self, canvas, im, x, y, alpha, scale, exit_k):
        if exit_k > 0:
            im = im.filter(ImageFilter.GaussianBlur(exit_k * 12))
            alpha *= (1 - exit_k)
            scale *= 1 + 0.08 * exit_k
        if scale != 1:
            nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
            x -= (nw - im.width) / 2; y -= (nh - im.height) / 2
            im = im.resize((nw, nh), Image.BILINEAR)
        if alpha < 1:
            im = im.copy()
            im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
        canvas.alpha_composite(im, (int(x), int(y))) if x >= 0 and y >= 0 else canvas.paste(im, (int(x), int(y)), im)


class Group:
    """lines: list of (style, [(word, t), ...], color_override or None)"""
    def __init__(self, t0, t1, lines, cy, theme, maxw=900):
        self.t0, self.t1 = t0, t1
        dark = theme == 'dark'  # white text
        shadow = theme in ('dark', 'person')
        base_col = WHITE if theme in ('dark', 'person') else BLACK
        self.lines = []
        for style, words, col in lines:
            size = STYLES[style][1]
            for _ in range(20):
                ws = [Word(w, t, style, col or base_col, size, shadow) for w, t in words]
                sp = font(STYLES[style][0], size).getlength(' ') * (1.0 if style == 'spaced' else 1.0) + (size*0.75 if style == 'spaced' else 0)
                lw = sum(w.w for w in ws) + sp * (len(ws) - 1)
                if lw <= maxw:
                    break
                size = int(size * 0.92)
            self.lines.append((style, ws, sp, lw, size))
        # vertical layout using ink heights
        heights = []
        for style, ws, sp, lw, size in self.lines:
            f = ws[0].f
            txt = ' '.join(w.text for w in ws)
            bb = f.getbbox(txt, anchor='ls')
            heights.append((-bb[1], bb[3]))  # above, below baseline
        gap = 6
        total = sum(a + b for a, b in heights) + gap * (len(heights) - 1)
        y = cy - total / 2
        self.baselines = []
        for (a, b) in heights:
            self.baselines.append(y + a)
            y += a + b + gap

    def draw(self, canvas, t):
        if t < self.t0 - 0.01 or t >= self.t1:
            return
        exit_k = 0.0
        if self.t1 - t < 0.16:
            exit_k = 1 - (self.t1 - t) / 0.16
        for (style, ws, sp, lw, size), by in zip(self.lines, self.baselines):
            x = W / 2 - lw / 2
            for w in ws:
                w.draw(canvas, t, x, int(by), exit_k)
                x += w.w + sp

# ---------------- backgrounds ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def bg_red():
    img = np.zeros((H, W, 3), np.float32)
    for (cx, cy, r, col) in [(1000, 150, 1100, (130, 4, 8)), (60, 1750, 900, (95, 0, 4)), (700, 1000, 600, (40, 0, 0))]:
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        k = np.clip(1 - d, 0, 1) ** 1.8
        img += k[..., None] * np.array(col, np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.ellipse((-700, 900, 1500, 3100), outline=(255, 60, 60, 28), width=3)
    d.ellipse((300, -900, 2400, 1100), outline=(255, 60, 60, 22), width=3)
    im.alpha_composite(ov)
    return im

def grid_layer():
    g = np.ones((H, W), np.float32) * 255
    cx, cy, half, step = 540, 900, 400, 36
    m = (np.abs(xx - cx) < half) & (np.abs(yy - cy) < half)
    lines = ((np.mod(xx - cx, step) < 2) | (np.mod(yy - cy, step) < 2)) & m
    fade = np.clip(1 - np.maximum(np.abs(xx - cx), np.abs(yy - cy)) / half, 0, 1)
    fade = np.clip(fade * 4, 0, 1)
    g -= lines * fade * 30
    return Image.fromarray(g.astype(np.uint8)).convert('RGBA')

def star_poly(cx, cy, r1, r2, n, ang):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = ang + math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

BG_RED = bg_red()
BG_GRID = grid_layer()

def bg_white(t):
    im = BG_GRID.copy(); d = ImageDraw.Draw(im)
    a = t * 0.35
    d.polygon(star_poly(70, 60, 330, 170, 8, a), fill=BLACK)
    d.polygon(star_poly(1010, 1880, 330, 170, 8, -a), fill=BLACK)
    return im

def make_grey():
    base = Image.new('RGB', (W, H), (206, 206, 206))
    lat = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(lat)
    for i in range(-10, 30):
        for j in range(-10, 40):
            x, y = i * 260, j * 260
            d.rectangle((x + 40, y + 40, x + 220, y + 220), fill=255)
    lat = lat.rotate(40, resample=Image.BILINEAR).crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
    lat = lat.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * 0.85))
    white = Image.new('RGB', (W, H), (250, 250, 250))
    return Image.composite(white, base, lat).convert('RGBA')

BG_GREY_BASE = make_grey()

def blob(d, cx, cy, r, ang):
    for i in range(6):
        a = ang + i * math.pi / 3
        px, py = cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a)
        d.ellipse((px - r * 0.48, py - r * 0.48, px + r * 0.48, py + r * 0.48), fill=BLACK)
    d.ellipse((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), fill=BLACK)

def bg_grey(t):
    im = BG_GREY_BASE.copy(); d = ImageDraw.Draw(im)
    blob(d, 1000, 120, 360, t * 0.3)
    blob(d, 60, 1820, 360, -t * 0.3)
    return im

# ---------------- timeline ----------------
P = 'person'
segments = [  # (t0, t1, kind)
    (0.0, 3.40, 'red'), (3.40, 15.26, P), (15.26, 16.74, 'white'),
    (16.74, 27.42, P), (27.42, 30.84, 'grey'), (30.84, 33.95, P), (33.95, DUR + 1, 'white'),
]
PC = 1060  # caption center y on person
groups = [
    Group(0.0, 3.40, [
        ('script', [('салмақ', 0.0), ('тастау', 0.36)], None),
        ('spaced', [('үшін', 0.8), ('мына', 1.04)], None),
        ('huge', [('топ-3', 1.24)], None),
        ('script', [('қателікті', 1.8)], PINK),
        ('spaced', [('мүлдем', 2.32), ('жасамаңыз', 2.7)], None),
    ], 860, 'dark'),
    Group(3.40, 5.94, [
        ('script', [('өз-өзіңізді', 3.48)], None),
        ('spaced', [('мүлдем', 4.48)], None),
        ('bold', [('аш', 5.02), ('ұстамаңыз', 5.12)], None),
    ], PC, P),
    Group(5.94, 7.45, [
        ('script', [('егер', 5.94)], None),
        ('bold', [('аш', 6.54), ('ұстайтын', 6.62)], None),
        ('spaced', [('болсаңыз', 7.06)], None),
    ], PC, P),
    Group(7.45, 8.64, [
        ('script', [('ол', 7.48), ('сіздің', 7.6)], None),
        ('bold', [('майыңыз', 7.92)], None),
        ('spaced', [('емес', 8.3)], None),
    ], PC, P),
    Group(8.64, 11.64, [
        ('script', [('кейін', 8.64), ('үзіліп', 9.24)], None),
        ('bold', [('артық', 9.74), ('көп', 10.22)], None),
        ('spaced', [('тамақ', 10.6), ('жейтін', 10.86)], None),
        ('script', [('боласыз', 11.12)], PINK),
    ], PC, P),
    Group(11.64, 13.24, [
        ('script', [('қоя', 11.64), ('беріп', 11.92)], None),
        ('bold', [('«бүгін', 12.24)], None),
        ('bold', [('жей', 12.46), ('салайын»', 12.62)], None),
        ('spaced', [('деп', 13.0)], None),
    ], PC, P),
    Group(13.24, 15.26, [
        ('script', [('ертеңге', 13.24)], None),
        ('spaced', [('қалдырмай', 13.86)], None),
        ('script', [('бүгіннен', 14.26)], PINK),
        ('bold', [('бастаңыз', 14.78)], None),
    ], PC, P),
    Group(15.26, 16.74, [
        ('spaced', [('бұл', 15.26), ('сіздің', 15.5)], None),
        ('huge', [('екінші', 15.82)], None),
        ('script', [('мәселеңіз', 16.34)], None),
    ], 900, 'light'),
    Group(16.74, 18.06, [
        ('script', [('үшінші', 16.74)], None),
        ('bold', [('қателігіңіз', 17.44)], None),
    ], PC, P),
    Group(18.06, 21.46, [
        ('spaced', [('тек', 18.06), ('қана', 18.58)], None),
        ('bold', [('ұнды', 18.76), ('кесіп', 19.16)], None),
        ('script', [('өз', 19.64), ('әдеттеріңізді', 20.12)], None),
        ('bold', [('өзгертпеу', 20.88)], PINK),
    ], PC, P),
    Group(21.46, 24.84, [
        ('script', [('яғни', 21.46)], None),
        ('bold', [('шамадан', 21.96), ('тыс', 22.48)], None),
        ('spaced', [('тамақ', 22.8), ('пен', 23.28), ('тәттіні', 23.5)], None),
        ('script', [('тойып', 23.86), ('жеу', 24.44)], PINK),
    ], PC, P),
    Group(24.84, 27.42, [
        ('script', [('көп', 24.84), ('адам', 25.48)], None),
        ('bold', [('оңай', 25.78), ('әрі', 26.16), ('тез', 26.38)], None),
        ('spaced', [('арықтағысы', 26.7)], None),
        ('script', [('келеді', 27.08)], None),
    ], PC, P),
    Group(27.42, 29.12, [
        ('script', [('бірақ', 27.42)], None),
        ('spaced', [('дұрыс', 27.8), ('жүйе', 28.28)], None),
        ('bold', [('болмағандықтан', 28.48)], None),
    ], 900, 'light'),
    Group(29.12, 30.84, [
        ('script', [('оңай', 29.12), ('жолда', 29.62)], None),
        ('huge', [('тастап', 29.9)], None),
        ('spaced', [('кете', 30.3), ('салады', 30.5)], None),
    ], 900, 'light'),
    Group(30.84, 32.50, [
        ('script', [('егер', 30.84), ('сіз', 31.32)], None),
        ('spaced', [('бұл', 31.6), ('жолы', 31.84)], None),
        ('bold', [('арықтауды', 32.02)], None),
    ], PC, P),
    Group(32.50, 33.95, [
        ('script', [('соңына', 32.56), ('дейін', 32.98)], None),
        ('bold', [('жеткіземін', 33.2)], PINK),
        ('spaced', [('десеңіз', 33.6)], None),
    ], PC, P),
    Group(33.95, DUR + 1, [
        ('script', [('төменге', 34.02)], None),
        ('huge', [('«плюс»', 34.6)], None),
        ('spaced', [('қалдырыңыз', 34.94)], None),
    ], 820, 'light'),
]

def plus_badge(canvas, t):
    lt = t - 34.75
    if lt < 0:
        return
    k = ease(lt / 0.3)
    s = int(170 * (0.6 + 0.4 * k))
    b = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=s // 4, fill=BLACK + (255,))
    th = max(4, s // 9); L = s * 0.28
    d.rectangle((s / 2 - th / 2, s / 2 - L, s / 2 + th / 2, s / 2 + L), fill=(255, 255, 255, 255))
    d.rectangle((s / 2 - L, s / 2 - th / 2, s / 2 + L, s / 2 + th / 2), fill=(255, 255, 255, 255))
    canvas.alpha_composite(b, (W // 2 - s // 2, 1130 - s // 2))

# person zoom per group (jump-cut feel)
person_groups = [g for g in groups if g.lines and True]

def person_zoom(t):
    starts = [g.t0 for g in groups]
    idx = max(i for i, s in enumerate(starts) if s <= t + 1e-6)
    z = 1.05 if idx % 2 == 0 else 1.13
    # small punch-in at each group start
    lt = t - starts[idx]
    z += 0.04 * (1 - ease(lt / 0.25))
    return z

def seg_at(t):
    for s in segments:
        if s[0] <= t < s[1]:
            return s

def frame(t, person):
    s0, s1, kind = seg_at(t)
    if kind == P:
        z = person_zoom(t)
        cw, ch = W / z, H / z
        cx, cy = 540, 820
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        im = person.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR).convert('RGBA')
        # subtle bottom vignette for legibility
        im.alpha_composite(VIG)
    else:
        lt = t - s0
        bg = BG_RED.copy() if kind == 'red' else (bg_white(t) if kind == 'white' else bg_grey(t))
        im = bg
    for g in groups:
        g.draw(im, t)
    if t > 33.95:
        plus_badge(im, t)
    # transition into card: zoom+blur from previous frame content
    lt = t - s0
    if s0 > 0 and lt < 0.2:
        k = ease(lt / 0.2)
        sc = 1.12 - 0.12 * k
        nw, nh = int(W * sc), int(H * sc)
        big = im.resize((nw, nh), Image.BILINEAR).crop(((nw - W) // 2, (nh - H) // 2, (nw - W) // 2 + W, (nh - H) // 2 + H))
        r = (1 - k) * 10
        if r > 0.5:
            big = big.filter(ImageFilter.BoxBlur(r))
        im = big
    return im.convert('RGB')

v = np.zeros((H, W, 4), np.uint8)
ramp = np.exp(-((yy - 1060) / 260) ** 2)
v[..., 3] = (ramp * 70).astype(np.uint8)
VIG = Image.fromarray(v, 'RGBA')

def main():
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', 'delogo=x=40:y=40:w=310:h=105,fps=30',
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    if PREVIEW:
        times = [float(x) for x in sys.argv[2].split(',')]
        fi = 0; ims = []
        while times:
            buf = dec.stdout.read(W * H * 3)
            if not buf: break
            t = fi / FPS
            if t >= times[0] - 1e-6:
                times.pop(0)
                person = Image.frombuffer('RGB', (W, H), buf)
                ims.append(frame(t, person).resize((270, 480)))
            fi += 1
        dec.kill()
        cols = 6; rows = math.ceil(len(ims) / cols)
        sheet = Image.new('RGB', (cols * 270, rows * 480))
        for i, m in enumerate(ims):
            sheet.paste(m, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(OUT)
        return
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    fi = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = fi / FPS
        person = Image.frombuffer('RGB', (W, H), buf)
        enc.stdin.write(frame(t, person).tobytes())
        fi += 1
        if fi % 100 == 0: print(fi, flush=True)
    enc.stdin.close(); enc.wait()

main()
