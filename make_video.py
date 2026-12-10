#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cassette Orbit: render video.mp4 (60s vertical 720x1280, 24fps).

An 80s chrome cassette ("ORB-9") floats centred under pastel nebulae. Its
magnetic tape unwinds a little more every shot: the teal-pink tape ribbon
spirals out from the reels, wraps further around the cassette each stage,
and in the last seconds the ribbon's gold hook closes the ring around the
cassette. A small orbiter-bot circles and watches, its eye changing colour
with each stage. The camera never moves and the cassette never leaves the
centre safe area, so the central object is complete in every frame. Every
frame is painted by this program (Pillow + numpy); the soundtrack is
original synthesized pads with a bell arpeggio (AAC). No borrowed media.

Reproduce:  python3 make_video.py            (writes ./video.mp4)
Preview:    python3 make_video.py --stills DIR  (8 sampled frames)
"""
import argparse
import math
import os
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H, FPS, DUR = 720, 1280, 24, 60.0
CX, CY = 360, 620                      # cassette centre (locked safe area)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TEAL = (64, 224, 200)
TEAL_L = (190, 255, 240)
MAGENTA = (232, 116, 208)
PINK_L = (255, 205, 240)
GOLD = (255, 196, 84)
CHROME = (178, 196, 220)
CHROME_D = (92, 108, 140)
CHROME_L = (226, 238, 255)
DEEP = (18, 14, 42)
CREAM = (244, 224, 186)
LABEL = (36, 26, 78)

_rng = random.Random(7394)
_STARS = [(_rng.randrange(W), _rng.randrange(H), _rng.choice([1, 1, 2]))
          for _ in range(120)]


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def vgrad(top, bot):
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32)[None, None, :].astype(np.float32)
    b = np.array(bot, np.float32)[None, None, :].astype(np.float32)
    arr = (a * (1 - t) + b * t).astype(np.uint8)
    return Image.fromarray(np.repeat(arr, W, axis=1))


def sparse_stars(img, t):
    d = ImageDraw.Draw(img)
    tw = 0.75 + 0.25 * math.sin(t * 1.7)
    col = tuple(int(230 * tw) for _ in range(3))
    for x, y, r in _STARS:
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return img


def nebula(img, cx, cy, r, color, strength=90):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(5):
        rr = int(r * (0.55 + 0.11 * k))
        cc = tuple(min(255, int(c * strength / 100)) for c in color)
        d.ellipse([cx - rr, cy - rr // 2, cx + rr, cy + rr // 2], fill=cc)
    layer = layer.filter(ImageFilter.GaussianBlur(max(6, r * 0.35)))
    img.paste(ImageChops.screen(img, layer), (0, 0))
    return img


def lerpc(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))


def progress(t):
    """Unwind progress, strictly rising at every sheet sampling time.

    Deliberately NOT smoothstep-flat at the ends: p(56.25s) is still below
    the closed ring (p=1 only at t=60s), so the last two stills differ in
    ribbon coverage and hook position — no plateau like the parked Bloom.
    """
    x = min(1.0, max(0.0, t / DUR))
    return 0.05 + 0.95 * x


def tape_tip_angle(p):
    """Angle (rad) the free tape tip has swept around the cassette."""
    return -math.pi / 2 + p * math.pi * 2 * 1.12


def tape_radius(p, frac):
    """Spiral radius at fraction `frac` of the unwound tape (0 at reel)."""
    return 70 + 185 * min(1.0, frac / 0.85) * (0.35 + 0.65 * p)


def draw_tape(d, t, p):
    """The magnetic tape ribbon: teal core with magenta edge, spiral path.

    Drawn as short segments along the spiral so its coverage and tip
    position change in every stage. A gold hook marks the free tip; the
    hook reaches the start point only in the final seconds of the video.
    Width scales up with progress so late stills stay bold at 248px.
    """
    hook_span = p * math.pi * 2 * 1.12
    steps = max(2, int(90 * p))
    mag_w = int(16 + 10 * p)
    teal_w = int(9 + 7 * p)
    pts = []
    for k in range(steps + 1):
        frac = k / steps
        ang = -math.pi / 2 + frac * hook_span
        r = tape_radius(p, frac)
        sway = 6 * math.sin(t * 0.8 + frac * 9.0) * p
        pts.append((CX + (r + sway) * math.cos(ang),
                    CY + (r * 0.78 + sway * 0.5) * math.sin(ang)))
    # magenta under-ribbon for width, then teal top ribbon
    for (pts_w, col, wd) in ((pts, MAGENTA, mag_w), (pts, TEAL, teal_w)):
        for a, b in zip(pts_w, pts_w[1:]):
            d.line([a, b], fill=col, width=wd)
    # gold hook at the free tip
    tx, ty = pts[-1]
    d.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=GOLD,
              outline=(120, 84, 20), width=3)
    d.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(255, 244, 200))
    return pts


def draw_cassette(d, t, p):
    """The ORB-9 cassette body, centred and complete in every frame."""
    x0, y0, x1, y1 = CX - 150, CY - 95, CX + 150, CY + 95
    # body with chrome sheen
    d.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=CHROME,
                        outline=CHROME_L, width=5)
    d.rectangle([x0 + 14, y0 + 14, x1 - 14, y0 + 52], fill=CHROME_L)
    # label window
    d.rounded_rectangle([CX - 118, CY - 62, CX + 118, CY + 34], radius=12,
                        fill=LABEL, outline=GOLD, width=3)
    font = _font(SANS, 30)
    title = "ORB-9"
    bbox = d.textbbox((0, 0), title, font=font)
    d.text((CX - (bbox[2] - bbox[0]) // 2, CY - 58), title, font=font,
           fill=CREAM)
    # reels: tape wound on them shrinks as the ribbon unwinds (phase proof)
    wound = max(0.22, 1.0 - 0.78 * p)
    for sgn in (-1, 1):
        rx, ry, rr = CX + sgn * 62, CY - 8, 34
        d.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=(240, 244, 252),
                  outline=CHROME_D, width=3)
        tape_r = int(rr * wound)
        if tape_r > 4:
            d.ellipse([rx - tape_r, ry - tape_r, rx + tape_r, ry + tape_r],
                      fill=lerpc(TEAL, MAGENTA, p * 0.5))
        for k in range(6):
            a = math.radians(k * 60 + int(t * 20) % 60)
            d.line([(rx, ry),
                    (rx + int(rr * 0.8) * math.cos(a),
                     ry + int(rr * 0.8) * math.sin(a))],
                   fill=CHROME_D, width=4)
        d.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=GOLD)
    # screws + bottom trapezoid hint
    for sx, sy in ((x0 + 18, y0 + 18), (x1 - 18, y0 + 18),
                   (x0 + 18, y1 - 18), (x1 - 18, y1 - 18)):
        d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=CHROME_D)
    d.polygon([(CX - 80, y1), (CX + 80, y1), (CX + 55, y1 - 26),
               (CX - 55, y1 - 26)], fill=CHROME_L)


def draw_bot(d, t, p):
    """Orbiter-bot companion: circles the cassette, eye by stage."""
    ang = t * 0.45 + 2.4
    bx = CX + int(272 * math.cos(ang))
    by = CY + int(150 * math.sin(ang)) - 30
    r = 34
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=CHROME_L,
              outline=CHROME_D, width=4)
    d.ellipse([bx - r - 10, by - 8, bx - r + 4, by + 8], fill=GOLD)
    d.ellipse([bx + r - 4, by - 8, bx + r + 10, by + 8], fill=GOLD)
    eye_cols = [TEAL, TEAL_L, MAGENTA, GOLD, PINK_L, TEAL, MAGENTA, GOLD]
    stage = min(7, int(p * 8))
    d.ellipse([bx - 12, by - 12, bx + 12, by + 12], fill=eye_cols[stage])
    d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(20, 20, 40))
    d.line([(bx, by - r), (bx + 6, by - r - 22)], fill=CHROME_D, width=4)
    d.ellipse([bx + 1, by - r - 30, bx + 11, by - r - 20],
              fill=eye_cols[stage])


def draw_plaque(d, p):
    """Short plaque at the foot; stage word follows the unwind."""
    words = ["ORB-9 TAPE OUT", "TAPE FRY", "UNWIND", "ORBIT HALF",
             "SPIRAL", "RING NEAR", "HOOK NEARS", "RING CLOSES"]
    stage = min(7, int(p * 8))
    w = 440
    x0, y0 = (W - w) // 2, H - 150
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 64], radius=14,
                        fill=(24, 18, 54), outline=GOLD, width=3)
    font = _font(SERIF, 34)
    txt = words[stage]
    bbox = d.textbbox((0, 0), txt, font=font)
    tw = bbox[2] - bbox[0]
    d.text((x0 + (w - tw) // 2, y0 + 14), txt, font=font, fill=CREAM)


def frame(t):
    """Paint one frame at time t (seconds). Camera is always static."""
    p = progress(t)
    img = vgrad((26, 18, 64), (10, 26, 58))
    # brighter, tighter nebula so every still reads as one finished shot
    img = nebula(img, 180, 300, 240, (190, 110, 240), 95)
    img = nebula(img, 560, 980, 260, (50, 210, 220), 85)
    img = nebula(img, 360, 640, 300, (255, 140, 220), 65)
    img = sparse_stars(img, t)
    d = ImageDraw.Draw(img)
    font = _font(SERIF, 44)
    title = "CASSETTE ORBIT"
    bbox = d.textbbox((0, 0), title, font=font)
    d.text(((W - (bbox[2] - bbox[0])) // 2, 54), title, font=font,
           fill=CREAM)
    # tape behind the cassette first (far side of the spiral), then body,
    # then the bot in front. The cassette renders after the tape so the
    # body always occludes the ribbon centre cleanly.
    draw_tape(d, t, p)
    draw_cassette(d, t, p)
    # redraw the near arc of tape over the cassette edge for depth
    hook_span = p * math.pi * 2 * 1.12
    steps = max(2, int(90 * p))
    near_pts = []
    for k in range(steps + 1):
        frac = k / steps
        if frac < 0.45:
            continue
        ang = -math.pi / 2 + frac * hook_span
        r = tape_radius(p, frac)
        sway = 6 * math.sin(t * 0.8 + frac * 9.0) * p
        near_pts.append((CX + (r + sway) * math.cos(ang),
                         CY + (r * 0.78 + sway * 0.5) * math.sin(ang)))
    for a, b in zip(near_pts, near_pts[1:]):
        d.line([a, b], fill=MAGENTA, width=int(16 + 10 * p))
        d.line([a, b], fill=TEAL, width=int(9 + 7 * p))
    if near_pts:
        tx, ty = near_pts[-1]
        d.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=GOLD,
                  outline=(120, 84, 20), width=3)
    draw_bot(d, t, p)
    draw_plaque(d, p)
    return img


def synth_audio(path, dur=DUR, sr=44100):
    """Original New Age pads + bell arpeggio, written as WAV for ffmpeg."""
    import wave
    n = int(dur * sr)
    out = np.zeros(n, dtype=np.float32)
    chords = [[220.0, 277.18, 329.63], [174.61, 220.0, 261.63],
              [196.0, 246.94, 293.66], [220.0, 277.18, 329.63]]
    seg = dur / 4.0
    for c in range(4):
        s0 = int(c * seg * sr)
        s1 = min(n, int((c + 1) * seg * sr))
        tt = np.arange(s1 - s0) / sr
        env = np.minimum(1.0, tt / 2.0) * np.exp(-tt * 0.06)
        for fr in chords[c]:
            out[s0:s1] += (0.11 * np.sin(2 * np.pi * fr * tt)
                           + 0.05 * np.sin(2 * np.pi * fr * 2 * tt)) * env
    notes = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5]
    for k, fr in enumerate(notes):
        start = 4.0 + k * 6.5
        s0 = int(start * sr)
        ln = int(4.0 * sr)
        s1 = min(n, s0 + ln)
        tt = np.arange(s1 - s0) / sr
        amp = 0.10 + 0.05 * (k / 7.0)
        out[s0:s1] += amp * (np.sin(2 * np.pi * fr * tt)
                             + 0.4 * np.sin(2 * np.pi * fr * 2.76 * tt)) * np.exp(-tt * 1.4)
    out = np.clip(out, -0.9, 0.9)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((out * 32767).astype("<i2").tobytes())
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default=None,
                    help="write 8 sampled stills to DIR and exit")
    ap.add_argument("--out", default="video.mp4")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if args.stills:
        os.makedirs(args.stills, exist_ok=True)
        for i in range(8):
            t = (i + 0.5) * DUR / 8
            frame(t).save(os.path.join(args.stills, f"still-{i}.png"))
        print(f"stills in {args.stills}")
        return
    wav = os.path.join(here, "_sound.wav")
    synth_audio(wav)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
           "-crf", "20", "-c:a", "aac", "-b:a", "128k",
           "-shortest", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for k in range(int(DUR * FPS)):
            t = k / FPS
            proc.stdin.write(frame(t).tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed rc={proc.returncode}")
    os.remove(wav)
    print(args.out)


if __name__ == "__main__":
    main()
