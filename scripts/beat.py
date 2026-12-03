"""Synthesize an original phonk-style beat (128 BPM) with a riser intro and a drop on beat 4."""
import numpy as np, wave, sys

SR = 44100
BPM = 128
BEAT = 60 / BPM
STEP = BEAT / 4  # 16th
TOTAL_BEATS = int(sys.argv[2]) if len(sys.argv) > 2 else 38
DROP = 4  # beat index of drop
N = int(SR * BEAT * TOTAL_BEATS) + SR
out = np.zeros(N)
rng = np.random.default_rng(7)


def add(sig, t, gain=1.0):
    i = int(t * SR)
    j = min(N, i + len(sig))
    out[i:j] += sig[: j - i] * gain


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = int(a * SR)
    if na:
        e[:na] *= np.linspace(0, 1, na)
    return e


def kick(dur=0.45, f0=150, f1=45, drive=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.001, 0.18)
    s += 0.6 * rng.standard_normal(n) * env(n, 0.0005, 0.004)
    return np.tanh(drive * s) / np.tanh(drive)


def bass808(freq, dur, drive=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + 1.0 * np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.003, dur * 0.6)
    return np.tanh(drive * s) / np.tanh(drive)


def clap():
    n = int(0.25 * SR)
    nz = rng.standard_normal(n)
    # crude bandpass by differencing + smoothing
    nz = np.diff(nz, prepend=0)
    e = np.zeros(n)
    for k, off in enumerate([0, 0.011, 0.022]):
        i = int(off * SR)
        e[i:] += env(n - i, 0.0005, 0.012 if k < 2 else 0.09)
    return np.tanh(2 * nz * e) * 0.8


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    nz = rng.standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(4) / 4, mode="same")  # highpass
    return nz * env(n, 0.0005, 0.06 if open_ else 0.012) * 0.5


def cowbell(semi, dur=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    r = 2 ** (semi / 12)
    s = np.sign(np.sin(2 * np.pi * 540 * r * t)) + np.sign(np.sin(2 * np.pi * 800 * r * t))
    s = np.convolve(s, np.ones(6) / 6, mode="same")  # soften
    return s * env(n, 0.001, 0.07) * 0.35


def riser(dur):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    nz = rng.standard_normal(n)
    hp = nz - np.convolve(nz, np.ones(3) / 3, mode="same")
    mix = (1 - t) * nz * 0.3 + t * hp
    sweep = np.sin(2 * np.pi * np.cumsum(200 + 1800 * t ** 2) / SR) * 0.25
    return (mix * 0.5 + sweep) * t ** 2


def impact():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    f = 30 + 80 * np.exp(-t / 0.08)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.6)
    s += rng.standard_normal(n) * env(n, 0.001, 0.25) * 0.4
    return np.tanh(2 * s)


T = lambda beat: beat * BEAT

# ---------- intro (beats 0..DROP) : filtered cowbell + riser ----------
melody = [0, None, 0, 3, None, 0, 5, None, 3, None, 0, None, -2, None, 0, None]
for b in range(DROP):
    for s in range(4):
        idx = (b * 4 + s) % 16
        if melody[idx] is not None:
            add(cowbell(melody[idx]), T(b) + s * STEP, 0.35)
    add(kick(0.25, 90, 45, 1.5), T(b), 0.25)
add(riser(T(DROP) - 0.06), 0, 0.5)

# ---------- main section ----------
END = TOTAL_BEATS - 2  # last 2 beats: tail
add(impact(), T(DROP), 0.8)
roots = [0, 0, -4, -2]  # D, D, Bb, C (semitones from D)
D1 = 73.42 / 2 * 2  # D2 ~ 73 Hz
kick_pat = [0, 6, 10]  # 16th steps per bar
bass_pat = [(0, 6), (6, 4), (10, 6)]
mel2 = [0, None, 0, 3, 0, None, 5, 3, 0, None, 7, 5, 3, None, 0, -2]
for b in range(DROP, END):
    bar = (b - DROP) // 4
    pos = (b - DROP) % 4
    root = roots[bar % 4]
    for s in range(4):
        step = pos * 4 + s
        t = T(b) + s * STEP
        if step in kick_pat:
            add(kick(), t, 0.9)
        for (st, ln) in bass_pat:
            if step == st:
                add(bass808(D1 * 2 ** (root / 12), ln * STEP), t, 0.55)
        if step in (4, 12):
            add(clap(), t, 0.6)
        # hats: 16ths with occasional rolls
        add(hat(open_=(step == 14)), t, 0.35 if s % 2 == 0 else 0.2)
        if pos == 3 and bar % 2 == 1 and s >= 2:
            for r in range(3):
                add(hat(), t + r * STEP / 3, 0.2)
        if mel2[step] is not None:
            add(cowbell(mel2[step] + root), t, 0.55)

# tail: one big hit + cowbell decay
add(impact(), T(END), 0.7)
add(cowbell(0, 0.6), T(END), 0.6)

# master: soft clip + normalize + fade
L = int(SR * BEAT * TOTAL_BEATS)
out = out[:L]
out = np.tanh(out * 1.2)
out /= np.max(np.abs(out)) + 1e-9
fade = int(0.4 * SR)
out[-fade:] *= np.linspace(1, 0, fade)
pcm = (out * 0.89 * 32767).astype(np.int16)
stereo = np.stack([pcm, pcm], 1).ravel()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(stereo.tobytes())
print("beat seconds", L / SR)
