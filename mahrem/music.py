"""Soft, warm piano + pad loop (synthesised, royalty-free) -> tmp/music.wav.  usage: python3 music.py <seconds>"""
import numpy as np, wave, sys
SR = 44100; DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 52
beat = 60 / 74
f = lambda n: 440 * 2 ** ((n - 69) / 12)
def piano(freq, dur, vel):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 2.0) * (1 - np.exp(-t * 250))
    return sum(a * np.sin(2 * np.pi * freq * k * t * (1 + .0003 * k)) for k, a in [(1, 1), (2, .4), (3, .15), (4, .06)]) * env * vel
def pad(freqs, dur, vel):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.2)
    s = sum(np.sin(2 * np.pi * fr * t) + .5 * np.sin(2 * np.pi * fr * 1.003 * t) + .3 * np.sin(2 * np.pi * fr * 2 * t) for fr in freqs)
    return s * env * vel
out = np.zeros(int(SR * (DUR + 6)))
def add(st, sig):
    i = int(st * SR); out[i:i + len(sig)] += sig[:max(0, len(out) - i)]
# Fmaj7 - C/E - Dm7 - Bbmaj7   (dreamy, warm)
prog = [(53, [65, 69, 72, 76]), (52, [64, 67, 72, 76]), (50, [62, 65, 69, 72]), (46, [62, 65, 69, 70])]
mel = [81, 79, 76, 79, 77, 76, 72, 74, 76, 74, 72, 69, 70, 72, 74, 77]
bar = 4 * beat; t = 0; m = 0; b = 0
while t < DUR + 2:
    root, ch = prog[b % 4]
    add(t, piano(f(root - 12), bar * 1.3, .30)); add(t, pad([f(x - 12) for x in ch[:3]], bar + 1.0, .035))
    for i in range(8):
        add(t + i * beat / 2, piano(f(ch[[0, 1, 2, 3, 2, 1, 2, 3][i]]), beat * 1.8, .085 + .02 * (i % 2 == 0)))
    if b >= 2:
        for k in range(2):
            add(t + k * 2 * beat + beat * .5, piano(f(mel[m % len(mel)]), beat * 3, .11)); m += 1
    t += bar; b += 1
out = out[:int(SR * DUR)]
rev = out.copy()
for d, g in [(.029, .5), (.043, .45), (.067, .38), (.109, .3), (.163, .24), (.239, .18), (.331, .12)]:
    n = int(d * SR); rev[n:] += out[:-n] * g
out = rev; fi, fo = int(SR * 1.0), int(SR * 3.0)
out[:fi] *= np.linspace(0, 1, fi); out[-fo:] *= np.linspace(1, 0, fo)
out = out / np.abs(out).max() * .8
L = out; R = np.roll(out, int(SR * .012))
d = (np.stack([L, R], 1) * 32767).astype(np.int16)
w = wave.open('tmp/music.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
print('music ok', DUR)
