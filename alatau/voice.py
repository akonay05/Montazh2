"""Kazakh TTS (facebook/mms-tts-kaz) -> shaped toward the reference narrator (voice_profile.json):
pitch level & intonation range (WORLD vocoder), slight formant brightening, long-term spectrum EQ.
Output: assets/voice_alatau.wav + alatau/sentences.json (sentence start/end times)."""
import json, re, numpy as np, torch, soundfile as sf, pyworld as pw, librosa, scipy.signal as ss
from transformers import VitsModel, AutoTokenizer
SR = 24000; RATE = 1.18; FORMANT = 1.07; PAUSE = 0.32; LEAD = 0.35
prof = json.load(open('alatau/voice_profile.json'))
lines = json.load(open('alatau/script.json'))
tok = AutoTokenizer.from_pretrained('facebook/mms-tts-kaz'); m = VitsModel.from_pretrained('facebook/mms-tts-kaz')
m.speaking_rate = RATE; m.noise_scale = .72
clean = lambda t: re.sub(r'\s+', ' ', re.sub(r'[*~|«»]', '', t)).strip()
def tts(text, seed):
    torch.manual_seed(seed)
    with torch.no_grad(): w = m(**tok(text, return_tensors='pt')).waveform[0].numpy()
    w = librosa.resample(w, orig_sr=m.config.sampling_rate, target_sr=SR)
    w, _ = librosa.effects.trim(w, top_db=35); return w.astype(np.float64)
parts, sent, t = [np.zeros(int(LEAD * SR))], [], LEAD
for i, L in enumerate(lines):
    w = tts(clean(L['t']), 7 + i)
    sent.append([round(t, 3), round(t + len(w) / SR, 3)])
    gap = PAUSE + (0.25 if i + 1 < len(lines) and lines[i + 1]['s'] != L['s'] else 0) + (0.35 if i == 0 else 0)
    parts += [w, np.zeros(int(gap * SR))]; t += len(w) / SR + gap
x = np.concatenate(parts)
# --- WORLD: pitch level/range + formant shift
f0, tp = pw.harvest(x, SR, f0_floor=60, f0_ceil=400, frame_period=5)
sp = pw.cheaptrick(x, f0, tp, SR); ap = pw.d4c(x, f0, tp, SR)
v = f0 > 0; lf = np.log(f0[v]); mu, sd = np.median(lf), lf.std()
k = min(prof['logf0_std'] / max(sd, 1e-3), 1.8)
f0n = f0.copy(); f0n[v] = np.exp(prof['logf0_mean'] - 0.14 + (lf - mu) * k)
fb = np.arange(sp.shape[1]); src = fb / FORMANT
sp = np.stack([np.interp(src, fb, r) for r in sp]); ap = np.stack([np.interp(src, fb, r) for r in ap])
y = pw.synthesize(f0n, sp, ap, SR, frame_period=5)
# --- long-term average spectrum EQ toward reference
def ltas(z):
    S = np.abs(librosa.stft(z, n_fft=2048, hop_length=512)) ** 2; e = S.sum(0)
    return 10 * np.log10(S[:, e > np.percentile(e, 40)].mean(1) + 1e-12)
d = np.array(prof['ltas']) - ltas(y); d -= np.median(d[20:300])
d = np.clip(ss.savgol_filter(d, 61, 2), -9, 9) * 0.8
Y = librosa.stft(y, n_fft=2048, hop_length=512); y = librosa.istft(Y * (10 ** (d / 20))[:, None], hop_length=512, length=len(y))
# light compression + normalise
y = np.tanh(y / np.abs(y).max() * 1.6) ; y = y / np.abs(y).max() * 0.89
sf.write('assets/voice_alatau.wav', y.astype(np.float32), SR)
json.dump(sent, open('alatau/sentences.json', 'w'))
print('dur', len(y) / SR, 'pitch x', np.exp(prof['logf0_mean'] - mu), 'range x', k)
