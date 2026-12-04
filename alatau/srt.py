"""timing.js -> out/alatau_subtitles.srt (one card = one subtitle line)"""
import json, re
src = open('alatau/timing.js', encoding='utf-8').read()
cards = json.loads(re.search(r'const CARDS = (.*?);\n', src).group(1))
ts = lambda x: f"{int(x // 3600):02}:{int(x % 3600 // 60):02}:{int(x % 60):02},{int(x * 1000 % 1000):03}"
with open('out/alatau_subtitles.srt', 'w', encoding='utf-8') as f:
    for i, c in enumerate(cards, 1):
        f.write(f"{i}\n{ts(max(0, c['start'] - .08))} --> {ts(c['end'] - .1)}\n{' '.join(w['w'] for w in c['words']).replace(' —', ' —')}\n\n")
print(len(cards), 'cards')
