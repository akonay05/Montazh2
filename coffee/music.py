"""Upbeat modern pop/house track + SFX, synthesised (no samples, no copyright).
python3 coffee/music.py DUR OUT.wav SFX.json  -> music bed and an SFX track (whoosh/pop/ding)"""
import numpy as np, wave, sys, json
SR = 44100
DUR = float(sys.argv[1]); OUT = sys.argv[2]; SFX = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else []
BPM = 122; B = 60 / BPM
rng = np.random.default_rng(7)
N = int(SR * (DUR + 2)); mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))
def f(n): return 440 * 2 ** ((n - 69) / 12)
def put(buf, t, sig, pan=0.0, g=1.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[:N - i]
    buf[i:i + len(sig), 0] += sig * g * (1 - pan) ** .5
    buf[i:i + len(sig), 1] += sig * g * (1 + pan) ** .5
def tt(d): return np.arange(int(SR * d)) / SR
def kick():
    t = tt(.35); ph = 2 * np.pi * np.cumsum(45 + 110 * np.exp(-t * 28)) / SR
    return np.sin(ph) * np.exp(-t * 7) * 1.0
def clap():
    t = tt(.25); n = rng.standard_normal(len(t))
    env = np.exp(-t * 22) + .5 * np.exp(-((t - .012) * 300) ** 2)
    n = np.convolve(n, [1, -.6], 'same'); return n * env * .35
def hat(open_=False):
    t = tt(.18 if open_ else .05); n = rng.standard_normal(len(t)); n = np.diff(n, prepend=0)
    return n * np.exp(-t * (14 if open_ else 70)) * .12
def saw(freq, d):
    t = tt(d); s = sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 12)); return s
def pluck(n, d=.35, v=.12):
    t = tt(d); s = saw(f(n), d) * .5 + np.sin(2 * np.pi * f(n) * 2 * t) * .3
    return s * np.exp(-t * 9) * (1 - np.exp(-t * 400)) * v
def bass(n, d):
    t = tt(d); s = np.sin(2 * np.pi * f(n) * t) + .35 * np.sin(2 * np.pi * f(n) * 2 * t) + .15 * np.sign(np.sin(2 * np.pi * f(n) * t))
    env = np.minimum(1, t * 200) * np.minimum(1, (d - t) * 60); return s * env * .28
def pad(ns, d):
    t = tt(d); s = sum(saw(f(n) * (1 + dt), d) for n in ns for dt in (-.003, .003)) / 8
    env = np.minimum(1, t * 3) * np.minimum(1, (d - t) * 4); return s * env * .06
# C - G - Am - F (bright, positive)
prog = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]
hook = [72, 74, 76, 79, 76, 74, 72, 74]
bar = 4 * B; t = 0.0; bi = 0
while t < DUR + 1:
    root, ch = prog[bi % 4]
    put(mus, t, pad(ch, bar), 0, 1)
    for k in range(4):
        put(mus, t + k * B, kick(), 0, .9)
        if k % 2 == 1: put(mus, t + k * B, clap(), 0, 1)
        put(mus, t + k * B + B / 2, hat(True), .3, 1)
        for h in range(4): put(mus, t + k * B + h * B / 4, hat(), -.3, .8)
        put(mus, t + k * B + B / 2, bass(root - 12 + 12, B / 2 * .9), 0, 1)
        put(mus, t + k * B, bass(root - 12, B / 2 * .9), 0, .8)
    for e in range(8):  # pluck arp in 8ths
        put(mus, t + e * B / 2, pluck(ch[[0, 2, 1, 3, 2, 1, 3, 2][e]] + 12), [-.5, .5][e % 2], 1)
    if bi >= 2:
        for e in range(8):
            if e in (0, 2, 3, 5, 6): put(mus, t + e * B / 2, pluck(hook[e], .5, .10), 0, 1)
    t += bar; bi += 1
# sidechain pump
ph = (np.arange(N) / SR) % B
mus *= (1 - .45 * np.exp(-ph * 14))[:, None]
# --- SFX
def whoosh(d=.45):
    t = tt(d); n = rng.standard_normal(len(t)); out = np.zeros_like(n); a = 0
    cut = .02 + .5 * np.sin(np.pi * t / d) ** 2
    for i in range(len(n)): a += cut[i] * (n[i] - a); out[i] = a
    return out * np.sin(np.pi * t / d) ** 2 * .5
def pop():
    t = tt(.12); return np.sin(2 * np.pi * np.cumsum(300 + 900 * np.exp(-t * 60)) / SR) * np.exp(-t * 35) * .45
def ding():
    t = tt(.9); return sum(a * np.sin(2 * np.pi * fr * t) for fr, a in [(1568, 1), (2349, .5), (3136, .25)]) * np.exp(-t * 5) * .16
def boom():
    t = tt(1.0); return (np.sin(2 * np.pi * np.cumsum(30 + 60 * np.exp(-t * 6)) / SR) * np.exp(-t * 3.5) * .8)
def riser(d=1.2):
    t = tt(d); n = rng.standard_normal(len(t)); s = np.sin(2 * np.pi * np.cumsum(300 + 1500 * (t / d) ** 2) / SR)
    return (n * .15 + s * .2) * (t / d) ** 2 * .6
kinds = dict(whoosh=whoosh, pop=pop, ding=ding, boom=boom, riser=riser)
for e in SFX: put(sfx, e['t'], kinds[e['k']](), 0, e.get('g', 1))
mus = mus[:int(SR * DUR)]; sfx = sfx[:int(SR * DUR)]
mus /= np.abs(mus).max(); 
fo = int(SR * 1.2); mus[-fo:] *= np.linspace(1, 0, fo)[:, None]
def wr(p, d):
    d = (np.clip(d, -1, 1) * 32767).astype(np.int16)
    w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
wr(OUT, mus * .9); wr(OUT.replace('.wav', '_sfx.wav'), sfx)
print('music ok')
