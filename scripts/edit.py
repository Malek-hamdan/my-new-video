"""Beat-synced 1080x1920 Reel edit of the tee photos/videos."""
import subprocess, numpy as np, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.abspath(__file__))
U = "/root/.claude/uploads/1ff95042-5318-5b06-9104-1cf11ab4cc83"
W, H, FPS = 1080, 1920, 30
BEAT = 60 / 128
ANTON = f"{S}/fonts/anton.woff"
CAIRO = f"{S}/fonts/cairo.woff"


def u(prefix):
    return next(os.path.join(U, f) for f in os.listdir(U) if f.startswith(prefix))


ROT = {"498ddb2a": "transpose=2", "eb62075d": "transpose=1", "dcee6f91": "transpose=1", "e14a9610": "transpose=1"}

# (source, in-point seconds, beats, zoom (start,end), text key, punch/flash)
SEG = [
    ("34a57dc3", 0, 2, (1.0, 1.10), "hook", False),     # front flat photo
    ("8e944c83", 0.3, 2, (1.05, 1.15), "hook", False),  # front video
    ("e44f1726", 0, 2, (1.25, 1.0), "drop", True),      # DROP: back flat photo
    ("8de5edfe", 0.4, 1, (1.1, 1.2), None, True),
    ("07b34c2c", 0.2, 1, (1.1, 1.2), None, True),
    ("a19bf4ca", 0, 1, (1.15, 1.25), None, True),
    ("498ddb2a", 1.2, 1, (1.05, 1.15), None, True),
    ("9082dfc1", 1.8, 1, (1.05, 1.15), None, True),
    ("9f904b7c", 0, 1, (1.1, 1.2), None, True),
    ("dcee6f91", 1.0, 2, (1.0, 1.12), "raw", True),
    ("e14a9610", 1.0, 2, (1.0, 1.12), "raw", False),
    ("86f1866a", 0.3, 2, (1.05, 1.15), "raw2", True),
    ("f3d0a5b6", 0, 2, (1.0, 1.12), "raw2", False),
    ("6516da58", 0.5, 2, (1.05, 1.15), None, True),
    ("3157b740", 0.6, 2, (1.05, 1.12), None, True),
    ("2059ea0e", 0, 2, (1.0, 1.12), "front", True),
    ("eb62075d", 0.2, 2, (1.05, 1.15), "front", False),
    ("8398eb67", 0, 2, (1.1, 1.0), None, True),
    ("5172dbf4", 0.5, 2, (1.05, 1.15), None, True),
    ("2332a2d2", 0.5, 2, (1.05, 1.12), None, False),
    ("e44f1726", 0, 4, (1.0, 1.08), "end", True),        # end card
]


def font(path, size):
    return ImageFont.truetype(path, size)


def text_layer(lines):
    """lines: list of (text, fontpath, size, y, color). returns RGBA."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for txt, fp, size, y, col in lines:
        f = font(fp, size)
        kw = {"direction": "rtl", "language": "ar"} if fp == CAIRO else {}
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=6, **kw)
        x = (W - (bb[2] - bb[0])) // 2 - bb[0]
        # soft shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x, y + 8), txt, font=f, fill=(0, 0, 0, 200), **kw)
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(im)
        d.text((x, y), txt, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0, 255), **kw)
    return im


RED = (230, 30, 50, 255)
WHITE = (255, 255, 255, 255)
TEXTS = {
    "hook": [("WAIT FOR", ANTON, 150, 260, WHITE), ("THE BACK...", ANTON, 170, 420, RED),
             ("استنى لتشوف الضهر", CAIRO, 80, 640, WHITE)],
    "drop": [("SOLO", ANTON, 230, 1250, WHITE), ("LEVELING", ANTON, 230, 1480, RED)],
    "raw": [("DARK. RAW.", ANTON, 150, 1450, WHITE)],
    "raw2": [("DIFFERENT.", ANTON, 150, 1450, RED)],
    "front": [("ACID WASH", ANTON, 140, 1420, WHITE), ("CLEAN FRONT", ANTON, 90, 1590, WHITE)],
    "end": [("SOLO LEVELING", ANTON, 150, 1360, WHITE), ("ACID WASH TEE", ANTON, 110, 1540, RED)],
}
_cache = {}


def overlay(key):
    if key not in _cache:
        _cache[key] = np.asarray(text_layer(TEXTS[key])).astype(np.float32) / 255
    return _cache[key]


def cover(img):
    w, h = img.size
    s = max(W / w, H / h)
    img = img.resize((round(w * s), round(h * s)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def frames_for(src, t0, n):
    p = u(src)
    if p.endswith(".jpg"):
        base = cover(Image.open(p).convert("RGB"))
        return [base] * n
    vf = (ROT.get(src, "") + "," if src in ROT else "") + \
        f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0), "-i", p, "-frames:v", str(n), "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = [Image.fromarray(np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3))
          for i in range(len(raw) // (W * H * 3))]
    while len(fr) < n:
        fr.append(fr[-1])
    return fr


def zoom(img, z, dx=0, dy=0):
    cw, ch = W / z, H / z
    x0, y0 = (W - cw) / 2 + dx, (H - ch) / 2 + dy
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)


yy, xx = np.mgrid[0:H, 0:W]
VIG = 1 - 0.45 * np.clip(((xx - W / 2) / (W / 1.3)) ** 2 + ((yy - H / 2) / (H / 1.3)) ** 2, 0, 1)
VIG = VIG[..., None].astype(np.float32)


def grade(a):
    a = a / 255.0
    a = np.clip((a - 0.5) * 1.18 + 0.5, 0, 1)          # contrast
    lum = a.mean(-1, keepdims=True)
    a = lum + (a - lum) * 0.85                           # slight desat
    a = a * np.array([0.97, 0.99, 1.04], np.float32)     # cool tint
    return np.clip(a * VIG, 0, 1)


def main(out_path):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    t_beats = 0
    frame_idx = 0
    rng = np.random.default_rng(3)
    for si, (src, t0, beats, (z0, z1), tkey, punch) in enumerate(SEG):
        end_frame = round((t_beats + beats) * BEAT * FPS)
        n = end_frame - frame_idx
        frs = frames_for(src, t0, n)
        prev_key = SEG[si - 1][4] if si else None
        for i in range(n):
            p = i / max(1, n - 1)
            z = z0 + (z1 - z0) * (1 - (1 - p) ** 2)
            dx = dy = 0
            if punch and i < 6:                           # punch-in + shake on cut
                k = (6 - i) / 6
                z *= 1 + 0.12 * k
                dx, dy = rng.uniform(-25, 25, 2) * k
            a = grade(np.asarray(zoom(frs[i], z, dx, dy), np.float32))
            if punch and i < 4:                           # white flash
                a = a + (1 - a) * (0.85 if src == "e44f1726" and si == 2 else 0.45) * (1 - i / 4)
            if tkey:
                o = overlay(tkey)
                al = o[..., 3:4]
                if tkey != prev_key and i < 4:            # pop-in
                    al = al * (i + 1) / 4
                a = a * (1 - al) + o[..., :3] * al
            if si == len(SEG) - 1 and i > n - 12:         # fade out
                a *= (n - i) / 12
            enc.stdin.write((np.clip(a, 0, 1) * 255).astype(np.uint8).tobytes())
        frame_idx = end_frame
        t_beats += beats
        print(f"seg {si} {src} done", flush=True)
    enc.stdin.close()
    enc.wait()
    print("total beats", t_beats)


if __name__ == "__main__":
    main(sys.argv[1])
