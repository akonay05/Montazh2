"""Align script words (data/text.txt) to Whisper word timings -> data/timings.json"""
import json, re, difflib
words = json.load(open('data/whisper_words.json'))
text = open('data/text.txt', encoding='utf-8').read().split()
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
# whisper char stream with per-char time
wc, wt = [], []
for s, e, w in words:
    w = norm(w)
    for i, c in enumerate(w):
        wc.append(c); wt.append(s + (e - s) * (i + .5) / max(len(w), 1))
oc, owner = [], []
for k, w in enumerate(text):
    for c in norm(w):
        oc.append(c); owner.append(k)
sm = difflib.SequenceMatcher(None, oc, wc, autojunk=False)
ct = [None] * len(oc)
for a, b, n in sm.get_matching_blocks():
    for i in range(n): ct[a + i] = wt[b + i]
# fill gaps by interpolation
known = [i for i, t in enumerate(ct) if t is not None]
for i in range(len(ct)):
    if ct[i] is None:
        p = max([k for k in known if k < i], default=None); q = min([k for k in known if k > i], default=None)
        if p is None: ct[i] = ct[q]
        elif q is None: ct[i] = ct[p] + .05 * (i - p)
        else: ct[i] = ct[p] + (ct[q] - ct[p]) * (i - p) / (q - p)
res = []
for k, w in enumerate(text):
    ts = [ct[i] for i in range(len(oc)) if owner[i] == k]
    if not ts: ts = [res[-1]['end']] if res else [0]
    res.append({'w': w, 'start': round(min(ts) - .06, 3), 'end': round(max(ts) + .06, 3)})
for i in range(1, len(res)):  # monotonic
    res[i]['start'] = max(res[i]['start'], res[i-1]['start'] + .02)
json.dump(res, open('data/timings.json', 'w'), ensure_ascii=False, indent=0)
print(len(res), 'words;', ' '.join(f"{r['w']}@{r['start']:.1f}" for r in res[::12]))
