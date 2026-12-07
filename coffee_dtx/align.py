"""Мәтін (data/text.txt) сөздерін Whisper уақыттарымен сәйкестендіру -> timing.js
Әр сөз: [start, end, word, sentence_index]"""
import json, re, difflib, os
D = os.path.dirname(os.path.abspath(__file__))
ww = json.load(open(f'{D}/data/whisper_words.json'))
lines = [l.split() for l in open(f'{D}/data/text.txt', encoding='utf-8').read().strip().split('\n')]
toks = [(w, si) for si, l in enumerate(lines) for w in l if w != '—']
dash_after = set()
k = -1
for l in lines:
    for w in l:
        if w == '—': dash_after.add(k)
        else: k += 1
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
wc, wt = [], []
for s, e, w in ww:
    w = norm(w)
    for i, c in enumerate(w):
        wc.append(c); wt.append((s + (e - s) * i / len(w), s + (e - s) * (i + 1) / len(w)))
oc, own = [], []
for k, (w, _) in enumerate(toks):
    for c in norm(w): oc.append(c); own.append(k)
sm = difflib.SequenceMatcher(None, oc, wc, autojunk=False)
ct = [None] * len(oc)
for a, b, n in sm.get_matching_blocks():
    for i in range(n): ct[a + i] = wt[b + i]
# interpolate gaps
idx = [i for i, v in enumerate(ct) if v]
for i in range(len(ct)):
    if ct[i] is None:
        lo = max([j for j in idx if j < i], default=None); hi = min([j for j in idx if j > i], default=None)
        if lo is None: ct[i] = (ct[hi][0], ct[hi][0])
        elif hi is None: ct[i] = (ct[lo][1], ct[lo][1])
        else:
            f = (i - lo) / (hi - lo); t = ct[lo][1] + (ct[hi][0] - ct[lo][1]) * f; ct[i] = (t, t)
out = []
for k, (w, si) in enumerate(toks):
    cs = [ct[i] for i in range(len(oc)) if own[i] == k]
    out.append([round(cs[0][0], 2), round(cs[-1][1], 2), w + (' —' if k in dash_after else ''), si])
for i in range(len(out) - 1):  # no overlaps
    out[i][1] = min(out[i][1], out[i + 1][0])
open(f'{D}/timing.js', 'w', encoding='utf-8').write('window.WORDS = ' + json.dumps(out, ensure_ascii=False) + ';\n')
for o in out: print(o)
