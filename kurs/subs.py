"""Курсқа арналған субтитр құралы: 9 дайын стиль, видеоға «күйдіру» (burn-in), превью.

Мысалдар:
  python3 kurs/subs.py --list                                   # стильдер тізімі
  python3 kurs/subs.py --preview                                # kurs/preview/styles.png + kurs/styles.ass (барлық стиль)
  python3 kurs/subs.py --srt out/subtitles.srt --style Classic --video out/video.mp4 --out out/classic.mp4
  python3 kurs/subs.py --words data/timings.json --style Reels --mode highlight --video in.mp4 --out out.mp4
  python3 kurs/subs.py --words data/timings.json --style Karaoke --mode karaoke --ass-only --out out/karaoke.ass

Режимдер (--mode):
  line       — жолмен шығады (SRT немесе words JSON-нан)          [әдепкі]
  highlight  — жол тұрады, айтылып жатқан сөз түспен боялады        (words JSON керек)
  karaoke    — сөз ішінен солдан оңға қарай боялады                 (words JSON керек)
  pop        — бір-бір сөзден, секіріп шығады                       (words JSON керек)
words JSON форматы: [{"w": "сөз", "start": 0.12, "end": 0.55}, ...]  (Whisper word timestamps)
"""
import argparse, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
W, H = 1080, 1920

# ASS түстері: &HAABBGGRR (AA=мөлдірлік, 00 = толық көрінеді)
WHITE, BLACK, YELLOW = '&H00FFFFFF', '&H00000000', '&H005CD6FF'
ROSE, PINK, GREEN = '&H008C96FF', '&H00952DFF', '&H0014FF39'

# name: (font, size, primary, secondary, outline, back, borderstyle, outline_w, shadow, align, marginV,
#        highlight_colour, prefix_tags, upper, max_words)
STYLES = {
 'Classic':  ('Montserrat SemiBold', 84, WHITE, WHITE, BLACK, '&H80000000', 1, 4, 2, 2, 380, YELLOW, '', False, 5),
 'Reels':    ('Montserrat Black', 118, WHITE, WHITE, BLACK, '&H00000000', 1, 8, 0, 2, 720, YELLOW, '', True, 3),
 'Karaoke':  ('Montserrat ExtraBold', 96, YELLOW, WHITE, BLACK, '&H80000000', 1, 5, 2, 2, 420, YELLOW, '', False, 4),
 'Emotional':('Bad Script', 120, WHITE, WHITE, '&H50000000', '&H00000000', 1, 3, 0, 2, 420, YELLOW, r'{\blur8}', False, 4),
 'Plate':    ('Montserrat SemiBold', 72, BLACK, BLACK, WHITE, '&H00000000', 3, 18, 0, 2, 380, '&H00D06A1E', '', False, 5),
 'News':     ('Montserrat ExtraBold', 76, BLACK, BLACK, '&H0000D2FF', '&H00000000', 3, 18, 0, 2, 380, '&H001E1ED2', '', True, 4),
 'Cinema':   ('Montserrat SemiBold', 60, WHITE, WHITE, BLACK, '&H90000000', 1, 0, 2, 2, 240, YELLOW, r'{\blur1}', False, 7),
 'Neon':     ('Montserrat ExtraBold', 104, WHITE, WHITE, PINK, '&H00000000', 1, 5, 0, 2, 640, '&H00FFFF00', r'{\blur5}', True, 3),
 'Hook':     ('Montserrat Black', 124, WHITE, WHITE, BLACK, '&H80000000', 1, 8, 3, 8, 260, YELLOW, '', True, 4),
}
DESC = {
 'Classic':   'Әмбебап: ақ мәтін, қара контур. Сұхбат, блог, туториал.',
 'Reels':     'Вирусты Reels/TikTok: ірі, БАС ӘРІП, 2-3 сөз, белсенді сөз сары.',
 'Karaoke':   'Сөз айтылған сайын сарыға боялады. Ән, өлең, мотивация.',
 'Emotional': 'Қолжазба шрифт, жұмсақ көлеңке. Ана, отбасы, естелік, эмоциялық видео.',
 'Plate':     'Ақ плашка ішінде қара мәтін. Сарапшы, кеңес, подкаст.',
 'News':      'Сары плашка, БАС ӘРІП. Жаңалық, факт, «білдің бе?» форматы.',
 'Cinema':    'Кішкентай, төмен, контурсыз. Фильм, влог, эстетикалық видео.',
 'Neon':      'Қызғылт неон жарқырау. Түнгі, музыка, тренд видео.',
 'Hook':      'Жоғарғы бөліктегі алғашқы 3 секундтық ілмек (хук) тақырыбы.',
}

def ass_header(names):
    out = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}',
           'WrapStyle: 0', 'ScaledBorderAndShadow: yes', '', '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, '
           'Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, '
           'Alignment, MarginL, MarginR, MarginV, Encoding']
    for n in names:
        f, sz, pc, sc, oc, bc, bs, ow, sh, al, mv = STYLES[n][:11]
        out.append(f'Style: {n},{f},{sz},{pc},{sc},{oc},{bc},0,0,0,0,100,100,0,0,{bs},{ow},{sh},{al},90,90,{mv},1')
    out += ['', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    return out

def ts(t):
    t = max(t, 0); cs = int(round(t * 100))
    return f'{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}'

def ev(st, a, b, style, text):
    return f'Dialogue: 0,{ts(a)},{ts(b)},{style},,0,0,0,,{text}'

def parse_srt(path):
    blocks = re.split(r'\n\s*\n', open(path, encoding='utf-8-sig').read().strip())
    res = []
    for b in blocks:
        lines = b.strip().splitlines()
        m = next((re.match(r'(\S+)\s*-->\s*(\S+)', l) for l in lines if '-->' in l), None)
        if not m: continue
        sec = lambda s: (lambda h, mi, x: int(h) * 3600 + int(mi) * 60 + float(x.replace(',', '.')))(*s.split(':'))
        txt = ' '.join(l for l in lines[lines.index(m.group(0)) + 1:] if l.strip()) if m.group(0) in lines else ' '.join(lines[2:])
        res.append((sec(m.group(1)), sec(m.group(2)), txt))
    return res

norm = lambda s: re.sub(r'[^\w]', '', s.lower())

def chunk_words(words, max_words):
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r'[.?!…:;»]$', w['w']) or (w['w'].endswith(',') and len(cur) >= 2) or len(cur) >= max_words:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    return chunks

def build(args):
    name = args.style
    st = STYLES[name]; hl, prefix, upper, maxw = st[11], st[12], st[13] if not args.no_upper else False, args.max_words or st[14]
    emph = {norm(x) for x in (args.emph or '').split(',') if x.strip()}
    U = (lambda s: s.upper()) if upper else (lambda s: s)
    col = lambda w, c: '{\\c' + c.replace('&H00', '&H') + '}' + w + '{\\r}' + prefix
    paint = lambda w: col(U(w['w'] if isinstance(w, dict) else w), (ROSE if args.mode == 'highlight' and hl == YELLOW else hl)) \
        if norm(w['w'] if isinstance(w, dict) else w) in emph else U(w['w'] if isinstance(w, dict) else w)
    lines = ass_header([name])
    fade = r'{\fad(80,60)}' if args.mode == 'line' else ''
    if args.words:
        words = [w for w in json.load(open(args.words, encoding='utf-8')) if w['w'].strip()]
        chunks = chunk_words(words, maxw)
        for i, c in enumerate(chunks):
            a = max(c[0]['start'], 0); nxt = chunks[i + 1][0]['start'] if i + 1 < len(chunks) else c[-1]['end'] + 0.8
            b = min(nxt, c[-1]['end'] + 0.7)
            if args.mode == 'line':
                lines.append(ev(0, a, b, name, prefix + fade + ' '.join(paint(w) for w in c)))
            elif args.mode == 'karaoke':
                parts = []
                for j, w in enumerate(c):
                    nx = c[j + 1]['start'] if j + 1 < len(c) else w['end']
                    parts.append('{\\kf%d}' % max(1, round((max(nx, w['end']) - max(w['start'], a)) * 100)) + U(w['w']))
                kc = '{\\1c' + hl.replace('&H00', '&H') + '\\2c' + st[2].replace('&H00', '&H') + '}'
                lines.append(ev(0, a, b, name, prefix + kc + ' '.join(parts)))
            elif args.mode == 'highlight':
                for j, w in enumerate(c):
                    wa = a if j == 0 else max(w['start'], a); wb = c[j + 1]['start'] if j + 1 < len(c) else b
                    txt = ' '.join(('{\\c' + hl.replace('&H00', '&H') + '\\fscx108\\fscy108}' + U(x['w']) + '{\\r}' + prefix)
                                   if k == j else paint(x) for k, x in enumerate(c))
                    lines.append(ev(0, wa, max(wb, wa + 0.05), name, prefix + txt))
            elif args.mode == 'pop':
                for j, w in enumerate(c):
                    wa = max(w['start'], 0); wb = c[j + 1]['start'] if j + 1 < len(c) else b
                    pop = r'{\fscx70\fscy70\t(0,90,\fscx112\fscy112)\t(90,160,\fscx100\fscy100)}'
                    lines.append(ev(0, wa, max(wb, wa + 0.1), name, prefix + pop + paint(w)))
    else:
        if args.mode != 'line': sys.exit('highlight/karaoke/pop режимі үшін --words (сөз уақыттары бар JSON) керек')
        for a, b, t in parse_srt(args.srt):
            lines.append(ev(0, a, b, name, prefix + fade + ' '.join(paint(x) for x in t.split())))
    return '\n'.join(lines) + '\n'

def burn(ass_path, video, out):
    esc = lambda p: p.replace('\\', '/').replace(':', r'\:').replace("'", r"\'")
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', video, '-vf', f"ass='{esc(ass_path)}':fontsdir='{esc(FONTS)}'",
           '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'copy', out]
    subprocess.run(cmd, check=True)

SAMPLE = [('Бәрі сәбиге қуанды...', 0.0, 0.9), ('ал', 0.9, 1.1), ('ана', 1.1, 1.5), ('ше?', 1.5, 2.6)]

def preview():
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(os.path.join(HERE, 'preview'), exist_ok=True)
    tmp = os.path.join(HERE, 'preview', '_tmp.ass'); tiles = []
    for n in STYLES:
        st = STYLES[n]; U = (lambda s: s.upper()) if st[13] else (lambda s: s)
        c = lambda w: '{\\c' + st[11].replace('&H00', '&H') + '}' + U(w) + '{\\r}' + st[12]
        if n == 'Karaoke': txt = r'{\kf0}Анаға {\kf0}қамқор {\kf500}бол!'
        elif n == 'Hook':  txt = U('Бәрі сәбиге қуанды...') + r'\N' + c('ал ана ше?')
        elif st[14] <= 3:  txt = U('Ал сен') + ' ' + c('ше?..')
        else:              txt = U('Ал сен') + ' ' + c('ше?..') + ' ' + U('Сен мықтысың')
        open(tmp, 'w', encoding='utf-8').write('\n'.join(ass_header([n]) + [ev(0, 0, 5, n, st[12] + txt)]) + '\n')
        png = os.path.join(HERE, 'preview', f'{n}.png')
        bg = 'gradients=s=1080x1920:c0=0x1b2a4a:c1=0xc77b4a:x0=0:y0=0:x1=1080:y1=1920:d=1'
        esc = lambda p: p.replace(':', r'\:')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', bg, '-vf',
                        f"ass='{esc(tmp)}':fontsdir='{esc(FONTS)}'", '-frames:v', '1', '-update', '1', png], check=True)
        tiles.append((n, Image.open(png).convert('RGB')))
    os.remove(tmp)
    tw, th = 360, 640; grid = Image.new('RGB', (tw * 3 + 40, (th + 60) * 3 + 20), (18, 20, 28))
    d = ImageDraw.Draw(grid); f = ImageFont.truetype(os.path.join(FONTS, 'Montserrat-ExtraBold.ttf'), 30)
    for i, (n, im) in enumerate(tiles):
        x, y = 10 + (i % 3) * (tw + 10), 10 + (i // 3) * (th + 60)
        grid.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 50)); d.text((x + 6, y + 8), f'{i + 1}. {n}', font=f, fill=(255, 214, 92))
    out = os.path.join(HERE, 'preview', 'styles.png'); grid.save(out); print(out)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Курс субтитр стильдері')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--preview', action='store_true')
    ap.add_argument('--style', default='Classic', choices=list(STYLES))
    ap.add_argument('--mode', default='line', choices=['line', 'highlight', 'karaoke', 'pop'])
    ap.add_argument('--srt'); ap.add_argument('--words'); ap.add_argument('--video'); ap.add_argument('--out')
    ap.add_argument('--emph', help='бөлектелетін сөздер, үтірмен: "ана,мейірім"')
    ap.add_argument('--max-words', type=int); ap.add_argument('--no-upper', action='store_true')
    ap.add_argument('--ass-only', action='store_true', help='тек .ass файлын жазу (CapCut/Aegisub/Premiere үшін)')
    a = ap.parse_args()
    if a.list:
        for i, n in enumerate(STYLES, 1): print(f'{i}. {n:10} {DESC[n]}')
        sys.exit()
    if a.preview:
        preview()
        open(os.path.join(HERE, 'styles.ass'), 'w', encoding='utf-8').write('\n'.join(ass_header(list(STYLES))) + '\n')
        sys.exit()
    if not (a.srt or a.words): ap.error('--srt немесе --words беріңіз')
    if not a.out: ap.error('--out беріңіз')
    ass = build(a)
    ass_path = a.out if a.ass_only else os.path.splitext(a.out)[0] + '.ass'
    open(ass_path, 'w', encoding='utf-8').write(ass)
    if a.ass_only: print(ass_path); sys.exit()
    if not a.video: ap.error('--video беріңіз (немесе --ass-only)')
    burn(ass_path, a.video, a.out); print(a.out)
