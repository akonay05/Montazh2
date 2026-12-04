"""script.json + sentences.json + whisper words -> alatau/timing.js (subtitle cards with per-word times)"""
import json, re, difflib
lines = json.load(open('alatau/script.json')); sents = json.load(open('alatau/sentences.json'))
ww = json.load(open('data/whisper_words_alatau.json'))
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
cards = []
for L, (s0, s1) in zip(lines, sents):
    chunks = [c.split() for c in L['t'].split('|')]
    toks = [w for c in chunks for w in c]
    # proportional fallback by characters
    lens = [max(len(norm(w)), 1) for w in toks]; tot = sum(lens); acc = 0; prop = []
    for n in lens: prop.append(s0 + (s1 - s0) * acc / tot); acc += n
    wc, wt = [], []
    for a, b, w in ww:
        if a < s0 - .25 or a > s1 + .1: continue
        w = norm(w)
        for i, c in enumerate(w): wc.append(c); wt.append(a + (b - a) * i / max(len(w), 1))
    oc, own = [], []
    for k, w in enumerate(toks):
        for c in norm(w): oc.append(c); own.append(k)
    first = {}
    for a, b, n in difflib.SequenceMatcher(None, oc, wc, autojunk=False).get_matching_blocks():
        for i in range(n): first.setdefault(own[a + i], wt[b + i] - (a + i - own.index(own[a + i])) * 0.06)
    times = []
    for k in range(len(toks)):
        t = first.get(k, prop[k])
        if abs(t - prop[k]) > 0.9: t = prop[k]           # reject bad matches
        times.append(max(s0 - .05, t - .04))
    for i in range(1, len(times)): times[i] = max(times[i], times[i - 1] + .08)
    k = 0
    for c in chunks:
        ws = []
        for w in c:
            cls = 'em' if '*' in w else 'em2' if '~' in w else ''
            ws.append({'w': re.sub(r'[*~]', '', w), 'c': cls, 't': round(times[k], 3)}); k += 1
        cards.append({'s': L['s'], 'words': ws, 'start': ws[0]['t']})
for i, c in enumerate(cards):
    c['end'] = cards[i + 1]['start'] if i + 1 < len(cards) else sents[-1][1] + 2.6
TOTAL = round(sents[-1][1] + 2.8, 2)
open('alatau/timing.js', 'w', encoding='utf-8').write(
    f'const CARDS = {json.dumps(cards, ensure_ascii=False)};\nconst SENTS = {json.dumps(sents)};\nconst TOTAL = {TOTAL};\n')
for c in cards: print(f"{c['start']:6.2f} s{c['s']} " + ' '.join(f"{w['w']}@{w['t']:.1f}" for w in c['words']))
