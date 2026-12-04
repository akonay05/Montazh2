"""Render vertical video: voice + styled subtitles + hook + ending card.

Usage:
  python3 render.py                     # designed animated background
  python3 render.py --bg my_clips.mp4   # your own footage as background
  python3 render.py --preview 12        # render only first 12 seconds
Outputs: out/video.mp4, out/subtitles.srt
"""
import json, re, math, argparse, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ap = argparse.ArgumentParser()
ap.add_argument('--bg'); ap.add_argument('--preview', type=float)
ap.add_argument('--audio', default='assets/voice.mp3'); ap.add_argument('--out', default='out/video.mp4')
args = ap.parse_args()
os.makedirs('out', exist_ok=True)

SCRIPT = 'fonts/BadScript-Regular.ttf'
SANS = 'fonts/Montserrat.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
YELLOW = (255, 214, 92); WHITE = (255, 255, 255); ROSE = (255, 150, 140)

def sans(size, weight=b'SemiBold'):
    f = ImageFont.truetype(SANS, size); f.set_variation_by_name(weight); return f

# ---------------- hook / ending / emphasis config ----------------
HOOK = [("Бәрі сәбиге қуанды...", WHITE, 96), ("ал ана ше?", YELLOW, 112)]
HOOK_END = 7.6
END_TEXT = [("Анаға", WHITE, 120), ("қамқор бол!", YELLOW, 130)]
EMPH = {  # normalized word -> colour
 'роддомнан': YELLOW, 'шашу': YELLOW, 'гүл': YELLOW, 'күлкі': YELLOW, 'қуанады': YELLOW,
 'тоғыз': YELLOW, 'жүректі': YELLOW, 'өлім': ROSE, 'өмірдің': YELLOW, 'көлеңкеде': ROSE,
 'жараңды': ROSE, 'ұйқысыз': ROSE, 'нәзік': YELLOW, 'сәби': YELLOW, 'өзің': YELLOW, 'қалайсың': YELLOW,
 'жылы': YELLOW, 'арманға': ROSE, 'демалып': ROSE, 'ұмытып': ROSE, 'қорғансыз': ROSE,
 'мейірім': YELLOW, 'қамқорлыққа': YELLOW, 'мықтысың': YELLOW, 'жалғыз': YELLOW, 'емессің': YELLOW,
 'жылулық': YELLOW, 'тыныш': YELLOW, 'жетіспеді': ROSE, 'ше': YELLOW,
}
BIG_CHUNKS = {'ал сен ше'}           # shown alone, big, centred
norm = lambda s: re.sub(r'[^\w]', '', s.lower())

# ---------------- words -> chunks ----------------
tim = json.load(open('data/timings.json'))
words = []
for t in tim:
    if not norm(t['w']) and words and t['w'] != '👇':
        words[-1]['w'] += ' ' + t['w'] if t['w'] == '—' else t['w']; continue
    words.append(dict(t))
chunks, cur = [], []
for w in words:
    cur.append(w)
    txt = ' '.join(x['w'] for x in cur)
    brk = re.search(r'[.?!…—»:]+$', w['w']) or (w['w'].endswith(',') and len(txt) > 13) or len(cur) >= 4 or len(txt) > 26
    if norm(txt) in [b.replace(' ', '') for b in BIG_CHUNKS]: brk = True
    if brk: chunks.append(cur); cur = []
if cur: chunks.append(cur)
# don't leave lonely emoji
if chunks[-1][0]['w'] == '👇' and len(chunks) > 1: chunks[-2] += chunks.pop()
AUDIO_LEN = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', args.audio]))
DUR = AUDIO_LEN + 2.2
for i, c in enumerate(chunks):
    c0 = c[0]['start']; nxt = chunks[i + 1][0]['start'] if i + 1 < len(chunks) else DUR - 1.6
    c_end = min(nxt, c[-1]['end'] + 0.9)
    for w in c: w['cs'], w['ce'] = c0, c_end

# ---------------- SRT ----------------
def ts(t):
    t = max(t, 0); return f"{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(t*1000%1000):03}"
with open('out/subtitles.srt', 'w', encoding='utf-8') as f:
    for i, c in enumerate(chunks, 1):
        f.write(f"{i}\n{ts(c[0]['cs'])} --> {ts(c[0]['ce'])}\n{' '.join(w['w'] for w in c)}\n\n")

# ---------------- sprites ----------------
def text_sprite(txt, font, color, glow=None, stroke=0):
    bb = font.getbbox(txt); pad = 40; asc, desc = font.getmetrics()
    w, h = bb[2] - bb[0] + pad * 2, asc + desc + pad * 2
    base = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(base)
    d.text((pad - bb[0], pad), txt, font=font, fill=color, stroke_width=stroke, stroke_fill=color)
    a = base.split()[3]
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * .85))
    sh2 = Image.new('RGBA', (w, h), (0, 0, 0, 0)); sh2.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: v * .6))
    out = Image.alpha_composite(sh, sh2)
    if glow:
        g = Image.new('RGBA', (w, h), glow + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * .55))
        out = Image.alpha_composite(out, g)
    out = Image.alpha_composite(out, base)
    return out, pad, pad + asc  # baseline offset

def emoji_sprite(ch, size):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new('RGBA', (160, 160)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); s = size / im.height
    return im.resize((int(im.width * s), size), Image.LANCZOS)

F_BODY = sans(70); F_EMPH = ImageFont.truetype(SCRIPT, 104); F_BIG = ImageFont.truetype(SCRIPT, 150)
SPACE = 20; MAXW = 940; SUB_Y = 1260
layouts = []
for c in chunks:
    big = norm(' '.join(w['w'] for w in c)) in [b.replace(' ', '') for b in BIG_CHUNKS]
    items = []
    for w in c:
        if w['w'] == '👇':
            items.append((w, emoji_sprite('👇', 80), 0, True, 70)); continue
        col = EMPH.get(norm(w['w']))
        if big: sp, pad, bl = text_sprite(w['w'], F_BIG, YELLOW if norm(w['w']) == 'ше' else WHITE, glow=(255, 170, 60))
        elif col: sp, pad, bl = text_sprite(w['w'], F_EMPH, col, glow=(255, 150, 40) if col == YELLOW else (230, 60, 60))
        else: sp, pad, bl = text_sprite(w['w'], F_BODY, WHITE)
        items.append((w, sp, pad, bool(col) or big, bl))
    # line wrapping
    lines, line, lw = [], [], 0
    for it in items:
        iw = it[1].width - 2 * it[2]
        if line and lw + SPACE + iw > MAXW: lines.append(line); line, lw = [], 0
        lw += (SPACE if line else 0) + iw; line.append(it)
    lines.append(line)
    lh = 175 if big else 112
    y0 = (H // 2 - 120 if big else SUB_Y) - (len(lines) - 1) * lh // 2
    placed = []
    for li, line in enumerate(lines):
        tot = sum(it[1].width - 2 * it[2] for it in line) + SPACE * (len(line) - 1)
        x = (W - tot) // 2
        for w, sp, pad, em, bl in line:
            iw = sp.width - 2 * pad
            cy = y0 + li * lh
            placed.append(dict(w=w, sp=sp, x=x - pad, y=cy + 22 - bl, em=em))
            x += iw + SPACE
    layouts.append(placed)

def hook_sprites(spec, rot=-4):
    out = []
    for txt, col, size in spec:
        f = ImageFont.truetype(SCRIPT, size)
        sp, pad, bl = text_sprite(txt, f, col, glow=(255, 160, 50) if col == YELLOW else (120, 140, 255))
        out.append(sp.rotate(rot, resample=Image.BICUBIC, expand=True))
    return out
HOOK_SP = hook_sprites(HOOK); END_SP = hook_sprites(END_TEXT, rot=-3)

# ---------------- background ----------------
BW, BH = 540, 960
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
def grad(top, mid, bot, glow, gpos):
    t = yy / BH
    c = np.where(t[..., None] < .55, np.array(top) + (np.array(mid) - np.array(top)) * (t[..., None] / .55),
                 np.array(mid) + (np.array(bot) - np.array(mid)) * ((t[..., None] - .55) / .45))
    d = np.sqrt(((xx - gpos[0] * BW) / BW) ** 2 + ((yy - gpos[1] * BH) / BH * .8) ** 2)
    c = c + np.array(glow) * np.exp(-(d / .33) ** 2)[..., None]
    return c.astype(np.float32)
WARM = grad((14, 22, 70), (40, 30, 70), (95, 45, 25), (120, 60, 15), (.5, .78))
COOL = grad((6, 12, 40), (12, 22, 60), (20, 25, 45), (20, 40, 90), (.5, .45))
vig = (1 - .65 * np.clip(np.sqrt(((xx - BW / 2) / (BW * .62)) ** 2 + ((yy - BH / 2) / (BH * .62)) ** 2) - .35, 0, 1) ** 1.4)[..., None].astype(np.float32)
# mood keyframes (t, coolness 0..1)
MOOD = [(0, 0), (16, .1), (18.5, .75), (43, .85), (59, .7), (64, .9), (80, .2), (96, 0), (200, 0)]
def mood(t):
    for (a, va), (b, vb) in zip(MOOD, MOOD[1:]):
        if a <= t <= b: s = (t - a) / (b - a); s = s * s * (3 - 2 * s); return va + (vb - va) * s
    return 0
rng = np.random.default_rng(7)
N = 34
bok = dict(x=rng.uniform(0, BW, N), y=rng.uniform(0, BH, N), r=rng.uniform(8, 46, N), vx=rng.uniform(-4, 4, N),
           vy=rng.uniform(-9, -2, N), ph=rng.uniform(0, 6.28, N), warm=rng.uniform(0, 1, N) < .7, a=rng.uniform(.10, .32, N))
def bokeh_layer(t, cool):
    L = np.zeros((BH, BW, 3), np.float32)
    for i in range(N):
        x = (bok['x'][i] + bok['vx'][i] * t) % (BW + 100) - 50
        y = (bok['y'][i] + bok['vy'][i] * t) % (BH + 100) - 50
        r = bok['r'][i]; a = bok['a'][i] * (.6 + .4 * math.sin(t * .8 + bok['ph'][i]))
        warmc = np.array((255, 170, 80)); coolc = np.array((110, 150, 255))
        col = (warmc * (1 - cool) + coolc * cool) if bok['warm'][i] else coolc
        x0, x1 = int(max(x - r - 2, 0)), int(min(x + r + 2, BW)); y0, y1 = int(max(y - r - 2, 0)), int(min(y + r + 2, BH))
        if x0 >= x1 or y0 >= y1: continue
        d = np.sqrt((xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2) / r
        m = np.clip((1 - d) * 3, 0, 1) * (0.75 + .25 * np.clip(d, 0, 1)) * a
        L[y0:y1, x0:x1] += m[..., None] * col
    return L
grains = [rng.normal(0, 3, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]

bg_proc = None
if args.bg:
    bg_proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', args.bg, '-vf',
        f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
        stdout=subprocess.PIPE)

def background(t):
    if bg_proc:
        raw = bg_proc.stdout.read(W * H * 3)
        return Image.frombytes('RGB', (W, H), raw)
    cool = mood(t)
    breathe = 1 + .06 * math.sin(t * .5)
    base = WARM * (1 - cool) + COOL * cool
    img = (base * breathe + bokeh_layer(t, cool)) * vig
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return im

BAND = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (np.clip(1 - np.abs(np.arange(H) - SUB_Y) / 330, 0, 1) ** 1.5 * 150).astype(np.uint8)[:, None].repeat(W, 1)]), "RGBA")
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3

def paste(frame, sp, x, y, alpha=1., scale=1.):
    if alpha <= 0.01: return
    if scale != 1:
        nw, nh = max(1, int(sp.width * scale)), max(1, int(sp.height * scale))
        x += (sp.width - nw) // 2; y += (sp.height - nh) // 2; sp = sp.resize((nw, nh), Image.BILINEAR)
    if alpha < .99:
        sp = sp.copy(); sp.putalpha(sp.split()[3].point(lambda v: int(v * alpha)))
    frame.alpha_composite(sp, (int(x), int(y)))

def render_frame(fi):
    t = fi / FPS
    frame = background(t).convert('RGBA')
    if bg_proc: frame.alpha_composite(BAND)
    # hook
    if t < HOOK_END + .6:
        for k, sp in enumerate(HOOK_SP):
            st = .15 + k * .55
            p = ease((t - st) / .7); out = 1 - ease((t - HOOK_END) / .6)
            x = 60 if k == 0 else W - sp.width - 50
            y = 170 + k * 120
            paste(frame, sp, x, y + (1 - p) * 30, p * out)
    # ending
    if t > AUDIO_LEN - .4:
        p = ease((t - AUDIO_LEN + .4) / 1.0)
        dim = Image.new('RGBA', (W, H), (5, 8, 25, int(150 * p))); frame.alpha_composite(dim)
        for k, sp in enumerate(END_SP):
            pk = ease((t - AUDIO_LEN + .2 - k * .45) / .8)
            paste(frame, sp, (W - sp.width) // 2 + (-60 if k == 0 else 50), 760 + k * 150 + (1 - pk) * 25, pk)
    # subtitles
    for lay in layouts:
        w0 = lay[0]['w']
        if not (w0['cs'] - .05 <= t <= w0['ce'] + .25): continue
        fade_out = 1 - ease((t - w0['ce']) / .25)
        for it in lay:
            w = it['w']; p = ease((t - w['start'] + .04) / (.28 if it['em'] else .18))
            if p <= 0: continue
            sc = (1.25 - .25 * p) if it['em'] else 1
            paste(frame, it['sp'], it['x'], it['y'] + (1 - p) * 18, p * fade_out, sc)
    out = np.asarray(frame.convert('RGB')).astype(np.float32)
    g = grains[fi % 6]; out[::2, ::2] += g; out[1::2, 1::2] += g
    return np.clip(out, 0, 255).astype(np.uint8)

dur = min(DUR, args.preview) if args.preview else DUR
nf = int(dur * FPS)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', args.audio, '-t', f'{dur:.2f}', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '9M', '-bufsize', '18M',
    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', f'apad=pad_dur=3', '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)
for fi in range(nf):
    enc.stdin.write(render_frame(fi).tobytes())
    if fi % 300 == 0: print(f'{fi}/{nf}', flush=True)
enc.stdin.close(); enc.wait()
print('done', args.out, f'{dur:.1f}s', len(chunks), 'subtitle chunks')
