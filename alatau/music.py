"""Synthesised steppe-style backing (no samples): plucked dombyra-like strums (Karplus-Strong),
low drone, soft frame-drum, and a deep 'boom' on the hook. -> out/music.wav"""
import numpy as np, wave, sys
SR = 44100; DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 64
rng = np.random.default_rng(1)
def f(n): return 440 * 2 ** ((n - 69) / 12)
def pluck(freq, dur, vel=.3, bright=.5):
    N = int(SR / freq); buf = rng.uniform(-1, 1, N) * vel; n = int(SR * dur); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]; buf[i % N] = .996 * (bright * buf[i % N] + (1 - bright) * .5 * (buf[i % N] + buf[(i + 1) % N]))
    return out
out = np.zeros(int(SR * (DUR + 3)))
def add(st, sig, g=1):
    i = int(st * SR); j = min(len(out), i + len(sig)); out[i:j] += sig[:j - i] * g
cache = {}
def P(n, d=.7, v=.3):
    k = (n, d, v)
    if k not in cache: cache[k] = pluck(f(n), d, v)
    return cache[k]
# D minor pentatonic, 6/8 galloping strum (dombyra style)
BPM = 100; e = 60 / BPM / 2
bars = [(50, 57), (50, 57), (48, 55), (45, 52)]
melody = [62, 65, 67, 69, 67, 65, 62, 60, 62, 65, 69, 72, 69, 67, 65, 62]
t = 2.2; b = 0; m = 0
while t < DUR - 1:
    lo, hi = bars[b % 4]
    for k, acc in enumerate([1, .5, .7, 1, .5, .7]):
        add(t + k * e, P(lo, .5, .22 * acc)); add(t + k * e + .012, P(hi, .5, .18 * acc))
    if b >= 2 and b % 2 == 0:
        for k in range(3): add(t + k * 2 * e, P(melody[m % 16] + 12, 1.0, .16)); m += 1
    # frame drum
    for k in (0, 3):
        n = int(.25 * SR); tt = np.arange(n) / SR
        add(t + k * e, np.sin(2 * np.pi * (70 * np.exp(-tt * 9) + 45) * tt) * np.exp(-tt * 12) * (.5 if k == 0 else .3))
    t += 6 * e; b += 1
# drone
tt = np.arange(len(out)) / SR
out += (np.sin(2 * np.pi * f(38) * tt) * .05 + np.sin(2 * np.pi * f(45) * tt) * .03) * (1 + .3 * np.sin(tt * .7))
# hook boom at 0.15s
n = int(2.2 * SR); x = np.arange(n) / SR
boom = np.sin(2 * np.pi * (35 + 60 * np.exp(-x * 6)) * x) * np.exp(-x * 2.2) * 1.4 + rng.normal(0, 1, n) * np.exp(-x * 14) * .25
add(.12, boom)
out = out[:int(SR * DUR)]
rev = out.copy()
for d, g in [(.043, .35), (.071, .28), (.113, .2), (.19, .14)]:
    k = int(d * SR); rev[k:] += out[:-k] * g
out = rev; fo = int(SR * 2.5); out[-fo:] *= np.linspace(1, 0, fo)
out = out / np.abs(out).max() * .8
d = (np.stack([out, out], 1) * 32767).astype(np.int16)
w = wave.open('out/music.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
print('music ok')
