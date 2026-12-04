"""Measure a reference narrator's voice (pitch + average spectrum) -> alatau/voice_profile.json.
Input: an isolated vocal track (e.g. Demucs 'vocals.wav'). Only statistics are stored, not audio."""
import sys, json, numpy as np, librosa
y, sr = librosa.load(sys.argv[1], sr=24000)
f0, v, _ = librosa.pyin(y, fmin=60, fmax=300, sr=sr, frame_length=2048)
lf = np.log(f0[v])
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2
e = S.sum(0); S = S[:, e > np.percentile(e, 40)]          # voiced/loud frames only
ltas = 10 * np.log10(S.mean(1) + 1e-12)
json.dump({'sr': sr, 'logf0_mean': float(np.median(lf)), 'logf0_std': float(lf.std()),
           'ltas': [round(float(x), 2) for x in ltas]}, open('alatau/voice_profile.json', 'w'))
print('median f0', np.exp(np.median(lf)), 'std', lf.std())
