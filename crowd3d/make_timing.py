"""Script words (data/text_crowd.txt) + aligned times (data/timings_crowd.json) -> crowd3d/timing.js (subtitle chunks)."""
import json, re
O = 0.3  # voice offset in the video, seconds
res = json.load(open('data/timings_crowd.json'))
lines = open('data/text_crowd.txt', encoding='utf-8').read().strip().split('\n')
norm = lambda s: re.sub(r'[^\w]', '', s.lower())
L = []
for li, line in enumerate(lines):
    tw = iter(res[li]); out = []
    for w in line.split():
        if not norm(w): out[-1][0] += ' ' + w; continue
        _, s, e = next(tw); out.append([w, round(s + O, 3), round(e + O, 3)])
    L.append(out)
split = {1: [5], 2: [3], 4: [3, 8, 11], 5: [2, 5], 6: [4], 7: [3, 6]}  # chunk breaks (word index)
accent = {'сатып', 'алғымыз', 'жетістікке', 'артта', 'шынымен', 'өзгелерге', 'бірдей', 'уақыты', 'уақытың', 'жолың', 'көпшілік'}
chunks = []
for li, ws in enumerate(L):
    br = [0] + split.get(li, []) + [len(ws)]
    for a, b in zip(br, br[1:]):
        chunks.append({'line': li, 'words': [{'w': w, 's': s, 'e': e, 'a': int(norm(w) in accent and li not in (0, 3))} for w, s, e in ws[a:b]]})
open('crowd3d/timing.js', 'w', encoding='utf-8').write('window.VOICE_OFFSET=%s;\nwindow.CHUNKS=%s;\n' % (O, json.dumps(chunks, ensure_ascii=False)))
for c in chunks: print(c['line'], c['words'][0]['s'], ' '.join(('*' if w['a'] else '') + w['w'] for w in c['words']))
