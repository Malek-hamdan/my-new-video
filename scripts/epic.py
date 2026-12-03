"""Original cinematic/epic track, 90 BPM, 40 beats: intro(0-8) build(8-16) drop(16-32) outro(32-40)."""
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
BPM = 90
B = 60 / BPM
TOTAL = 40
DROP = 16
L = int(SR * B * TOTAL)
N = L + 3 * SR
rng = np.random.default_rng(11)
dry = np.zeros((N, 2))
wet = np.zeros((N, 2))  # reverb send


def lp(x, fc, order=2):
    return sosfilt(butter(order, fc, "low", fs=SR, output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x)


def put(sig, t, g=1.0, pan=0.0, send=0.3):
    i = int(t * SR)
    j = min(N, i + len(sig))
    s = sig[: j - i] * g
    lg, rg = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    dry[i:j, 0] += s * lg
    dry[i:j, 1] += s * rg
    wet[i:j, 0] += s * lg * send
    wet[i:j, 1] += s * rg * send


def env(n, a, d, sus=0.0):
    t = np.arange(n) / SR
    e = sus + (1 - sus) * np.exp(-t / d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    ph = (f * (1 + detune) * t + rng.random()) % 1
    return 2 * ph - 1


def note(m):  # midi -> Hz
    return 440 * 2 ** ((m - 69) / 12)


# chord progression per bar: Dm, Bb, Gm, A  (i VI iv V)
CHORDS = [[50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52]]
ROOTS = [38, 34, 31, 33]


def pad(chord, dur, bright):
    n = int(dur * SR)
    s = np.zeros(n)
    for m in chord + [chord[0] + 12]:
        for dt in (-0.004, 0, 0.005):
            s += saw(note(m), n, dt)
    s = lp(s, bright) / 12
    a = min(0.6, dur / 3)
    e = np.minimum(1, np.arange(n) / (a * SR)) * np.minimum(1, (n - np.arange(n)) / (0.3 * SR))
    return s * e


def pluck(m, dur=0.5, bright=3000):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = note(m)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.08) \
        + 0.25 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.05)
    return lp(s * env(n, 0.002, 0.18), bright) * 0.5


def taiko(big=1.0):
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    f = 55 + 70 * np.exp(-t / 0.04)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.35 * big)
    nz = lp(rng.standard_normal(n), 1800) * env(n, 0.001, 0.03)
    return np.tanh(1.8 * (s + 0.8 * nz))


def snare_hit():
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    nz = hp(rng.standard_normal(n), 400) * env(n, 0.001, 0.09)
    body = np.sin(2 * np.pi * 190 * t) * env(n, 0.001, 0.06)
    return np.tanh(1.5 * (nz * 0.7 + body))


def braam(root, dur=3.5):
    n = int(dur * SR)
    s = np.zeros(n)
    for m in (root - 12, root, root + 7):
        for dt in (-0.006, -0.002, 0.003, 0.007):
            s += saw(note(m), n, dt)
    t = np.arange(n) / SR
    fc = 250 + 1600 * np.exp(-t / 0.5)
    out = np.zeros(n)
    blk = 2048  # time-varying lowpass by blocks
    for i in range(0, n, blk):
        seg = s[max(0, i - 4096):i + blk]
        y = lp(seg, fc[i], 4)
        out[i:i + blk] = y[-min(blk, n - i):]
    out = np.tanh(out / 4) * env(n, 0.02, 1.4)
    return out


def riser(dur):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    blk = 2048
    for i in range(0, n, blk):
        fc = 300 + 9000 * t[i] ** 2
        out[i:i + blk] = hp(nz[max(0, i - 2048):i + blk], fc)[-min(blk, n - i):]
    tone = np.sin(2 * np.pi * np.cumsum(110 + 330 * t ** 2) / SR)
    return (out * 0.6 + tone * 0.3) * t ** 2.5


def drone(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * note(26) * t) + 0.5 * lp(saw(note(38), n), 300)
    return s * np.minimum(1, t / 2.0)


T = lambda b: b * B

# ---- drone under everything
put(drone(T(TOTAL)), 0, 0.15, send=0.1)
# ---- opening impact (hook)
put(braam(38, 4.0), 0, 0.45, send=0.4)
put(taiko(1.5), 0, 0.9, send=0.5)

# ---- ostinato 8ths (all sections), opens up over time
arp = [0, 2, 1, 2, 0, 2, 1, 2]
for b in range(0, TOTAL - 4):
    bar = b // 4
    ch = CHORDS[bar % 4]
    bright = 900 if b < 8 else (2000 if b < DROP else 4500)
    g = 0.25 if b < 8 else (0.32 if b < DROP else 0.38)
    for k in range(2):
        idx = arp[(b * 2 + k) % 8]
        m = ch[idx] + 12
        put(pluck(m, 0.6, bright), T(b) + k * B / 2, g, pan=(-0.4 if k == 0 else 0.4), send=0.45)

# ---- pads from build
for bar in range(2, TOTAL // 4):
    bright = 1200 if bar < 4 else 2600
    put(pad(CHORDS[bar % 4], T(4) + 0.3, bright), T(bar * 4), 0.30 if bar < 4 else 0.38, send=0.6)

# ---- build drums (8..16): taiko on 1 and 3, growing
for b in range(8, DROP):
    if b % 2 == 0:
        put(taiko(1.0), T(b), 0.55 + 0.03 * (b - 8), send=0.5)
for k in range(8):  # roll into the drop
    put(taiko(0.4), T(DROP - 1) + k * B / 8, 0.25 + 0.06 * k, send=0.4)
put(riser(T(4)), T(DROP - 4), 0.35, send=0.5)

# ---- DROP & main (16..36)
for b in range(DROP, 36):
    pos = b % 4
    put(taiko(1.3), T(b), 0.85 if pos in (0, 2) else 0.0, send=0.5)
    if pos in (1, 3):
        put(snare_hit(), T(b), 0.5, send=0.7)
    if pos == 3:
        put(taiko(0.5), T(b) + B * 0.5, 0.45, send=0.4)
        put(taiko(0.5), T(b) + B * 0.75, 0.5, send=0.4)
    if pos == 0:
        bar = b // 4
        put(braam(ROOTS[bar % 4], 2.6), T(b), 0.30, send=0.4)
    # sub bass
    if pos == 0:
        n = int(T(4) * SR)
        f = note(ROOTS[(b // 4) % 4] - 12)
        sb = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 0.01, 2.0, 0.3)
        put(sb, T(b), 0.35, send=0.0)
put(braam(38, 4.0), T(DROP), 0.5, send=0.5)

# ---- ending: big final hit, ring out
put(braam(38, 5.0), T(36), 0.55, send=0.6)
put(taiko(1.8), T(36), 1.0, send=0.6)
put(pluck(62, 2.5, 2500), T(36), 0.4, send=0.8)
put(pluck(69, 2.5, 2500), T(36) + B, 0.3, send=0.8)
put(pluck(74, 3.0, 2500), T(36) + 2 * B, 0.3, send=0.9)

# ---- reverb: decaying noise IR
irn = int(2.8 * SR)
ir = rng.standard_normal((irn, 2)) * np.exp(-np.arange(irn) / (0.9 * SR))[:, None]
ir = np.stack([lp(ir[:, 0], 5000), lp(ir[:, 1], 5000)], 1)
rev = np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in range(2)], 1)
rev /= np.max(np.abs(rev)) + 1e-9
mix = dry / (np.max(np.abs(dry)) + 1e-9) + rev * 0.45

mix = mix[:L]
mix = np.tanh(mix * 1.1)
mix /= np.max(np.abs(mix)) + 1e-9
fi = int(0.05 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(1.2 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
pcm = (mix * 0.9 * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("seconds", L / SR)
