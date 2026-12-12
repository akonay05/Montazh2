import numpy as np, subprocess, sys
from scipy.signal import butter, sosfilt
sys.path.insert(0, '.')
from timeline import SFX, DUR

SR = 48000
N = int(DUR * SR)
rng = np.random.default_rng(7)

def t_(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def norm(x, db):
    m = np.max(np.abs(x)) or 1
    return x / m * 10 ** (db / 20)
def semi(n): return 2 ** (n / 12)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)

def pop(s=0):
    t = t_(0.12); f = (300 + 650 * np.exp(-t / 0.018)) * semi(s)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)
    y[:200] += rng.normal(0, .3, 200) * np.linspace(1, 0, 200)
    return y

def check(s=0):
    out = np.zeros(int(.45 * SR))
    for i, m in enumerate([88, 93]):
        t = t_(.35); f = mtof(m) * semi(s)
        y = (np.sin(2*np.pi*f*t) + .3*np.sin(2*np.pi*2*f*t) + .1*np.sin(2*np.pi*3.01*f*t)) * np.exp(-t/.09)
        y[:96] *= np.linspace(0, 1, 96)
        o = int(i * .075 * SR); out[o:o+len(y)] += y * (0.8 if i == 0 else 1)
    return out

def whoosh(d=.38, lo=350, hi=4000, s=0):
    t = t_(d); n = rng.normal(0, 1, len(t))
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    a = bp(n, lo, lo * 3); b = bp(n, hi * .4 * semi(s), hi * semi(s))
    mid = np.sin(np.pi * t / d) ** 4
    return (a * (1 - mid) + b * mid * 1.6) * env

def whip(): return whoosh(.28, 600, 7000)

def arrow():
    t = t_(.3); n = hp(rng.normal(0, 1, len(t)), 2500)
    env = np.minimum(t / .04, 1) * np.exp(-np.maximum(t - .18, 0) / .04)
    grain = 1 + .5 * np.sin(2 * np.pi * 38 * t)
    return n * env * grain

def click():
    t = t_(.08); n = hp(rng.normal(0, 1, len(t)), 1500) * np.exp(-t / .006)
    tone = np.sin(2 * np.pi * 2200 * t) * np.exp(-t / .01) * .5
    t2 = np.zeros_like(t); o = int(.028 * SR)
    t2[o:] = (hp(rng.normal(0, 1, len(t) - o), 2000) * np.exp(-t[:len(t) - o] / .004)) * .6
    return n + tone + t2

def hit():
    t = t_(.5); f = 38 + 50 * np.exp(-t / .05)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .16)
    cl = hp(rng.normal(0, 1, len(t)), 3000) * np.exp(-t / .004) * .4
    air = np.zeros_like(t); w = whoosh(.3, 300, 3500); air[:len(w)] = w * .35 * np.linspace(1, .2, len(w))
    return sub + cl + air

def marimba(m):
    t = t_(.45); f = mtof(m)
    y = np.sin(2*np.pi*f*t)*np.exp(-t/.16) + .35*np.sin(2*np.pi*3.93*f*t)*np.exp(-t/.03) + .15*np.sin(2*np.pi*9.2*f*t)*np.exp(-t/.01)
    y[:48] *= np.linspace(0, 1, 48)
    return y

def arp():
    out = np.zeros(int(.8 * SR))
    for i, m in enumerate([72, 74, 76, 79, 84]):
        y = marimba(m) * (.6 + .1 * i); o = int(i * .07 * SR); out[o:o+len(y)] += y
    return out

def glass(s=0):
    t = t_(.3); f0 = 2600 * semi(s)
    return sum(a*np.sin(2*np.pi*f0*r*t)*np.exp(-t/dd) for r, a, dd in [(1, 1, .09), (2.32, .5, .05), (4.1, .25, .03)])

def sparkle(up=False):
    d = .9 if up else .6; out = np.zeros(int((d + .2) * SR))
    k = 10 if up else 7
    for i in range(k):
        f = (3000 + (i * 450 if up else rng.uniform(0, 3500)))
        tt = t_(.12); y = np.sin(2*np.pi*f*tt) * np.exp(-tt/.03)
        o = int((i / k) * d * SR); out[o:o+len(y)] += y * (1 - .5 * i / k)
    shimmer = hp(rng.normal(0, 1, len(out)), 6000) * .08 * np.exp(-np.arange(len(out)) / SR / (d * .6))
    return out + shimmer

def stamp():
    t = t_(.25); f = 70 + 120 * np.exp(-t / .02)
    th = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t/.06)
    n = lp(rng.normal(0, 1, len(t)), 1800) * np.exp(-t/.02) * .5
    return th + n + np.pad(click(), (0, len(t) - len(click()))) * .5

def tap(s=0):
    out = np.zeros(int(.5 * SR)); c = click() * .6; out[:len(c)] += c
    for i, m in enumerate([84, 91]):
        t = t_(.3); y = np.sin(2*np.pi*mtof(m)*semi(s)*t)*np.exp(-t/.08); y[:96] *= np.linspace(0, 1, 96)
        o = int((.03 + i * .09) * SR); out[o:o+len(y)] += y * .7
    return out

# Peak levels (dBFS) per kind, as in the approved plan
LV = dict(hit=-18, whoosh=-24, whip=-20, click=-22, arrow=-26, pop=-24, check=-24, marimba=-25, arp=-25,
          glass=-25, sparkle=-28, sparkle_up=-28, stamp=-20, tap=-22)

bus = np.zeros(N + SR); hitbus = np.zeros(N + SR); pans = np.zeros((N + SR, 2))
for t, k, lab, p in SFX:
    if k == 'pop': y = pop(p)
    elif k == 'check': y = check(p)
    elif k == 'whoosh': y = whoosh(s=p)
    elif k == 'whip': y = whip()
    elif k == 'arrow': y = arrow()
    elif k == 'click': y = click()
    elif k == 'hit': y = hit()
    elif k == 'marimba': y = marimba(p)
    elif k == 'arp': y = arp()
    elif k == 'glass': y = glass(p)
    elif k == 'sparkle': y = sparkle()
    elif k == 'sparkle_up': y = sparkle(True)
    elif k == 'stamp': y = stamp()
    elif k == 'tap': y = tap(p)
    y = norm(y, LV[k])
    # whooshes start a little early so their peak lands on the visual move
    o = max(0, int((t - 0.12) * SR)) if k in ('whoosh', 'whip') else int(t * SR)
    target = hitbus if k == 'hit' else bus
    target[o:o+len(y)] += y[:len(target) - o]
    print(f"{t:6.2f} {k:10s} {LV[k]} dB  {lab}")

# Bus processing: HPF 150 Hz, -3 dB around 3 kHz (keeps speech consonants clear)
def peq(x, f0, g, q=1.0):
    A = 10 ** (g / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    from scipy.signal import lfilter
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x)
bus = peq(hp(bus, 150), 3000, -3, .8)
sfx = (bus + hitbus)[:N]

# ---------- music: soft warm lo-fi bed, 90 BPM ----------
bpm = 90; beat = 60 / bpm; bar = 4 * beat
chords = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]  # Fmaj7 Em7 Dm7 Cmaj7
mus = np.zeros(N + 2 * SR)
tt = np.arange(len(mus)) / SR
nb = int(np.ceil(DUR / bar)) + 1
for b in range(nb):
    ch = chords[b % 4]; o = int(b * bar * SR); L = int(bar * SR)
    t = np.arange(L) / SR
    env = np.minimum(t / .35, 1) * np.minimum((bar - t) / .3, 1)
    pad = sum(sum(np.sin(2*np.pi*mtof(m)*dt*t + ph) / h for h in (1, 2, 3)) for m in ch for dt, ph in ((1, 0), (1.003, 1.1)))
    seg = pad * env * .05
    for k in range(8):  # plucked arpeggio in eighths
        m = ch[[0, 2, 1, 3, 2, 3, 1, 2][k]] + 12; to = int(k * beat / 2 * SR); pt = np.arange(int(.5 * SR)) / SR
        pl = (np.sin(2*np.pi*mtof(m)*pt) + .3*np.sin(2*np.pi*2*mtof(m)*pt)) * np.exp(-pt / .18) * .06
        e = min(L, to + len(pl)); seg[to:e] += pl[:e - to]
    for k in (0, 2):  # soft kick
        kt = np.arange(int(.3 * SR)) / SR; kf = 45 + 70 * np.exp(-kt / .03)
        kk = np.sin(2*np.pi*np.cumsum(kf)/SR) * np.exp(-kt / .12) * .25
        to = int(k * beat * SR); seg[to:to+len(kk)] += kk
    for k in range(4):  # shaker on off-beats
        ht = np.arange(int(.08 * SR)); hh = hp(rng.normal(0, 1, len(ht)), 7000) * np.exp(-ht / SR / .02) * .03
        to = int((k + .5) * beat * SR); seg[to:to+len(hh)] += hh
    e = min(len(mus), o + L); mus[o:e] += seg[:e - o]
mus = lp(mus, 6000)[:N]
mus *= np.minimum(np.arange(N) / (.4 * SR), 1) * np.clip((N - np.arange(N)) / (.7 * SR), 0, 1)

def wav(path, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', path], input=x.astype(np.float32).tobytes(), check=True)
def rd(path):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, np.float32).astype(np.float64)

wav('music_raw.wav', mus)
subprocess.run('ffmpeg -v error -y -i music_raw.wav -af loudnorm=I=-26:TP=-6:LRA=7 -ar 48000 music_n.wav', shell=True, check=True)
mus = rd('music_n.wav')[:N]
voice = rd('voice_clean.wav')[:N]
if len(mus) < N: mus = np.pad(mus, (0, N - len(mus)))
# ducking: -6 dB under voice, smooth envelope
env = np.abs(voice); win = int(.05 * SR)
env = np.convolve(env, np.ones(win) / win, 'same')
act = (env > 10 ** (-38 / 20)).astype(float)
k = int(.25 * SR); act = np.convolve(act, np.ones(k) / k, 'same')
duck = 10 ** (-6 * np.clip(act * 1.5, 0, 1) / 20)
mix = voice + mus * duck + sfx
wav('sfx.wav', sfx); wav('music_ducked.wav', mus * duck)
wav('mix_pre.wav', mix)
subprocess.run('ffmpeg -v error -y -i mix_pre.wav -af "alimiter=limit=0.89:attack=3:release=50:level=false" -ar 48000 -c:a pcm_s16le mix.wav', shell=True, check=True)
print('peak voice', 20*np.log10(np.abs(voice).max()), 'peak sfx', 20*np.log10(np.abs(sfx).max()), 'peak mix', 20*np.log10(np.abs(mix).max()))
