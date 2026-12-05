"""Music bed + SFX for the Mahrem ad (no samples, pure synthesis) -> out/mahrem_music.wav, out/mahrem_sfx.wav"""
import numpy as np, wave
SR = 44100; DUR = 33.6; N = int(SR * DUR)
rng = np.random.default_rng(1)
def save(name, s):
    s = s / (np.abs(s).max() + 1e-9) * .85
    d = (np.stack([s, s], 1) * 32767).astype(np.int16)
    w = wave.open(name, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
def add(buf, t, sig, g=1.):
    i = int(t * SR); n = min(len(sig), len(buf) - i)
    if n > 0: buf[i:i + n] += sig[:n] * g
def fftfilt(sig, lo, hi):
    S = np.fft.rfft(sig); f = np.fft.rfftfreq(len(sig), 1 / SR); S[(f < lo) | (f > hi)] = 0; return np.fft.irfft(S, len(sig))
mf = lambda m: 440 * 2 ** ((m - 69) / 12)
# ---------------- music: warm lo-fi house, 100 BPM, F major ----------------
BPM = 100; b = 60 / BPM; bar = 4 * b
mus = np.zeros(N + SR * 4)
def kick():
    t = np.arange(int(SR * .35)) / SR; f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def hat():
    n = rng.standard_normal(int(SR * .05)); n = fftfilt(n, 7000, 16000); return n * np.exp(-np.arange(len(n)) / SR * 70) * .5
def clap():
    n = rng.standard_normal(int(SR * .2)); n = fftfilt(n, 900, 5000); return n * np.exp(-np.arange(len(n)) / SR * 22) * .6
def keys(m, dur, vel):
    t = np.arange(int(SR * dur)) / SR; fr = mf(m)
    s = sum(a * np.sin(2 * np.pi * fr * k * t) for k, a in [(1, 1), (2, .35), (3, .12), (4, .05)])
    return s * np.exp(-t * 1.4) * (1 - np.exp(-t * 200)) * (1 + .15 * np.sin(2 * np.pi * 4.5 * t)) * vel
def bass(m, dur):
    t = np.arange(int(SR * dur)) / SR; return np.sin(2 * np.pi * mf(m) * t) * np.minimum(1, t * 60) * np.exp(-t * 1.8) * .55
prog = [(41, [57, 60, 64, 65]), (40, [55, 59, 62, 64]), (38, [53, 57, 60, 64]), (36, [52, 55, 60, 62])]  # Fmaj7 Em7 Dm7 Cmaj9
K, H, CL = kick(), hat(), clap()
t = 0; i = 0
while t < DUR:
    root, ch = prog[i % 4]
    for n in ch: add(mus, t, keys(n, bar * 1.1, .16)); add(mus, t + 2.5 * b, keys(n + 12 * (n < 60), b * 1.2, .07))
    add(mus, t, bass(root, b * 1.6)); add(mus, t + 2.5 * b, bass(root, b * 1.2))
    for k in range(4):
        tt = t + k * b
        drums = not (6.4 < tt < 8.2)  # breakdown on "демалыс керек"
        if drums: add(mus, tt, K, .9)
        if drums and k % 2: add(mus, tt, CL, .35)
        if drums: add(mus, tt + b / 2, H, .35); add(mus, tt, H, .18)
    t += bar; i += 1
mus = mus[:N]
rev = mus.copy()
for d, g in [(.043, .35), (.071, .28), (.113, .2), (.19, .13)]:
    n = int(d * SR); rev[n:] += mus[:-n] * g
mus = rev
fade = np.ones(N); fade[:int(SR * .3)] = np.linspace(0, 1, int(SR * .3)); fo = int(SR * 2.2); fade[-fo:] = np.linspace(1, 0, fo)
save('out/mahrem_music.wav', mus * fade)
# ---------------- sfx ----------------
sfx = np.zeros(N + SR * 3)
def whoosh(dur=.6, up=True):
    n = int(SR * dur); out = np.zeros(n); hop = 512; win = np.hanning(1024)
    noise = rng.standard_normal(n + 1024)
    for s in range(0, n - 1024, hop):
        p = s / n; fc = 300 * (20 ** (p if up else 1 - p))
        seg = noise[s:s + 1024] * win; S = np.fft.rfft(seg); f = np.fft.rfftfreq(1024, 1 / SR)
        S *= np.exp(-((np.log(f + 1) - np.log(fc)) ** 2) / .5); out[s:s + 1024] += np.fft.irfft(S, 1024)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return out * env / (np.abs(out).max() + 1e-9)
def boom():
    t = np.arange(int(SR * 1.2)) / SR; f = 40 + 60 * np.exp(-t * 12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)
def tick():
    n = rng.standard_normal(int(SR * .02)); return fftfilt(n, 2000, 9000) * np.exp(-np.arange(len(n)) / SR * 300)
def pop():
    t = np.arange(int(SR * .09)) / SR; return np.sin(2 * np.pi * (500 + 900 * np.exp(-t * 60)) * t) * np.exp(-t * 45)
def ding():
    t = np.arange(int(SR * 2)) / SR
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(1568, 1, 2.5), (2349, .5, 3.5), (3136, .3, 5), (4186, .15, 7)])
def pour(dur=1.6):
    n = int(SR * dur); s = fftfilt(rng.standard_normal(n), 300, 3500)
    t = np.arange(n) / SR; bub = np.zeros(n)
    for _ in range(60):
        st = rng.uniform(0, dur - .05); tt = t[:int(SR * .04)]; fr = rng.uniform(500, 1400)
        add(bub, st, np.sin(2 * np.pi * fr * (1 + 8 * tt) * tt) * np.exp(-tt * 90), .5)
    env = np.minimum(1, t * 8) * np.minimum(1, (dur - t) * 3)
    return (s / np.abs(s).max() * .6 + bub) * env
# clock ticks slowing down 0 -> 2.3s
tt = 0.0
while tt < 2.3:
    add(sfx, tt, tick(), .35); tt += .07 + .25 * (tt / 2.3) ** 2
for at in (2.95, 15.8): add(sfx, at, whoosh(.55, True), .55)
add(sfx, 7.95, whoosh(.7, True), .5); add(sfx, 8.32, boom(), .8)
add(sfx, 22.43, whoosh(.5, False), .5); add(sfx, 26.98, whoosh(.45, True), .6)
for at in (3.24, 4.12, 5.1, 14.12, 14.92, 22.8, 23.55, 25.7, 10.02, 27.22, 28.2): add(sfx, at, pop(), .35)
add(sfx, 23.5, pour(1.7), .45)
add(sfx, 30.75, ding(), .35); add(sfx, 21.5, ding(), .15)
save('out/mahrem_sfx.wav', sfx[:N] * .9)
print('audio ok')
