"""Coffee DTX talking-head edit: hook, mistake titles, word-by-word subtitles, punch-in zooms, SFX.

Usage (from repo root):
  python3 coffee/render_coffee.py --src path/to/source.mov            # full render -> out/coffee_dtx.mp4
  python3 coffee/render_coffee.py --src source.mov --preview 6        # first 6 seconds only
  python3 coffee/render_coffee.py --src source.mov --still 4.2        # single frame PNG for checking
Text: coffee/text.txt (edit wording here). Timing source: coffee/whisper_words.json.
"""
import json, re, math, argparse, subprocess, os, difflib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
ap = argparse.ArgumentParser()
ap.add_argument('--src', required=True); ap.add_argument('--out', default=os.path.join(ROOT, 'out/coffee_dtx.mp4'))
ap.add_argument('--preview', type=float); ap.add_argument('--still', type=float)
args = ap.parse_args()

SANS = os.path.join(ROOT, 'fonts/Montserrat.ttf')
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
YELLOW = (255, 221, 0); WHITE = (255, 255, 255); BLACK = (0, 0, 0); RED = (235, 30, 45); GREEN = (60, 220, 110)

def font(size, weight=b'Black'):
    f = ImageFont.truetype(SANS, size); f.set_variation_by_name(weight); return f

# ---------------- align script text to whisper word timings ----------------
SPOKEN = {'топ-3': 'топүш', '«+»': 'плюс'}
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
ww = json.load(open(os.path.join(HERE, 'whisper_words.json')))
text = open(os.path.join(HERE, 'text.txt'), encoding='utf-8').read().split()
wc, wt = [], []
for s, e, w in ww:
    w = norm(w)
    for i, c in enumerate(w): wc.append(c); wt.append(s + (e - s) * (i + .5) / max(len(w), 1))
oc, owner = [], []
for k, w in enumerate(text):
    for c in norm(SPOKEN.get(w.lower(), w)): oc.append(c); owner.append(k)
ct = [None] * len(oc)
for a, b, n in difflib.SequenceMatcher(None, oc, wc, autojunk=False).get_matching_blocks():
    for i in range(n): ct[a + i] = wt[b + i]
known = [i for i, t in enumerate(ct) if t is not None]
for i in range(len(ct)):
    if ct[i] is None:
        p = max([k for k in known if k < i], default=None); q = min([k for k in known if k > i], default=None)
        ct[i] = ct[q] if p is None else ct[p] + .05 * (i - p) if q is None else ct[p] + (ct[q] - ct[p]) * (i - p) / (q - p)
words = []
for k, w in enumerate(text):
    ts = [ct[i] for i in range(len(oc)) if owner[i] == k] or [words[-1]['end']]
    words.append(dict(w=w, start=min(ts) - .07, end=max(ts) + .08))
for i in range(1, len(words)): words[i]['start'] = max(words[i]['start'], words[i - 1]['start'] + .04)
words[0]['start'] = 0.0
json.dump([{k: (round(v, 3) if isinstance(v, float) else v) for k, v in w.items()} for w in words],
          open(os.path.join(HERE, 'timings.json'), 'w'), ensure_ascii=False, indent=0)
T = lambda word, nth=0: [w for w in words if norm(w['w']) == norm(word)][nth]['start']

# ---------------- edit plan ----------------
KEY = {  # words drawn on a yellow box (meaning carriers)
 'топ3', 'қателікті', 'аш', 'майыңыз', 'кетпейді', 'артық', 'бүгіннен', 'ертеңге', 'екінші', 'үшінші',
 'өнімге', 'әдеттеріңізді', 'тәттіні', 'тез', 'жүйе', 'орта', 'жолда', 'соңына', 'дейін', '+', 'шамадан', 'тыс'}
EMO = {'тәттіні': '🍩', 'ертеңге': '⏰', 'аш': '🍽', 'майыңыз': '🔥', 'жүйе': '📋', '+': '👇', 'жасамаңыз': '🚫'}
AUD_LEN = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', args.src]))
S1, S2, S3, S4 = T('Өзіңізді'), T('Қой'), T('Үшінші'), T('Егер', 1)
SECTIONS = [  # (start, end, small label, big title, label colour)
    (S1 - .1, S2 - .15, '1-ҚАТЕЛІК', 'Аш жүру', RED),
    (S2 - .1, S3 - .15, '2-ҚАТЕЛІК', 'Ертеңге қалдыру', RED),
    (S3 - .1, S4 - .15, '3-ҚАТЕЛІК', 'Әдетті өзгертпеу', RED),
]
HOOK_END = S1 - .1
# punch-in zoom keyframes: change on every sentence start
sent_starts = [0] + [words[i + 1]['start'] for i in range(len(words) - 1) if re.search(r'[.?!]$', words[i]['w'])]
ZOOMS = [(t, [1.0, 1.13, 1.04, 1.16][k % 4]) for k, t in enumerate(sent_starts)]
ZOOMS[0] = (0, 1.18)  # hook starts punched-in, then settles
FOCUS = (540, 620)  # face area stays put while zooming

# ---------------- subtitle chunks ----------------
chunks, cur = [], []
for w in words:
    cur.append(w); txt = ' '.join(x['w'] for x in cur)
    if re.search(r'[.?!,—»]$', w['w']) or len(cur) >= 3 or len(txt) > 17:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
for i, c in enumerate(chunks):
    nxt = chunks[i + 1][0]['start'] if i + 1 < len(chunks) else AUD_LEN
    c_end = min(nxt, c[-1]['end'] + .6)
    for w in c: w['cs'], w['ce'] = c[0]['start'], c_end

def srt_ts(t):
    t = max(t, 0); return f"{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(t*1000%1000):03}"
with open(os.path.join(ROOT, 'out/coffee_dtx.srt'), 'w', encoding='utf-8') as f:
    for i, c in enumerate(chunks, 1):
        f.write(f"{i}\n{srt_ts(c[0]['cs'])} --> {srt_ts(c[0]['ce'])}\n{' '.join(w['w'] for w in c)}\n\n")

# ---------------- sprites ----------------
def shadowed(base, blur=12, strength=.7, off=(0, 8)):
    a = base.split()[3]
    sh = Image.new('RGBA', base.size, (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * strength)))
    out = Image.new('RGBA', base.size); out.alpha_composite(sh, off); out.alpha_composite(base); return out

def word_sprite(txt, f, fill, stroke=10, box=None, box_pad=(22, 10), radius=22, rot=0):
    bb = f.getbbox(txt, stroke_width=0); asc, desc = f.getmetrics()
    tw, th = bb[2] - bb[0], asc + desc
    pad = 40; bx, by = box_pad if box else (0, 0)
    w, h = tw + 2 * (pad + bx), th + 2 * (pad + by)
    im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im)
    if box: d.rounded_rectangle((pad, pad + by * .2, w - pad, h - pad - by * .2), radius, fill=box)
    if box: d.text((pad + bx - bb[0], pad + by), txt, font=f, fill=fill)
    else: d.text((pad - bb[0], pad), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLACK)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return shadowed(im), pad

def emoji_sprite(ch, size):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new('RGBA', (180, 160)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); s = size / im.height
    return im.resize((max(1, int(im.width * s)), size), Image.LANCZOS)

F_SUB = font(82); SPACE = 34; MAXW = 940; SUB_HI, SUB_LO = 1085, 1590

# where is the product can? (purple pixels, sampled at 5 fps) -> keep subtitles off it
_small = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', args.src, '-vf', 'fps=5,scale=108:192',
                       '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']), np.uint8).reshape(-1, 192, 108, 3).astype(int)
_R, _G, _B = _small[..., 0], _small[..., 1], _small[..., 2]
_m = (_B > _G + 15) & (_R > _G + 12) & (_B > _R - 30) & (_R < 160) & (_B < 170) & (_B > 55)
CAN_HELD = []  # True when the can is lifted to chest height
for i in range(len(_small)):
    ys = np.nonzero(_m[i])[0]
    CAN_HELD.append(len(ys) > 40 and np.percentile(ys, 10) * 10 < 1300)
def can_held(a, b):
    v = CAN_HELD[int(a * 5):max(int(b * 5), int(a * 5) + 1)]; return sum(v) * 2 > len(v)
layouts = []
for c in chunks:
    items = []
    for w in c:
        t = w['w'].upper().strip('«»,.?!:') if w['w'] != '«+»' else '+'
        t = t.replace('«', '').replace('»', '')
        key = norm(w['w']) in KEY or w['w'] == '«+»'
        if key:
            sp, pad = word_sprite(t, F_SUB, BLACK, box=YELLOW)
            act = sp
        else:
            sp, pad = word_sprite(t, F_SUB, WHITE)
            act, _ = word_sprite(t, F_SUB, YELLOW)
        items.append(dict(w=w, sp=sp, act=act, pad=pad, key=key))
    lines, line, lw = [], [], 0
    for it in items:
        iw = it['sp'].width - 2 * it['pad']
        if line and lw + SPACE + iw > MAXW: lines.append(line); line, lw = [], 0
        lw += (SPACE if line else 0) + iw; line.append(it)
    lines.append(line)
    lh = 118; y0 = (SUB_LO if can_held(c[0]['start'], c[-1]['end']) else SUB_HI) - (len(lines) - 1) * lh // 2
    placed = []
    for li, line in enumerate(lines):
        tot = sum(it['sp'].width - 2 * it['pad'] for it in line) + SPACE * (len(line) - 1)
        x = (W - tot) // 2
        for it in line:
            iw = it['sp'].width - 2 * it['pad']; h_ = it['sp'].height
            it.update(x=x - it['pad'], y=y0 + li * lh - h_ // 2)
            x += iw + SPACE; placed.append(it)
    emo = next((EMO[norm(w['w']) or w['w'].strip('«»')] for w in c if (norm(w['w']) or w['w'].strip('«»')) in EMO), None)
    if emo:
        es = emoji_sprite(emo, 92); last = placed[-1]
        ex = min(last['x'] + last['sp'].width - last['pad'] + 18, W - es.width - 10)
        placed.append(dict(emoji=es, x=ex, y=last['y'] + last['sp'].height // 2 - es.height // 2 - 4, w=c[[norm(x['w']) or x['w'].strip('«»') for x in c].index(next(k for k in [norm(x['w']) or x['w'].strip('«»') for x in c] if k in EMO))]))
    layouts.append(placed)

# hook + section titles + CTA (top of frame, over the wall)
HOOK_A, _ = word_sprite('Салмақ тастағанда', font(64, b'ExtraBold'), WHITE, stroke=9)
HOOK_B, _ = word_sprite('ТОП-3 ҚАТЕЛІК', font(98), BLACK, box=YELLOW, box_pad=(34, 16), radius=28, rot=-3)
HOOK_X = emoji_sprite('❌', 92)
SEC = []
for st, en, lab, title, col in SECTIONS:
    a, _ = word_sprite(lab, font(58), WHITE, box=col, box_pad=(24, 8), radius=18, rot=-2)
    b, _ = word_sprite(title, font(84), WHITE, stroke=11)
    SEC.append((st, en, a, b))
CTA_A, _ = word_sprite('Төменге', font(70, b'ExtraBold'), WHITE, stroke=10)
CTA_B, _ = word_sprite('«+» қалдыр', font(100), BLACK, box=YELLOW, box_pad=(34, 14), radius=28, rot=-3)
CTA_E = emoji_sprite('👇', 120)

# ---------------- helpers ----------------
clamp = lambda x: min(max(x, 0.), 1.)
ease = lambda x: 1 - (1 - clamp(x)) ** 3
def back(x, s=2.2):
    x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

def paste(frame, sp, x, y, alpha=1., scale=1.):
    if alpha <= .01 or scale <= .02: return
    if abs(scale - 1) > .005:
        nw, nh = max(1, int(sp.width * scale)), max(1, int(sp.height * scale))
        x += (sp.width - nw) / 2; y += (sp.height - nh) / 2; sp = sp.resize((nw, nh), Image.BILINEAR)
    if alpha < .99:
        sp = sp.copy(); sp.putalpha(sp.split()[3].point(lambda v: int(v * alpha)))
    frame.alpha_composite(sp, (int(x), int(y)))

def zoom_at(t):
    z = ZOOMS[0][1]
    for k, (kt, kz) in enumerate(ZOOMS):
        if t >= kt:
            prev = ZOOMS[k - 1][1] if k else kz
            z = prev + (kz - prev) * ease((t - kt) / .14)
    return z * (1 + .012 * math.sin(t * 1.3))  # tiny handheld breathing

def apply_zoom(img, z):
    if z <= 1.001: return img
    cw, ch = W / z, H / z
    x0 = min(max(FOCUS[0] - cw / 2, 0), W - cw); y0 = min(max(FOCUS[1] - ch * .36, 0), H - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

def overlay(frame, t):
    # hook
    if t < HOOK_END + .35:
        out = 1 - ease((t - HOOK_END) / .35)
        pa = ease((t - .05) / .35); pb = back((t - .25) / .45)
        paste(frame, HOOK_A, (W - HOOK_A.width) / 2, 95 + (1 - pa) * 30, pa * out)
        paste(frame, HOOK_B, (W - HOOK_B.width) / 2, 175, out, pb)
        px = back((t - .7) / .4)
        paste(frame, HOOK_X, W / 2 + HOOK_B.width / 2 - 95, 150, out * clamp(px * 3), px)
    # section titles
    for st, en, a, b in SEC:
        if st - .05 <= t <= en + .3:
            out = 1 - ease((t - en) / .3)
            pa = back((t - st) / .4); pb = ease((t - st - .18) / .35)
            paste(frame, a, (W - a.width) / 2, 80, out, pa)
            paste(frame, b, (W - b.width) / 2, 190 + (1 - pb) * 30, pb * out)
    # CTA
    if t >= S4 - .1:
        pa = ease((t - S4) / .35); pb = back((t - S4 - .25) / .45)
        paste(frame, CTA_A, (W - CTA_A.width) / 2, 85 + (1 - pa) * 30, pa)
        paste(frame, CTA_B, (W - CTA_B.width) / 2, 170, 1, pb)
        bob = 14 * math.sin((t - S4) * 7)
        paste(frame, CTA_E, W / 2 + CTA_B.width / 2 - 95, 165 + bob, clamp(pb * 3), pb)
    # subtitles
    for lay in layouts:
        w0 = lay[0]['w']
        if not (w0['cs'] - .05 <= t <= w0['ce'] + .12): continue
        fo = 1 - ease((t - w0['ce']) / .12)
        for it in lay:
            w = it['w']; p = back((t - w['start'] + .03) / .22)
            if 'emoji' in it:
                paste(frame, it['emoji'], it['x'], it['y'] + 6 * math.sin(t * 6), fo * clamp(p * 3), p); continue
            if p <= 0: continue
            active = w['start'] - .03 <= t < w['end'] + .02
            sp = it['act'] if active else it['sp']
            sc = (.55 + .45 * p) * (1.08 if active else 1)
            paste(frame, sp, it['x'], it['y'], fo * clamp(p * 2.5), sc)

# ---------------- SFX (synth pop / whoosh) ----------------
def make_audio(path, dur):
    n = int(dur * SR); fx = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def pop(t, f0=900, g=.22):
        L = int(.09 * SR); tt = np.arange(L) / SR
        s = np.sin(2 * np.pi * (f0 * tt - 2500 * tt ** 2)) * np.exp(-tt * 45) * g
        i = int(t * SR); fx[i:i + L] += s[:max(0, min(L, n - i))]
    def whoosh(t, g=.10):
        L = int(.32 * SR); tt = np.arange(L) / L
        noise = rng.normal(0, 1, L).astype(np.float32)
        k = np.ones(25) / 25; noise = np.convolve(noise, k, 'same') * 3
        s = noise * np.sin(np.pi * tt) ** 2 * g
        i = int(max(t - .2, 0) * SR); fx[i:i + L] += s[:max(0, min(L, n - i))]
    pop(.25, 700); pop(.75, 1100)
    for st, *_ in SECTIONS: whoosh(st); pop(st + .05, 800)
    whoosh(S4); pop(S4 + .3, 1000)
    for t, _ in ZOOMS[1:]:
        if all(abs(t - s[0]) > .5 for s in SECTIONS) and abs(t - S4) > .5: whoosh(t, .05)
    for c in chunks:
        for w in c:
            if norm(w['w']) in KEY: pop(w['start'] + .02, 1300, .05)
    np.clip(fx, -1, 1, out=fx)
    (fx * 32767).astype('<i2').tofile(path)

# ---------------- render ----------------
VF = 'delogo=x=40:y=48:w=310:h=90'  # remove the CapCut watermark (top-left)
if args.still is not None:
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(args.still), '-i', args.src, '-vf', VF, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    fr = apply_zoom(Image.frombytes('RGB', (W, H), raw), zoom_at(args.still)).convert('RGBA'); overlay(fr, args.still)
    p = os.path.join(ROOT, f'out/coffee_still_{args.still:.1f}.png'); fr.convert('RGB').save(p); print(p); raise SystemExit

dur = min(AUD_LEN, args.preview) if args.preview else AUD_LEN
nf = int(dur * FPS)
fx_path = os.path.join('/tmp', 'coffee_fx.raw'); make_audio(fx_path, dur + .5)
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', args.src, '-t', f'{dur:.3f}', '-vf', VF + f',fps={FPS}',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', args.src, '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', fx_path,
    '-filter_complex', '[1:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[v];'
                       '[2:a]aformat=channel_layouts=stereo[f];[v][f]amix=inputs=2:normalize=0:duration=first[a]',
    '-map', '0:v', '-map', '[a]', '-t', f'{dur:.3f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M',
    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)
for fi in range(nf):
    raw = dec.stdout.read(W * H * 3)
    if len(raw) < W * H * 3: break
    t = fi / FPS
    fr = apply_zoom(Image.frombytes('RGB', (W, H), raw), zoom_at(t)).convert('RGBA'); overlay(fr, t)
    enc.stdin.write(fr.convert('RGB').tobytes())
    if fi % 150 == 0: print(f'{fi}/{nf}', flush=True)
enc.stdin.close(); enc.wait(); dec.wait()
print('done', args.out, f'{dur:.1f}s', len(chunks), 'subtitle chunks')
