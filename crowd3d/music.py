"""Synthesised score + SFX for «Көпшілік қайда» (no samples) -> out/crowd_music.wav. Ducked under the voice.
Timeline matches crowd3d/scene.js (TL)."""
import numpy as np, wave, sys, subprocess
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 34.2
VOICE_OFF = 0.3
TL = dict(buy=3.9, wave=4.45, heroCube=5.25, pillar=6.95, freeze=11.02, resume=12.35, drop=17.55,
          turn=18.6, path=20.72, walk=22.95, timeRush=23.9, crane=27.9, end=31.95)
n = int(SR * (DUR + 3))
L = np.zeros(n); R = np.zeros(n)
rng = np.random.default_rng(3)
f = lambda m: 440 * 2 ** ((m - 69) / 12)
tt = lambda d: np.arange(int(SR * d)) / SR

def add(t0, sig, gain=1., pan=0.):
    i = int(t0 * SR); sig = sig[:max(0, n - i)]
    L[i:i + len(sig)] += sig * gain * (1 - pan) ** .5 * 1.0
    R[i:i + len(sig)] += sig * gain * (1 + pan) ** .5 * 1.0

def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.
    for i, v in enumerate(x): acc = (1 - a) * v + a * acc; y[i] = acc
    return y

def piano(m, dur, vel=.3):
    t = tt(dur); fr = f(m)
    env = np.exp(-t * 1.6) * (1 - np.exp(-t * 400))
    s = sum(a * np.sin(2 * np.pi * fr * k * t * (1 + .0005 * k)) * np.exp(-t * k * .6) for k, a in [(1, 1), (2, .5), (3, .22), (4, .1), (5, .05)])
    return s * env * vel

def pad(ms, dur, vel=.06, bright=1.):
    t = tt(dur); s = np.zeros_like(t)
    for m in ms:
        for d in (-.07, 0, .07):
            fr = f(m) * 2 ** (d / 12)
            s += np.sin(2 * np.pi * fr * t + rng.random() * 6) + .25 * bright * np.sin(2 * np.pi * 2 * fr * t)
    env = np.minimum(1, t / 1.8) * np.minimum(1, (dur - t) / 1.8)
    return s * env * vel / len(ms)

def sub_pulse(dur=.5, vel=.5):
    t = tt(dur); fr = 52 * np.exp(-t * 6) + 38
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 7) * vel

def boom(vel=1.):
    t = tt(4.0); fr = 70 * np.exp(-t * 3) + 28
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 1.1)
    nz = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 5) * .6
    return (s + nz) * vel

def whoosh(dur, up=True, vel=.25):
    t = tt(dur); x = rng.standard_normal(len(t))
    k = t / dur if up else 1 - t / dur
    y = lowpass(x, 300) * (1 - k) + lowpass(x, 3000) * k
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 if not up else (t / dur) ** 2
    return y * env * vel

def pop(vel=.25, fr=900):
    t = tt(.12)
    return np.sin(2 * np.pi * (fr + 600 * np.exp(-t * 60)) * t) * np.exp(-t * 45) * vel

def bell(m, vel=.12):
    t = tt(2.5); fr = f(m)
    return (np.sin(2 * np.pi * fr * t) + .4 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 3)) * np.exp(-t * 1.8) * vel

def tick(vel=.08, fr=2600):
    t = tt(.03); return np.sin(2 * np.pi * fr * t) * np.exp(-t * 300) * vel

def thud(vel=.4):
    t = tt(.4); return (np.sin(2 * np.pi * (90 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 18) + lowpass(rng.standard_normal(len(t)), 1500) * np.exp(-t * 40) * .4) * vel

# ---- score ----
# A minor world of the crowd: pad + walking pulse (heartbeat of the march)
add(0, pad([45, 57, 60, 64], TL['freeze'] + .2, .07), 1)
beat = 60 / 76
t = 0.0
while t < TL['freeze'] - .05:
    v = .32 + .35 * np.clip((t - 6.8) / 4, 0, 1)
    add(t, sub_pulse(.45, v))
    t += beat * (1 - .25 * np.clip((t - 6.8) / 4, 0, 1))
# sparse piano motif
for i, (tm, m) in enumerate([(.4, 69), (1.3, 72), (2.2, 76), (3.9, 74), (5.2, 72), (6.9, 76), (7.8, 77), (8.7, 76), (9.6, 74)]):
    add(tm, piano(m, 2.5, .2), 1, -.2 + .1 * (i % 3))
# cube pops: buyer, wave, hero
add(TL['buy'], pop(.35, 700)); add(TL['buy'], bell(81, .05))
for k in range(40):
    add(TL['wave'] + rng.random() ** 1.5 * 1.6, pop(.06 + .05 * rng.random(), 600 + 900 * rng.random()), 1, rng.uniform(-.8, .8))
add(TL['heroCube'], pop(.28, 820))
# pillar rising: low rumble + golden shimmer
add(TL['pillar'], whoosh(1.2, False, .3)); add(TL['pillar'] + .8, bell(88, .06)); add(TL['pillar'] + .95, bell(93, .04))
# riser into the freeze, then cut + boom
add(8.6, whoosh(TL['freeze'] - 8.6, True, .22))
add(TL['freeze'], boom(.9))
# reflection: lonely piano + soft pad
add(TL['resume'] - .3, pad([45, 52, 60, 64], TL['turn'] - TL['resume'] + 1, .045, .5))
for tm, m in [(12.6, 64), (13.6, 67), (14.6, 69), (16.0, 72), (17.0, 71), (17.9, 67)]:
    add(tm, piano(m, 3, .17), 1, .15)
add(TL['drop'] + .2, thud(.45)); add(TL['drop'] + .42, thud(.18))
# own way: warm F major / C major
add(TL['turn'], pad([41, 53, 57, 60, 64], DUR - TL['turn'] + 1, .07, 1.2))
for i in range(12):
    add(TL['path'] + i * .055 * 3, bell([72, 76, 79, 84][i % 4] + (12 if i > 7 else 0), .05 * (1 - i / 14)), 1, -.6 + i * .1)
for tm, m in [(19.2, 72), (21.3, 76), (22.6, 79), (24.4, 77), (25.9, 76), (27.3, 72), (29.0, 74), (30.3, 76), (31.6, 72)]:
    add(tm, piano(m, 3, .18), 1, .1)
# time: hurried ticks of the crowd vs calm ticks of the hero
t = TL['timeRush']
while t < TL['crane']:
    add(t, tick(.04, 3200), 1, -.5); t += .19
t = TL['timeRush'] + .5
while t < TL['crane'] + 1:
    add(t, tick(.09, 1800), 1, .5); t += 1.0
# crane up + final chord
add(TL['crane'] - 1.2, whoosh(1.6, True, .15))
add(TL['end'], pad([48, 60, 64, 67, 72, 76], 4, .08, 1.5))
add(TL['end'], piano(60, 4, .22)); add(TL['end'] + .05, piano(67, 4, .16)); add(TL['end'] + .1, piano(76, 4, .14))

# ---- reverb (multi-tap, slightly different per side) ----
def verb(x, taps):
    y = x.copy()
    for d, g in taps: k = int(d * SR); y[k:] += x[:-k] * g
    return y
L = verb(L, [(.029, .45), (.053, .38), (.083, .3), (.131, .24), (.197, .18), (.293, .12), (.43, .08)])
R = verb(R, [(.037, .45), (.061, .38), (.097, .3), (.149, .24), (.211, .18), (.317, .12), (.47, .08)])
mix = np.stack([L, R], 1)[:int(SR * DUR)]
mix /= np.abs(mix).max() + 1e-9
mix *= .5

# ---- duck under the voice ----
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'assets/voice_crowd.mp3', '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], capture_output=True).stdout
v = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
v = np.concatenate([np.zeros(int(VOICE_OFF * SR)), v])[:len(mix)]
v = np.pad(v, (0, len(mix) - len(v)))
w = int(.05 * SR); env = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, 'same'))
env = lowpass(np.minimum(1, env / .08), 3)
mix *= (1 - .45 * env)[:, None]
fade = np.ones(len(mix)); fo = int(SR * 1.2); fade[-fo:] = np.linspace(1, 0, fo); mix *= fade[:, None]
d = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
wv = wave.open('out/crowd_music.wav', 'wb'); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(d.tobytes()); wv.close()
print('music ok', DUR)
