"""Synthesise a soft, emotional piano loop (no external samples) -> out/music.wav"""
import numpy as np, wave, sys
SR = 44100; DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 34
BPM = 70; beat = 60 / BPM
def f(n): return 440 * 2 ** ((n - 69) / 12)
def note(freq, dur, vel=.3):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 2.2) * (1 - np.exp(-t * 300))
    s = sum(a * np.sin(2 * np.pi * freq * k * t * (1 + .0004 * k)) for k, a in [(1, 1), (2, .45), (3, .18), (4, .08), (5, .04)])
    return s * env * vel
out = np.zeros(int(SR * (DUR + 4)))
def add(st, sig):
    i = int(st * SR); out[i:i + len(sig)] += sig[:len(out) - i]
# Am - F - C - G  (MIDI)
prog = [(57, [69, 72, 76]), (53, [69, 72, 77]), (48, [67, 72, 76]), (55, [67, 71, 74])]
melody = [76, 74, 72, 71, 72, 69, 72, 74, 76, 77, 76, 72, 74, 72, 71, 67]
bar = 4 * beat; t = 0; m = 0
while t < DUR:
    for root, ch in prog:
        if t >= DUR: break
        add(t, note(f(root - 12), bar * 1.2, .32)); add(t, note(f(root), bar, .18))
        for i in range(8):  # arpeggio
            add(t + i * beat / 2, note(f(ch[[0, 1, 2, 1][i % 4]] - (0 if i < 4 else 12) + 12 * (i % 2 == 0 and i >= 4)), beat * 1.6, .11))
        if t >= bar * 2:  # melody enters
            for k in range(4):
                add(t + k * beat, note(f(melody[m % len(melody)] + 12), beat * 2, .13)); m += 1
        t += bar
out = out[:int(SR * DUR)]
# simple reverb (multi-tap feedback)
rev = out.copy()
for d, g in [(.031, .5), (.047, .42), (.071, .35), (.113, .28), (.167, .22), (.241, .16)]:
    n = int(d * SR); rev[n:] += out[:-n] * g
out = rev
fade = np.ones_like(out); fi = int(SR * 1.5); fo = int(SR * 2.5)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
out = out * fade; out = out / np.abs(out).max() * .7
d = (np.stack([out, out], 1) * 32767).astype(np.int16)
w = wave.open('out/music.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
print('music ok')
