"""Align cartoon phrases (scenes.js) to the voice -> cartoon/timing.js (per-word start times)."""
import json, re, difflib, sys
OFFSET = 1.3  # voice starts after the silent first line
words = json.load(open('data/whisper_words_short.json'))
src = open('cartoon/scenes.js', encoding='utf-8').read()
phr = re.findall(r"\{ s: \d+, t: '([^']*)'", src)
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
toks = [(pi, wi, re.sub(r'[*~]', '', w)) for pi, p in enumerate(phr) for wi, w in enumerate(p.split())]
SKIP_FIRST = 1  # phrase 0 not voiced
wc, wt = [], []
for s, e, w in words:
    w = norm(w)
    for i, c in enumerate(w): wc.append(c); wt.append(s + (e - s) * i / max(len(w), 1) + OFFSET)
oc, own = [], []
for k, (pi, wi, w) in enumerate(toks):
    if pi < SKIP_FIRST: continue
    for c in norm(w): oc.append(c); own.append(k)
ct = [None] * len(oc)
for a, b, n in difflib.SequenceMatcher(None, oc, wc, autojunk=False).get_matching_blocks():
    for i in range(n): ct[a + i] = wt[b + i]
kn = [i for i, v in enumerate(ct) if v is not None]
for i in range(len(ct)):
    if ct[i] is None:
        p = max([k for k in kn if k < i], default=None); q = min([k for k in kn if k > i], default=None)
        ct[i] = ct[q] if p is None else ct[p] + .05 if q is None else ct[p] + (ct[q] - ct[p]) * (i - p) / (q - p)
start = {}
for i, k in enumerate(own): start.setdefault(k, ct[i])
res = [[] for _ in phr]
for k, (pi, wi, w) in enumerate(toks):
    res[pi].append(round(start.get(k, 0.25 + wi * .25) - .05, 3))
for p in res:  # monotonic within phrase
    for i in range(1, len(p)): p[i] = max(p[i], p[i - 1] + .03)
total = words[-1][1] + OFFSET + 2.2
open('cartoon/timing.js', 'w').write(f'const VOICE = {{ offset: {OFFSET}, words: {json.dumps(res)}, total: {total:.2f} }};\n')
for p, r in zip(phr, res): print(f'{r[0]:6.2f}  {p[:50]}')
