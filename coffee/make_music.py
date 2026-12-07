"""Original upbeat background track (synthesised, no samples, no copyright issues).

Modern 'lifestyle / wellness reels' feel: 112 BPM, Am-F-C-G, four-on-the-floor kick,
claps, off-beat hats, side-chain pumping pads, plucky arp + hook melody, sub bass.
  python3 coffee/make_music.py out.wav [seconds]
"""
import sys, wave
import numpy as np

SR = 48000
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 27
BPM = 112; B = 60 / BPM; BAR = 4 * B
N = int((DUR + 2) * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3)
f = lambda m: 440 * 2 ** ((m - 69) / 12)
tt = lambda d: np.arange(int(d * SR)) / SR

def add(t0, sig, g=1.0, pan=0.0):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if i >= N or j <= i: return
    s = sig[:j - i] * g
    L[i:j] += s * ((1 - pan) / 2) ** 0.5 * 1.41
    R[i:j] += s * ((1 + pan) / 2) ** 0.5 * 1.41

def saw(freq, x, harm=14, bright=1.0, decay=0.0):
    s = np.zeros_like(x)
    for k in range(1, harm + 1):
        if freq * k > 16000: break
        s += np.sin(2 * np.pi * freq * k * x) / k * np.exp(-x * decay * k * bright)
    return s

def pluck(m, d, vel=1.0):
    x = tt(d); env = np.exp(-x * 7) * (1 - np.exp(-x * 400))
    return saw(f(m), x, 12, 1.0, 2.2) * env * vel

def pad(ch, d):
    x = tt(d); env = np.minimum(1, x / 0.05) * np.minimum(1, (d - x) / 0.1)
    l = sum(saw(f(m) * 0.997, x, 8) for m in ch); r = sum(saw(f(m) * 1.003, x, 8) for m in ch)
    return l * env, r * env

def kick():
    x = tt(0.4); return np.sin(2 * np.pi * np.cumsum(48 + 140 * np.exp(-x * 30)) / SR) * np.exp(-x * 7)

def clap():
    x = tt(0.25); nz = rng.normal(0, 1, len(x))
    env = sum(np.exp(-np.maximum(x - o, 0) * 60) * (x >= o) for o in (0, 0.011, 0.022)) * np.exp(-x * 12)
    hp = np.diff(nz, prepend=0)
    return (hp * 0.6 + nz * 0.4) * env

def hat(open_=False):
    x = tt(0.18 if open_ else 0.05); nz = np.diff(rng.normal(0, 1, len(x) + 1))
    return nz * np.exp(-x * (25 if open_ else 110))

chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]   # Am F C G
roots = [45, 41, 36, 43]
arp = [0, 2, 1, 3, 2, 1, 3, 2]
hook = [(0, 76, 1.5), (1.5, 74, .5), (2, 72, 1), (3, 74, 1),       # bar 1
        (0, 72, 1.5), (1.5, 69, .5), (2, 72, 1), (3, 77, 1),
        (0, 76, 1), (1, 79, 1), (2, 76, 1), (3, 72, 1),
        (0, 74, 2), (2, 71, 1), (3, 74, 1)]

# side-chain envelope (pump) keyed to every beat
pump = np.ones(N)
nb = int(DUR / B) + 2
for b in range(nb):
    i = int(b * B * SR); x = tt(B)
    seg = 1 - 0.75 * np.exp(-x * 9)
    j = min(N, i + len(seg)); pump[i:j] = np.minimum(pump[i:j], seg[:j - i])

drums = np.zeros(N); padL = np.zeros(N); padR = np.zeros(N)
def dadd(t0, sig, g):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if i < N: drums[i:j] += sig[:j - i] * g

nbars = int(DUR / BAR) + 1
for bar in range(nbars):
    t0 = bar * BAR; ci = bar % 4; ch = chords[ci]
    intro = bar == 0                      # first bar: filtered pads + arp only
    outro = t0 > DUR - BAR * 0.9
    pl, pr = pad(ch, BAR)
    i = int(t0 * SR); j = min(N, i + len(pl)); padL[i:j] += pl[:j - i]; padR[i:j] += pr[:j - i]
    for s in range(8):                    # 8th-note arp, alternating pan
        m = ch[arp[s]] + 12
        add(t0 + s * B / 2, pluck(m, B * 0.9, 0.9 if s % 2 == 0 else 0.6), 0.11, -0.5 if s % 2 else 0.5)
    if intro: continue
    for k in range(4):
        dadd(t0 + k * B, kick(), 0.9)
        dadd(t0 + k * B + B / 2, hat(True), 0.07)
        dadd(t0 + k * B + B / 4, hat(), 0.04); dadd(t0 + k * B + 3 * B / 4, hat(), 0.04)
        if k in (1, 3): dadd(t0 + k * B, clap(), 0.32)
        x = tt(B / 2)                     # off-beat sub bass
        bass = (np.sin(2 * np.pi * f(roots[ci]) * x) + 0.25 * np.sin(4 * np.pi * f(roots[ci]) * x)) * np.minimum(1, (B / 2 - x) / 0.02) * (1 - np.exp(-x * 200))
        add(t0 + k * B + B / 2, bass, 0.30)
    if bar >= 1 and not outro:            # hook melody
        for st, m, d in hook[(bar - 1) % 4 * 4:(bar - 1) % 4 * 4 + 4]:
            x = tt(d * B); env = np.exp(-x * 2.5) * (1 - np.exp(-x * 300))
            tone = (np.sin(2 * np.pi * f(m + 12) * x) + 0.35 * np.sin(4 * np.pi * f(m + 12) * x) + 0.1 * np.sin(6 * np.pi * f(m + 12) * x)) * env
            add(t0 + st * B, tone, 0.07, 0.15); add(t0 + st * B + 3 * B / 4, tone, 0.025, -0.4)   # + echo

# simple low-pass on pads (one-pole) for warmth, stronger in the intro
from scipy.signal import lfilter
lp = lambda sig, a: lfilter([1 - a], [1, -a], sig)   # one-pole low-pass
padL = lp(padL, 0.93) * pump; padR = lp(padR, 0.93) * pump
L += padL * 0.06 + drums; R += padR * 0.06 + drums
L[:int(BAR * SR)] = lp(L[:int(BAR * SR)], 0.8); R[:int(BAR * SR)] = lp(R[:int(BAR * SR)], 0.8)

# tiny stereo reverb-ish tail (multi-tap)
for d, g in [(0.031, .18), (0.047, .14), (0.071, .1), (0.113, .07)]:
    k = int(d * SR); L[k:] += R[:-k] * g; R[k:] += L[:-k] * g * 0.9

end = int(DUR * SR); fo = int(1.5 * SR)
for ch_ in (L, R):
    ch_[end - fo:end] *= np.linspace(1, 0, fo); ch_[end:] = 0
mix = np.stack([L, R], 1)[:end]
mix = np.tanh(mix / np.abs(mix).max() * 1.4) * 0.89    # soft limit / glue
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('wrote', sys.argv[1], f'{DUR:.1f}s')
