"""Synthesize a modern background beat + transition SFX -> claude_ad/music.wav
Usage: python3 claude_ad/music.py <duration_sec> <comma-separated whoosh times> <comma-separated pop times>
"""
import sys, wave
import numpy as np

SR = 44100
dur = float(sys.argv[1])
whooshes = [float(x) for x in sys.argv[2].split(',') if x]
pops = [float(x) for x in sys.argv[3].split(',') if x]
N = int(SR * dur)
t = np.arange(N) / SR
rng = np.random.default_rng(7)
BPM = 118
beat = 60 / BPM
mix = np.zeros(N)
duck = np.ones(N)


def add(sig, at, gain=1.0, buf=None):
    buf = mix if buf is None else buf
    i = int(at * SR)
    if i >= N: return
    sig = sig[:N - i]
    buf[i:i + len(sig)] += sig * gain


def lp(x, a):  # one-pole lowpass
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


# --- drums
kt = np.arange(int(.45 * SR)) / SR
kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-kt * 28)) / SR) * np.exp(-kt * 7)
kick += .3 * np.sin(2 * np.pi * 60 * kt) * np.exp(-kt * 4)
ct = np.arange(int(.25 * SR)) / SR
clap = rng.standard_normal(len(ct)) * np.exp(-ct * 22)
clap = clap - lp(clap, .25)
ht = np.arange(int(.06 * SR)) / SR
hat = rng.standard_normal(len(ht)); hat = (hat - lp(hat, .5)) * np.exp(-ht * 70)

start = 0.0
nb = int(dur / beat) + 1
for b in range(nb):
    at = start + b * beat
    intro = at < 1.3  # sparse intro under "Тоқта!"
    if not intro or b == 0:
        add(kick, at, .9)
        i = int(at * SR); L = int(.28 * SR)
        if i < N:
            env = 1 - .65 * np.exp(-np.arange(min(L, N - i)) / SR * 9)
            duck[i:i + len(env)] = np.minimum(duck[i:i + len(env)], env)
    if b % 2 == 1 and not intro: add(clap, at, .35)
    if not intro:
        add(hat, at + beat / 2, .18)
        if b % 4 == 3: add(hat, at + beat * .75, .12)

# --- chords (Am - F - C - G), soft saw pad + sub bass
chords = [(57, 60, 64), (53, 57, 60), (48, 55, 60), (55, 59, 62)]
bass_notes = [45, 41, 48, 43]
pad = np.zeros(N); bass = np.zeros(N)
bar = beat * 4
for k in range(int(dur / bar) + 1):
    s = k * bar; i0 = int(s * SR); i1 = min(N, int((s + bar) * SR))
    if i0 >= N: break
    tt = np.arange(i1 - i0) / SR
    env = np.minimum(1, tt / .08) * np.minimum(1, (bar - tt) / .1)
    for m in chords[k % 4]:
        f = 440 * 2 ** ((m - 69) / 12)
        for det in (-.12, .12):
            ph = 2 * np.pi * f * (1 + det / 100) * tt
            pad[i0:i1] += (2 * ((ph / (2 * np.pi)) % 1) - 1) * env * .05
    fb = 440 * 2 ** ((bass_notes[k % 4] - 69) / 12)
    for j in range(8):  # 8th-note pulse bass
        a = int(j * beat / 2 * SR); b2 = min(len(tt), a + int(beat / 2 * SR * .9))
        seg = tt[a:b2] - tt[a] if b2 > a else tt[:0]
        bass[i0 + a:i0 + b2] += np.sin(2 * np.pi * fb * seg) * np.exp(-seg * 6) * .5
pad = lp(pad, .08)
fade_in = np.clip(t / 1.2, 0, 1)
mix += (pad * 1.4 + bass * .55) * duck * np.where(t < 1.3, .25, 1) * fade_in

# --- SFX
for w in whooshes:
    L = int(.55 * SR); tt = np.arange(L) / SR
    nz = rng.standard_normal(L)
    sweep = np.empty(L); acc = 0.0; a = .02 + .5 * (tt / tt[-1]) ** 2
    for i in range(L):
        acc += a[i] * (nz[i] - acc); sweep[i] = acc
    env = np.sin(np.pi * tt / tt[-1]) ** 2
    add(sweep * env * .9, max(0, w - .4))
for p in pops:
    L = int(.12 * SR); tt = np.arange(L) / SR
    f = 900 * np.exp(-tt * 18) + 300
    add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 35) * .35, p)
# impact at start
it = np.arange(int(1.2 * SR)) / SR
boom = np.sin(2 * np.pi * np.cumsum(30 + 80 * np.exp(-it * 10)) / SR) * np.exp(-it * 3)
add(boom, 0.05, 1.0)

end_fade = np.clip((dur - t) / 1.5, 0, 1)
mix *= end_fade
mix /= np.max(np.abs(mix)) + 1e-9
mix *= .9
st = np.stack([mix, mix], 1)
with wave.open('claude_ad/music.wav', 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((st * 32767).astype(np.int16).tobytes())
print('music ok', dur)
