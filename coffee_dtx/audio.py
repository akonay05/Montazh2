"""Дыбыс: дауысты тазалау + синтезделген фон музыкасы + SFX + ducking -> mix.wav
  python3 audio.py SOURCE_VIDEO SFX_JSON OUT_DIR
"""
import sys, json, subprocess, os
import numpy as np, wave

src, sfx_json, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
SR = 44100
DUR = 35.77 + 0.4
rng = np.random.default_rng(3)


def save(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = np.stack([x, x], 1)
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()


def lp(x, fc):  # one-pole low-pass
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def lp_fast(x, fc, n=2):
    # FFT brick-ish smooth low-pass (fast for long signals)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** (2 * n)), len(x))


def hp_fast(x, fc, n=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = (f / fc) ** (2 * n); return np.fft.irfft(X * g / (1 + g), len(x))


N = int(DUR * SR); t = np.arange(N) / SR

# ------------------------------------------------------------------ 1. voice
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-af',
                'highpass=f=75,afftdn=nf=-30:tn=1,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=2.5,'
                'equalizer=f=9000:t=q:w=1:g=1,deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,'
                'loudnorm=I=-15:TP=-1.5:LRA=8,aresample=44100',
                '-ac', '2', f'{out}/voice.wav'], check=True)

# ------------------------------------------------------------------ 2. music (104 bpm, Am9 – Fmaj7 – C – G)
BPM = 104; beat = 60 / BPM; bar = 4 * beat
note = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [[57, 60, 64, 67, 71], [53, 57, 60, 64, 69], [48, 55, 60, 64, 67], [55, 59, 62, 67, 71]]
BASS = [45, 41, 48, 43]
mus = np.zeros(N)
# pad
for b in range(int(DUR / bar) + 1):
    c = CH[b % 4]; s0 = int(b * bar * SR); s1 = min(N, int((b + 1) * bar * SR) + int(.3 * SR))
    if s0 >= N: break
    tt = np.arange(s1 - s0) / SR
    env = np.minimum(1, tt / .35) * np.minimum(1, np.maximum(0, (bar + .3 - tt) / .5))
    sig = np.zeros_like(tt)
    for m in c:
        for d in (-.08, .08):
            ph = 2 * np.pi * note(m) * (1 + d / 100) * tt
            sig += (np.sin(ph) + .25 * np.sin(2 * ph) + .1 * np.sin(3 * ph))
    mus[s0:s1] += .018 * sig * env
    # bass
    bt = tt; be = np.exp(-bt * 1.2) * np.minimum(1, bt / .01)
    mus[s0:s1] += .16 * np.sin(2 * np.pi * note(BASS[b % 4] - 12) * bt) * be * (tt < bar)
mus = lp_fast(mus, 2600)
# pluck arpeggio (8ths)
arp_pat = [0, 2, 4, 3, 1, 3, 4, 2]
for i in range(int(DUR / (beat / 2))):
    st = i * beat / 2; b = int(st / bar); c = CH[b % 4]
    m = c[arp_pat[i % 8]] + 12; s0 = int(st * SR); L = int(.5 * SR)
    if s0 + L > N: L = N - s0
    if L <= 0: break
    tt = np.arange(L) / SR
    sig = (np.sin(2 * np.pi * note(m) * tt) + .3 * np.sin(4 * np.pi * note(m) * tt)) * np.exp(-tt * 9)
    mus[s0:s0 + L] += .045 * sig * (.7 + .3 * (i % 2 == 0))
# drums: kick on 1/3 (+ 4-on-floor after intro), hat offbeats, soft clap on 2/4
for i in range(int(DUR / beat) + 1):
    st = i * beat; s0 = int(st * SR)
    if s0 >= N: break
    def put(sig, g):
        L = min(len(sig), N - s0); mus[s0:s0 + L] += g * sig[:L]
    kt = np.arange(int(.35 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 * kt + 90 * (1 - np.exp(-kt * 30)) / 30)) * np.exp(-kt * 9)
    if i >= 4 or i % 2 == 0: put(kick, .38)
    if i >= 4 and i % 2 == 1:
        ct = np.arange(int(.2 * SR)) / SR; clap = rng.standard_normal(len(ct)) * np.exp(-ct * 28)
        put(hp_fast(clap, 1200), .07)
    # hats on offbeats
    s0 = int((st + beat / 2) * SR)
    if s0 < N and i >= 2:
        ht = np.arange(int(.06 * SR)) / SR; hat = rng.standard_normal(len(ht)) * np.exp(-ht * 70)
        L = min(len(hat), N - s0); mus[s0:s0 + L] += .05 * hp_fast(hat, 7000)[:L]
fade = np.minimum(1, t / .5) * np.minimum(1, np.maximum(0, (DUR - t) / 1.2))
mus *= fade
mus /= np.max(np.abs(mus)) + 1e-9
save(f'{out}/music.wav', mus * .8)

# ------------------------------------------------------------------ 3. sfx
def env_ad(L, a, d):
    tt = np.arange(L) / SR; return np.minimum(1, tt / a) * np.exp(-np.maximum(0, tt - a) * d), tt


def sweep_noise(L, f0, f1, peak):
    n = rng.standard_normal(L); out_ = np.zeros(L); seg = 1024
    for k in range(0, L, seg):
        fr = k / L; fc = f0 * (f1 / f0) ** fr
        out_[k:k + seg] = lp_fast(n[k:k + seg] if len(n[k:k + seg]) > 16 else n[k:k + seg], fc, 1)[:len(n[k:k + seg])]
    tt = np.arange(L) / SR; e = np.sin(np.pi * np.minimum(1, (tt / (L / SR)) ** peak)) ** 2
    return out_ * e


def mk(kind):
    if kind == 'whoosh':
        L = int(.55 * SR); n = rng.standard_normal(L); tt = np.arange(L) / SR
        x = lp_fast(n, 1800) - lp_fast(n, 250); e = np.sin(np.pi * (tt / tt[-1]) ** .7) ** 2
        return 1.1 * x * e
    if kind == 'swoosh':
        L = int(.35 * SR); n = rng.standard_normal(L); tt = np.arange(L) / SR
        x = lp_fast(n, 3500) - lp_fast(n, 600); e = np.sin(np.pi * (tt / tt[-1]) ** .6) ** 2
        return .8 * x * e
    if kind == 'pop':
        e, tt = env_ad(int(.12 * SR), .002, 38)
        return .5 * np.sin(2 * np.pi * (520 * tt + 900 * tt * tt * 4)) * e
    if kind == 'tick':
        e, tt = env_ad(int(.05 * SR), .001, 120); return .35 * np.sin(2 * np.pi * 2400 * tt) * e
    if kind == 'stamp':
        e, tt = env_ad(int(.35 * SR), .002, 14)
        thump = np.sin(2 * np.pi * (60 * tt + 80 * (1 - np.exp(-tt * 40)) / 40)) * e
        n = lp_fast(rng.standard_normal(len(tt)), 2500) * np.exp(-tt * 40)
        return .9 * thump + .5 * n
    if kind == 'ding':
        e, tt = env_ad(int(1.0 * SR), .003, 5)
        return .32 * (np.sin(2 * np.pi * 1318 * tt) + .5 * np.sin(2 * np.pi * 1976 * tt) + .25 * np.sin(2 * np.pi * 2637 * tt)) * e
    if kind == 'click':
        e, tt = env_ad(int(.06 * SR), .001, 90); return .45 * np.sin(2 * np.pi * 1500 * tt) * e
    if kind == 'error':
        L = int(.36 * SR); tt = np.arange(L) / SR; f = np.where(tt < .16, 330, 247)
        sq = np.tanh(3 * np.sin(2 * np.pi * f * tt)); e = np.minimum(1, tt / .005) * np.exp(-(tt % .18) * 10) * (tt < .34)
        return .22 * lp_fast(sq, 2000) * e
    if kind == 'sparkle':
        L = int(.9 * SR); x = np.zeros(L)
        for k in range(9):
            s0 = int(k * .07 * SR); e, tt = env_ad(L - s0, .002, 10)
            x[s0:] += np.sin(2 * np.pi * (1800 + 300 * k) * tt) * e * .5
        return .28 * x
    if kind == 'rise':
        L = int(.55 * SR); tt = np.arange(L) / SR
        s = np.sin(2 * np.pi * (300 * tt + 900 * tt * tt)) * (tt / tt[-1]) ** 2 * .3
        n = (lp_fast(rng.standard_normal(L), 4000) - lp_fast(rng.standard_normal(L), 800)) * (tt / tt[-1]) ** 2 * .4
        return (s + n) * np.minimum(1, (tt[-1] - tt) / .03)
    raise ValueError(kind)


fx = np.zeros(N)
GAIN = {'whoosh': .5, 'swoosh': .45, 'pop': .45, 'tick': .5, 'stamp': .55, 'ding': .5, 'click': .6, 'error': .55, 'sparkle': .5, 'rise': .5}
for tm, kind in json.load(open(sfx_json)):
    x = mk(kind) * GAIN[kind]; s0 = int(max(0, tm) * SR)
    if kind in ('whoosh', 'swoosh', 'rise'): s0 = max(0, s0 - int(len(x) * .5))
    L = min(len(x), N - s0)
    if L > 0: fx[s0:s0 + L] += x[:L]
save(f'{out}/sfx.wav', fx * .5)

# ------------------------------------------------------------------ 4. mix (music ducks under the voice)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{out}/voice.wav', '-i', f'{out}/music.wav', '-i', f'{out}/sfx.wav',
                '-filter_complex',
                '[0:a]asplit=2[v][key];'
                '[1:a]volume=0.22[m];'
                '[m][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350:makeup=1[md];'
                '[v][md][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]',
                '-map', '[a]', '-ar', '44100', f'{out}/mix.wav'], check=True)
print('audio ok')
