"""Slow cinematic Reel: no text, 0.5x slow-mo, dissolves, synced to epic.wav (90 BPM, 40 beats)."""
import subprocess, numpy as np, sys, os
from PIL import Image

U = "/root/.claude/uploads/1ff95042-5318-5b06-9104-1cf11ab4cc83"
W, H, FPS = 1080, 1920, 30
BEAT = 60 / 90
ROT = {"498ddb2a": "transpose=2", "eb62075d": "transpose=1", "dcee6f91": "transpose=1", "e14a9610": "transpose=1"}

# (src, in-point s, beats, zoom start, zoom end, pan_x px over clip, dissolve-in frames, flash)
SEG = [
    ("8de5edfe", 0.3, 4, 1.25, 1.40, 0, 0, False),     # hook: red-eyed face, slow push (fade from black)
    ("498ddb2a", 0.8, 4, 1.05, 1.15, 0, 12, False),
    ("dcee6f91", 0.6, 4, 1.10, 1.02, 0, 12, False),
    ("e14a9610", 0.8, 4, 1.02, 1.12, 0, 12, False),
    ("e44f1726", 0, 2, 1.22, 1.08, 0, 0, True),        # DROP: full back
    ("86f1866a", 0.3, 2, 1.05, 1.12, 0, 4, False),
    ("9082dfc1", 1.6, 2, 1.05, 1.12, 0, 4, False),
    ("a19bf4ca", 0, 2, 1.10, 1.20, 0, 0, True),
    ("3157b740", 0.4, 2, 1.05, 1.12, 0, 4, False),
    ("f3d0a5b6", 0, 2, 1.08, 1.18, 0, 4, False),
    ("34a57dc3", 0, 2, 1.00, 1.10, 0, 0, True),        # front
    ("8398eb67", 0, 2, 1.12, 1.04, 0, 4, False),
    ("9f904b7c", 0, 8, 1.18, 1.00, 0, 10, True),       # final hero shot, slow pull-out
]


def u(prefix):
    return next(os.path.join(U, f) for f in os.listdir(U) if f.startswith(prefix))


def cover(img):
    w, h = img.size
    s = max(W / w, H / h)
    img = img.resize((round(w * s), round(h * s)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def frames_for(src, t0, n):
    p = u(src)
    if p.endswith(".jpg"):
        return [cover(Image.open(p).convert("RGB"))] * n
    # read at 60 fps and play every frame at 30 fps -> 0.5x slow motion
    vf = (ROT[src] + "," if src in ROT else "") + \
        f"fps=60,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", p, "-frames:v", str(n), "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    sz = W * H * 3
    fr = [Image.fromarray(np.frombuffer(raw[i * sz:(i + 1) * sz], np.uint8).reshape(H, W, 3))
          for i in range(len(raw) // sz)]
    if len(fr) < n:  # not enough source: ping-pong
        base = fr[:]
        while len(fr) < n:
            fr += base[::-1][1:] + base[1:]
        fr = fr[:n]
    return fr


def zoom(img, z, dx=0.0, dy=0.0):
    cw, ch = W / z, H / z
    x0, y0 = (W - cw) / 2 + dx, (H - ch) / 2 + dy
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)


yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.55 * np.clip(((xx - W / 2) / (W / 1.25)) ** 2 + ((yy - H / 2) / (H / 1.25)) ** 2, 0, 1))[..., None].astype(np.float32)
rng = np.random.default_rng(5)


def grade(a):
    a = a / 255.0
    a = np.clip((a - 0.5) * 1.22 + 0.5, 0, 1)
    lum = a.mean(-1, keepdims=True)
    a = lum + (a - lum) * 0.8
    # teal shadows, neutral highlights
    a = a + (1 - lum) * np.array([-0.025, 0.0, 0.035], np.float32)
    a = a * VIG
    a = a + rng.normal(0, 0.012, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)  # grain
    return np.clip(a, 0, 1)


def ease(p):
    return 0.5 - 0.5 * np.cos(np.pi * p)


def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    beats = 0
    fidx = 0
    held = []  # tail frames of previous segment for dissolves
    for si, (src, t0, nb, z0, z1, pan, xin, flash) in enumerate(SEG):
        end = round((beats + nb) * BEAT * FPS)
        n = end - fidx
        nxt = SEG[si + 1][6] if si + 1 < len(SEG) else 0
        total = n + nxt  # render extra frames for the next dissolve
        frs = frames_for(src, t0, total)
        new_held = []
        for i in range(total):
            p = i / max(1, total - 1)
            z = z0 + (z1 - z0) * ease(p)
            a = grade(np.asarray(zoom(frs[i], z, pan * (p - 0.5)), np.float32))
            if flash and i < 8:
                a = a + (1 - a) * 0.7 * (1 - i / 8) ** 2
            if i >= n:
                new_held.append(a.astype(np.float16))
                continue
            if i < min(xin, len(held)):
                w = ease((i + 1) / (xin + 1))
                a = held[i].astype(np.float32) * (1 - w) + a * w
            if si == 0 and i < 10:
                a = a * ((i + 1) / 10)
            if si == len(SEG) - 1 and i >= n - 30:
                a = a * (1 - (i - (n - 30) + 1) / 30)
            enc.stdin.write((np.clip(a, 0, 1) * 255).astype(np.uint8).tobytes())
        frs = None
        held = new_held
        fidx = end
        beats += nb
        print(f"seg {si} {src}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("beats", beats)


if __name__ == "__main__":
    main(sys.argv[1])
