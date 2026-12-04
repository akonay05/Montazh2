"""Voiceover v2: Microsoft neural Kazakh male voice (edge-tts, kk-KZ-DauletNeural), sentence by sentence,
with light polishing (warmth EQ, gentle compression, small room). -> assets/voice_alatau.wav + alatau/sentences.json
Usage: python alatau/voice_edge.py [rate e.g. +6%] [pitch e.g. -3Hz]"""
import sys, os, re, json, asyncio, tempfile, subprocess, numpy as np, soundfile as sf, librosa, certifi
if os.path.exists('/root/.ccr/ca-bundle.crt'): certifi.where = lambda: '/root/.ccr/ca-bundle.crt'
import edge_tts
RATE = sys.argv[1] if len(sys.argv) > 1 else '-2%'; PITCH = sys.argv[2] if len(sys.argv) > 2 else '-3Hz'
SR = 24000; PAUSE = 0.42; LEAD = 0.35
lines = json.load(open('alatau/script.json'))
clean = lambda t: re.sub(r'\s+', ' ', re.sub(r'[*~|]', '', t)).strip()
tmp = tempfile.mkdtemp()
async def gen(i, text):
    p = f'{tmp}/{i}.mp3'; await edge_tts.Communicate(text, 'kk-KZ-DauletNeural', rate=RATE, pitch=PITCH).save(p); return p
async def all_(): return [await gen(i, clean(L['t'])) for i, L in enumerate(lines)]
files = asyncio.run(all_())
parts, sent, t = [np.zeros(int(LEAD * SR))], [], LEAD
for i, (L, f) in enumerate(zip(lines, files)):
    w, _ = librosa.load(f, sr=SR); w, _ = librosa.effects.trim(w, top_db=40)
    sent.append([round(t, 3), round(t + len(w) / SR, 3)])
    gap = PAUSE + (0.35 if i + 1 < len(lines) and lines[i + 1]['s'] != L['s'] else 0) + (0.35 if i == 0 else 0)
    parts += [w, np.zeros(int(gap * SR))]; t += len(w) / SR + gap
x = np.concatenate(parts)
raw = f'{tmp}/raw.wav'; sf.write(raw, x, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af',
  'highpass=f=70,equalizer=f=150:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.5:g=1.5,'
  'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,aecho=0.85:0.5:28|46:0.12|0.07,alimiter=limit=0.9',
  '-ar', str(SR), 'assets/voice_alatau.wav'], check=True)
json.dump(sent, open('alatau/sentences.json', 'w'))
print('dur', round(t, 2), 'rate', RATE, 'pitch', PITCH)
