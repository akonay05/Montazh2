"""Kazakh soft female voiceover (edge-tts kk-KZ-AigulNeural), per-line, with word timings -> voice.wav + words.json"""
import asyncio, json, subprocess, os, ssl, edge_tts, edge_tts.communicate as _c
if os.path.exists('/root/.ccr/ca-bundle.crt'): _c.SSL_CTX = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
LINES = json.load(open('script.json', encoding='utf-8'))
VOICE, RATE, PITCH = 'kk-KZ-AigulNeural', '-3%', '-2Hz'
async def one(i, spoken):
    c = edge_tts.Communicate(spoken, VOICE, rate=RATE, pitch=PITCH, boundary='WordBoundary', proxy=os.environ.get('HTTPS_PROXY'))
    audio, words = b'', []
    async for ch in c.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary': words.append((ch['offset'] / 1e7, (ch['offset'] + ch['duration']) / 1e7, ch['text']))
    open(f'tmp/l{i}.mp3', 'wb').write(audio); return words
async def main():
    import os; os.makedirs('tmp', exist_ok=True)
    t, out, parts = 0.6, [], []
    for i, L in enumerate(LINES):
        w = await one(i, L['say'])
        d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'tmp/l{i}.mp3']))
        out.append(dict(i=i, start=t, dur=d, words=[(t + a, t + b, x) for a, b, x in w], **L))
        parts.append((f'tmp/l{i}.mp3', t)); t += d + L.get('pause', .35)
    json.dump(dict(total=t, lines=out), open('words.json', 'w'), ensure_ascii=False, indent=1)
    inp, flt = [], []
    for k, (p, st) in enumerate(parts):
        inp += ['-i', p]; flt.append(f'[{k}]adelay={int(st*1000)}|{int(st*1000)}[a{k}]')
    flt.append(''.join(f'[a{k}]' for k in range(len(parts))) + f'amix=inputs={len(parts)}:normalize=0,apad,atrim=0:{t+0.3:.2f}[o]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', ';'.join(flt), '-map', '[o]', '-ac', '2', '-ar', '44100', 'voice.wav'], check=True)
    print('voice total', round(t, 2))
asyncio.run(main())
