#!/usr/bin/env python3
"""Generate Plymouth themes (frames + .plymouth + .script) and preview GIFs.

Usage: python3 generate.py <out_dir> [theme ...] [matrix]

Themes: glitch, qi, sun, sunglitch, datamosh, neon, rain, terminal, rainterm,
rainlog (rain + scrolling log), rainlaika (Laika heart monitor, Soviet rain,
14.4s loop).
Add "matrix" to render the sunburst variants in the green palette.
Add "wallpaper" to render them on the design system's secondary background
instead of black, for the animated Hyprland wallpaper (see wallpaper.sh).
Add "crt-tiles", "crt-warmup", "fade" or "short" to change the sunburst intro
(default: crt-bands, a faulty CRT powering on in flickering bands).
"""
import math
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
SIZE = 560          # final frame size (px)
SS = 2              # supersampling factor
BG = (0x00, 0x00, 0x00)  # black, so the black screens before and after the splash match it
WALLPAPER_BG = (0x1C, 0x1C, 0x24)  # --secondary-background in documentation/design.css
RED = (0xFF, 0x6B, 0x6B)
DEEP_RED = (0x89, 0x30, 0x34)
GREEN = (0x24, 0xBD, 0x5C)
CYAN = (0x36, 0xD6, 0xC3)
YELLOW = (0xF9, 0xC8, 0x59)
CJK_FONT = "/usr/share/fonts/noto-cjk/NotoSansCJK-Black.ttc"

# colour roles used by the sunburst / rain / terminal themes
PALETTES = {
    "red": dict(
        RAY=RED, RAY_DEEP=DEEP_RED, STAR=YELLOW, SPLIT_A=RED, SPLIT_B=CYAN,
        RAIN_HEAD=(0xE8, 0xFF, 0xFB), RAIN_NEAR=CYAN, RAIN_TAIL=RED,
        TERM_TEXT=GREEN, TERM_LINE=RED, TERM_ACTIVE=YELLOW,
    ),
    "matrix": dict(
        RAY=(0x24, 0xBD, 0x5C), RAY_DEEP=(0x1B, 0x4E, 0x2A), STAR=(0xB8, 0xF2, 0x38),
        SPLIT_A=(0xFF, 0x6B, 0xCD), SPLIT_B=CYAN,
        RAIN_HEAD=(0xEC, 0xFF, 0xE4), RAIN_NEAR=(0xAE, 0xE2, 0x9E), RAIN_TAIL=(0x24, 0xBD, 0x5C),
        TERM_TEXT=(0xAE, 0xE2, 0x9E), TERM_LINE=(0x24, 0xBD, 0x5C), TERM_ACTIVE=(0xB8, 0xF2, 0x38),
    ),
}
PALETTE_NAME = "red"
globals().update(PALETTES["red"])


def use_palette(name):
    global PALETTE_NAME
    PALETTE_NAME = name
    globals().update(PALETTES[name])


# ---------- helpers ----------

def star_points(cx, cy, r_out, rot=-90.0):
    r_in = r_out * 0.382
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def down(img):
    return img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def solid(color, mask):
    """RGBA image of `color` using `mask` (L) as alpha."""
    img = Image.new("RGBA", mask.size, color + (0,))
    img.putalpha(mask)
    return img


def scale_alpha(img, k):
    if k >= 1:
        return img
    a = img.getchannel("A").point(lambda v: int(v * max(k, 0)))
    out = img.copy()
    out.putalpha(a)
    return out


def glow(img, radii=((8, 1.0), (26, 0.8))):
    """Content with soft glow layers behind it."""
    base = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for r, k in radii:
        g = img.filter(ImageFilter.GaussianBlur(r))
        base = Image.alpha_composite(base, scale_alpha(g, k))
    return Image.alpha_composite(base, img)


def scanlines(img, offset=0, period=4, strength=0.45):
    w, h = img.size
    m = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(m)
    dark = int(255 * (1 - strength))
    for y in range(offset % period, h, period):
        d.line([(0, y), (w, y)], fill=dark)
    out = img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel("A"), m))
    return out


def tint(mask, color, dx=0, dy=0):
    layer = solid(color, mask)
    shifted = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    shifted.paste(layer, (dx, dy), layer)
    return shifted


def glitch_frame(img, rng, amount):
    """Glitch for a whole frame: shift the R and B channels apart and displace
    slices. Unlike glitch() it adds no tinted copies, so soft see-through areas
    (rays, glow, fades) keep their brightness. amount 0..1"""
    if amount <= 0:
        return img
    r, g, b, a = img.split()
    split = int(2 + 10 * amount)
    out = Image.merge("RGBA", (ImageChops.offset(r, split, 0), g,
                               ImageChops.offset(b, -split, 0), a))
    return slices(out, rng, amount)


def glitch(img, rng, amount):
    """RGB split + displaced horizontal slices, for a single shape. amount 0..1"""
    if amount <= 0:
        return img
    a = img.getchannel("A")
    split = int(4 + 14 * amount)
    red = tint(a, SPLIT_A, split, 0)
    cyan = tint(a, SPLIT_B, -split, 0)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out = Image.alpha_composite(out, scale_alpha(cyan, 0.75))
    out = Image.alpha_composite(out, scale_alpha(red, 0.75))
    out = Image.alpha_composite(out, img)
    return slices(out, rng, amount)


def slices(out, rng, amount):
    w, h = out.size
    for _ in range(int(2 + 7 * amount)):
        y0 = rng.randint(0, h - 10)
        bh = rng.randint(4, int(10 + 40 * amount))
        dx = rng.randint(-int(10 + 60 * amount), int(10 + 60 * amount))
        band = out.crop((0, y0, w, min(h, y0 + bh)))
        clear = Image.new("RGBA", band.size, (0, 0, 0, 0))
        out.paste(clear, (0, y0))
        out.paste(band, (dx, y0))
    return out


def compact(im, bg):
    """Flatten onto the background colour and dither to 256 colours.

    The background is a solid colour, so frames don't need alpha. Dithering
    keeps the soft glows smooth and makes each frame ~6x smaller.
    """
    flat = Image.new("RGBA", im.size, bg + (255,))
    flat.alpha_composite(im)
    return flat.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT,
                                        dither=Image.Dither.FLOYDSTEINBERG)


def save_theme(name, title, desc, intro, loop, bg=None):
    bg = bg or BG
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.png"):
        f.unlink()
    for prefix, frames in (("intro", intro), ("loop", loop)):
        for i, im in enumerate(frames):
            compact(im, bg).save(d / f"{prefix}-{i}.png", optimize=True)
    r, g, b = (c / 255 for c in bg)
    (d / f"{name}.plymouth").write_text(
        f"""[Plymouth Theme]
Name={title}
Description={desc}
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/{name}
ScriptFile=/usr/share/plymouth/themes/{name}/{name}.script
"""
    )
    (d / f"{name}.script").write_text(
        f"""# {title} - generated by generate.py
Window.SetBackgroundTopColor({r:.4f}, {g:.4f}, {b:.4f});
Window.SetBackgroundBottomColor({r:.4f}, {g:.4f}, {b:.4f});

INTRO = {len(intro)};
LOOP = {len(loop)};

# only the first frame loads up front, the rest load the first time they
# show, so the background is on screen right away instead of after all frames
intro[0] = Image("intro-0.png");

fun frame (kind, i)
{{
  if (kind == "intro")
  {{
    if (!global.intro[i])
      global.intro[i] = Image("intro-" + i + ".png");
    return global.intro[i];
  }}
  if (!global.loop[i])
    global.loop[i] = Image("loop-" + i + ".png");
  return global.loop[i];
}}

sprite = Sprite(intro[0]);
sprite.SetX(Window.GetX() + Window.GetWidth() / 2 - intro[0].GetWidth() / 2);
sprite.SetY(Window.GetY() + Window.GetHeight() / 2 - intro[0].GetHeight() / 2);

tick = 0;

# refresh runs at 50 Hz, frames advance every 2 ticks (25 fps)
fun refresh_callback ()
{{
  f = Math.Int(tick / 2);
  if (f < INTRO)
    sprite.SetImage(frame("intro", f));
  else
  {{
    n = f - INTRO;
    sprite.SetImage(frame("loop", n - Math.Int(n / LOOP) * LOOP));
  }}
  tick++;
}}

Plymouth.SetRefreshFunction(refresh_callback);
"""
    )
    preview(name, intro, loop, bg)


def preview(name, intro, loop, bg):
    """Preview GIF: intro once, loop three times, on the background color."""
    tmp = OUT / "_preview" / name
    tmp.mkdir(parents=True, exist_ok=True)
    for f in tmp.glob("*.png"):
        f.unlink()
    seq = intro + loop * 3
    pad = 60
    for i, im in enumerate(seq):
        canvas = Image.new("RGBA", (SIZE + pad * 2, SIZE + pad * 2), bg + (255,))
        canvas.alpha_composite(im, (pad, pad))
        canvas.convert("RGB").save(tmp / f"{i:04d}.png")
    gif = OUT / f"preview-{name}.gif"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-i", str(tmp / "%04d.png"),
         "-vf", "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a",
         "-loop", "0", str(gif)],
        check=True,
    )


# ---------- theme 1: red star + glitch ----------

def star_layer(scale=1.0, color=RED):
    S = SIZE * SS
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).polygon(star_points(S / 2, S / 2 + S * 0.02, S * 0.30 * scale), fill=255)
    return down(solid(color, m))


def theme_glitch_star():
    star = star_layer()
    intro, loop = [], []
    n_intro = 36
    for i in range(n_intro):
        rng = random.Random(1000 + i)
        t = i / (n_intro - 1)
        # flicker on: random visibility early, steady at end
        vis = t > 0.75 or rng.random() < 0.25 + 0.7 * t
        frame = star if vis else Image.new("RGBA", star.size, (0, 0, 0, 0))
        frame = scale_alpha(frame, 0.35 + 0.65 * t)
        frame = glitch(frame, rng, (1 - t) ** 1.3)
        frame = glow(frame, ((10, 0.9 * t), (34, 0.7 * t)))
        intro.append(scanlines(frame, offset=i))
    n_loop = 50
    for i in range(n_loop):
        rng = random.Random(5000 + i)
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * i / n_loop)
        frame = star
        burst = 0.55 if i in (31, 32) else (0.25 if i in (30, 33) else 0)
        frame = glitch(frame, rng, burst)
        frame = glow(frame, ((10, 0.6 + 0.4 * pulse), (34, 0.45 + 0.45 * pulse)))
        loop.append(scanlines(frame, offset=i))
    save_theme("red-star-glitch", "Red Star Glitch",
               "Red star that glitches in, with scanlines and a pulsing glow", intro, loop)


# ---------- theme 2: neon 启 drawn stroke by stroke ----------

def glyph_components(ch, font_size):
    S = SIZE * SS
    font = ImageFont.truetype(CJK_FONT, font_size * SS, index=2)  # index 2 = SC
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    l, t, r, b = d.textbbox((0, 0), ch, font=font)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), ch, font=font, fill=255)
    m = m.point(lambda v: 255 if v > 110 else 0)
    # label connected components with floodfill
    lab = m.copy()
    px = lab.load()
    comps = []
    k = 1
    for y in range(0, S, 2):
        for x in range(0, S, 2):
            if px[x, y] == 255:
                ImageDraw.floodfill(lab, (x, y), k)
                cm = lab.point(lambda v, k=k: 255 if v == k else 0)
                comps.append(cm)
                k += 1
                if k >= 255:
                    raise RuntimeError("too many components")
    comps = [c for c in comps if c.getbbox() and
             (c.getbbox()[2] - c.getbbox()[0]) * (c.getbbox()[3] - c.getbbox()[1]) > 200]
    comps.sort(key=lambda c: (c.getbbox()[1] // 40, c.getbbox()[0]))
    return m, comps


def wipe_mask(comp, t):
    """Reveal part of a component along its long axis. Returns (revealed, edge)."""
    S = comp.size[0]
    x0, y0, x1, y1 = comp.getbbox()
    w, h = x1 - x0, y1 - y0
    grad = Image.linear_gradient("L")  # black top -> white bottom
    if w > h * 1.3:
        grad = grad.rotate(90, expand=True).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    grad = grad.resize((w, h))
    full = Image.new("L", (S, S), 255)
    full.paste(grad, (x0, y0))
    cut = int(t * 255)
    revealed = ImageChops.multiply(comp, full.point(lambda v: 255 if v <= cut else 0))
    edge = ImageChops.multiply(comp, full.point(lambda v: 255 if cut - 18 < v <= cut else 0))
    return revealed, edge


def neon(mask_ss, core=(0xFF, 0xB4, 0xB4), color=RED, k=1.0):
    m = mask_ss.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    body = solid(color, m)
    inner = solid(core, m.filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(2)))
    img = Image.alpha_composite(body, scale_alpha(inner, 0.7))
    return glow(img, ((6, 1.0 * k), (18, 0.9 * k), (44, 0.6 * k)))


def theme_neon_qi():
    full, comps = glyph_components("启", 300)
    S = SIZE * SS
    per = 12
    intro = []
    done = Image.new("L", (S, S), 0)
    for ci, comp in enumerate(comps):
        for j in range(per):
            t = (j + 1) / per
            rev, edge = wipe_mask(comp, t)
            mask = ImageChops.lighter(done, rev)
            frame = neon(mask, k=0.55)
            tip = solid((0xFF, 0xFF, 0xFF), edge.resize((SIZE, SIZE), Image.Resampling.LANCZOS))
            frame = Image.alpha_composite(frame, glow(tip, ((5, 1.0),)))
            intro.append(frame)
        done = ImageChops.lighter(done, comp)
    # power-on flash
    for k in (1.6, 1.3, 0.4, 1.4, 1.1):
        intro.append(neon(full, k=k))
    n_loop = 50
    loop = []
    for i in range(n_loop):
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * i / n_loop)
        k = 0.85 + 0.35 * pulse
        if i in (37, 39):   # neon buzz flicker
            k = 0.35
        loop.append(neon(full, k=k))
    save_theme("neon-qi", "Neon Qi",
               "Neon red 启 (start) drawn stroke by stroke, then a humming glow", intro, loop)


# ---------- theme 3: propaganda sunburst ----------

def sunburst(angle, reach):
    S = SIZE * SS
    c = S / 2
    rays = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(rays)
    n = 16
    R = S * 0.75 * reach
    for i in range(n):
        a0 = math.radians(angle + i * 360 / n)
        a1 = math.radians(angle + i * 360 / n + 360 / n / 2)
        d.polygon([(c, c), (c + R * math.cos(a0), c + R * math.sin(a0)),
                   (c + R * math.cos(a1), c + R * math.sin(a1))], fill=255)
    # radial fade so rays melt into the background
    fade = Image.new("L", (S, S), 0)  # 255 centre -> 0 at 48% of the size
    fd = ImageDraw.Draw(fade)
    steps = 120
    for k in range(steps, 0, -1):
        rr = S * 0.48 * k / steps
        v = int(255 * (1 - (k / steps) ** 2))
        fd.ellipse([c - rr, c - rr, c + rr, c + rr], fill=v)
    rays = ImageChops.multiply(rays, fade)
    rays = rays.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    base = solid(RAY_DEEP, fade.resize((SIZE, SIZE)).point(lambda v: int(v * 0.55)))
    return Image.alpha_composite(base, scale_alpha(solid(RAY, rays), 0.55))


def theme_sunburst():
    n_intro = 24
    period = 360 / 16
    n_loop = 60
    intro = []
    for i in range(n_intro):
        t = (i + 1) / n_intro
        e = 1 - (1 - t) ** 3
        frame = sunburst(-period * (n_intro - i) / n_loop, 0.2 + 0.8 * e)
        star = star_layer(scale=0.55 * e + 0.05, color=YELLOW)
        frame = Image.alpha_composite(frame, glow(star, ((8, 0.8), (24, 0.5))))
        intro.append(frame)
    loop = []
    star = glow(star_layer(scale=0.6, color=YELLOW), ((8, 0.8), (24, 0.5)))
    for i in range(n_loop):
        frame = sunburst(period * i / n_loop, 1.0)
        loop.append(Image.alpha_composite(frame, star))
    save_theme("red-sunburst", "Red Sunburst",
               "Poster-style red sunburst rotating behind a gold star", intro, loop)


# ---------- theme 4: sunburst + glitch / cyberpunk ----------

def hud_ring(angle, alpha=1.0):
    """Thin cyan ring: dashed outer ring, ticks, and a solid inner ring."""
    S = SIZE * SS
    c = S / 2
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    r1 = S * 0.36
    n = 24
    for i in range(n):
        a0 = angle + i * 360 / n
        d.arc([c - r1, c - r1, c + r1, c + r1], a0, a0 + 360 / n * 0.55, fill=255, width=4 * SS)
    r2 = S * 0.33
    d.ellipse([c - r2, c - r2, c + r2, c + r2], outline=150, width=1 * SS)
    for i in range(4):  # four bright brackets
        a0 = -angle * 0.5 + i * 90 - 8
        r3 = S * 0.395
        d.arc([c - r3, c - r3, c + r3, c + r3], a0, a0 + 16, fill=255, width=3 * SS)
    m = m.resize((SIZE, SIZE), Image.Resampling.LANCZOS).point(lambda v: int(v * alpha))
    return glow(solid(CYAN, m), ((4, 0.9),))


def theme_sunburst_glitch():
    period = 360 / 16
    n_intro, n_loop = 32, 60
    gold = star_layer(scale=0.6, color=YELLOW)
    intro = []
    for i in range(n_intro):
        rng = random.Random(9000 + i)
        t = (i + 1) / n_intro
        e = 1 - (1 - t) ** 3
        frame = sunburst(-period * (n_intro - i) / n_loop, 0.2 + 0.8 * e)
        frame = Image.alpha_composite(frame, hud_ring(15 * (n_intro - i) / n_loop, alpha=e))
        vis = t > 0.7 or rng.random() < 0.3 + 0.7 * t
        star = gold if vis else Image.new("RGBA", gold.size, (0, 0, 0, 0))
        star = glitch(scale_alpha(star, 0.4 + 0.6 * t), rng, (1 - t) ** 1.2)
        frame = Image.alpha_composite(frame, glow(star, ((8, 0.8 * t), (24, 0.5 * t))))
        frame = glitch_frame(frame, rng, 0.35 * (1 - t))
        intro.append(scanlines(frame, offset=i, strength=0.3))
    loop = []
    bursts = {18: 0.3, 19: 0.6, 20: 0.25, 44: 0.5, 45: 0.2}
    for i in range(n_loop):
        rng = random.Random(12000 + i)
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * i / n_loop)
        frame = sunburst(period * i / n_loop, 1.0)
        # ring turns against the rays, one dash period per loop (seamless)
        frame = Image.alpha_composite(frame, hud_ring(-15 * i / n_loop))
        b = bursts.get(i, 0)
        star = glitch(gold, rng, b)
        frame = Image.alpha_composite(frame, glow(star, ((8, 0.6 + 0.4 * pulse), (24, 0.35 + 0.35 * pulse))))
        if b:
            frame = glitch_frame(frame, rng, b * 0.6)
        loop.append(scanlines(frame, offset=i, strength=0.3))
    save_theme("red-sunburst-glitch", "Red Sunburst Glitch",
               "Red sunburst with a cyan HUD ring, scanlines and a glitching gold star", intro, loop)


# ---------- sunburst variants without the HUD ring ----------

MAGENTA = (0xFF, 0x6B, 0xCD)
CJK_BOLD = "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"


def cjk_font(size, family="Noto Sans Mono CJK SC"):
    for idx in range(12):
        try:
            f = ImageFont.truetype(CJK_BOLD, size, index=idx)
        except OSError:
            break
        if f.getname()[0] == family:
            return f
    raise RuntimeError(f"{family} not found")


def circle_fade(radius_frac=0.48):
    S = SIZE
    c = S / 2
    fade = Image.new("L", (S, S), 0)
    fd = ImageDraw.Draw(fade)
    steps = 80
    for k in range(steps, 0, -1):
        rr = S * radius_frac * k / steps
        fd.ellipse([c - rr, c - rr, c + rr, c + rr], fill=int(255 * (1 - (k / steps) ** 2)))
    return fade


def vhs_band(img, y, h=34, shift=14):
    out = img.copy()
    y0, y1 = max(0, int(y)), min(SIZE, int(y + h))
    if y1 <= y0:
        return out
    for yy in range(y0, y1, 2):
        k = math.sin(math.pi * (yy - y) / h)
        row = img.crop((0, yy, SIZE, yy + 2))
        out.paste(Image.new("RGBA", row.size, (0, 0, 0, 0)), (0, yy))
        out.paste(row, (int(shift * k), yy))
    light = Image.new("RGBA", (SIZE, y1 - y0), (255, 255, 255, 22))
    out.alpha_composite(light, (0, y0))
    return out


def corrupt_blocks(img, rng, n):
    out = img.copy()
    for _ in range(n):
        w, h = rng.randint(30, 140), rng.randint(6, 26)
        x, y = rng.randint(60, SIZE - 200), rng.randint(60, SIZE - 100)
        block = img.crop((x, y, x + w, y + h))
        if rng.random() < 0.5:
            block = Image.merge("RGBA", (block.getchannel("B"), block.getchannel("R"),
                                         block.getchannel("G"), block.getchannel("A")))
        out.paste(block, (x + rng.randint(-60, 60), y + rng.randint(-10, 10)))
    return out


def neon_rays(angle, reach, n=32):
    S = SIZE * SS
    c = S / 2
    m1 = Image.new("L", (S, S), 0)
    m2 = Image.new("L", (S, S), 0)
    R = S * 0.5 * reach
    r0 = S * 0.20
    for i in range(n):
        a = math.radians(angle + i * 360 / n)
        m = m1 if i % 2 == 0 else m2
        ImageDraw.Draw(m).line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                                (c + R * math.cos(a), c + R * math.sin(a))], fill=255, width=3 * SS)
    fade = circle_fade()
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for m, col in ((m1, RED), (m2, MAGENTA)):
        m = ImageChops.multiply(m.resize((SIZE, SIZE), Image.Resampling.LANCZOS), fade)
        out = Image.alpha_composite(out, solid(col, m))
    return glow(out, ((5, 1.0), (14, 0.6)))


def neon_star(scale=0.6):
    S = SIZE * SS
    pts = star_points(S / 2, S / 2 + S * 0.02, S * 0.30 * scale)
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for col, dx in ((CYAN, -3), (MAGENTA, 3), ((0xFF, 0xE8, 0xF4), 0)):
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).line(pts + [pts[0]], fill=255, width=5 * SS, joint="curve")
        m = m.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        layer = solid(col, m)
        shifted = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        shifted.paste(layer, (dx, 0), layer)
        out = Image.alpha_composite(out, scale_alpha(shifted, 0.9))
    fill = Image.new("L", (S, S), 0)
    ImageDraw.Draw(fill).polygon(pts, fill=255)
    fill = solid(BG, fill.resize((SIZE, SIZE), Image.Resampling.LANCZOS))
    return Image.alpha_composite(fill, glow(out, ((6, 1.0), (20, 0.7))))


# The rain's text, split where the words break. Every pass of a column drops
# the next piece, so a column reads a phrase a piece at a time. The pieces are
# all 3 to 6 characters long and none appears twice.
RAIN_PHRASES = (
    # The Communist Manifesto
    # a spectre is haunting Europe, the spectre of communism
    "一个幽灵 共产主义 的幽灵 在欧洲游荡",
    # the history of all society until now is the history of class struggles
    "至今一切 社会的历史 都是阶级斗争 的历史",
    # what the bourgeoisie produces above all are its own gravediggers
    "资产阶级首先 生产的 是它自身 的掘墓人",
    # the fall of the bourgeoisie and the victory of the proletariat are equally inevitable
    "资产阶级的 灭亡和 无产阶级的 胜利是同样 不可避免的",
    # the proletarians have nothing to lose but their chains, they have a world to win
    "无产者 在这个革命中 失去的 只是锁链 他们获得的 将是整个世界",
    # workers of the world, unite
    "全世界无产者 联合起来",
    # Mao
    # a single spark can start a prairie fire
    "星星之火 可以燎原",
    # serve the people
    "为人民服务",
    # political power grows out of the barrel of a gun
    "枪杆子里面 出政权",
    # all reactionaries are paper tigers
    "一切反动派 都是纸老虎",
    # let a hundred flowers bloom, let a hundred schools of thought contend
    "百花齐放 百家争鸣",
    # the people, and the people alone, are the force that makes world history
    "人民只有人民 才是创造 世界历史 的动力",
    # sacrifice brings bold resolve, we dare to make sun and moon shine in a new sky
    "为有牺牲 多壮志 敢教日月 换新天",
    # the world is yours, as well as ours, but in the end it is yours. You young
    # people, full of vigour, are like the sun at eight or nine in the morning
    "世界是你们的 也是我们的 但是归根结底 是你们的 你们青年人 朝气蓬勃 好像早晨 八九点钟 的太阳",
    # a revolution is not a dinner party
    "革命不是 请客吃饭",
    # The East Is Red (song): the east is red, the sun rises, China has brought forth Mao Zedong
    "东方红 太阳升 中国出了个 毛泽东",
)
RAIN_PIECES = [piece for phrase in RAIN_PHRASES for piece in phrase.split()]

# Soviet slogans and space program lines, for the Laika wallpaper. A piece is
# what falls in one pass, split on " / " so a word that shows up twice stays
# inside a longer piece
SOVIET_PHRASES = (
    # workers of the world, unite (the Soviet state motto)
    "Пролетарии / всех стран, / соединяйтесь!",
    # let's go (Gagarin at liftoff, 1961)
    "Поехали!",
    # I see Earth (Gagarin, from orbit)
    "Вижу Землю!",
    # I am Seagull (Tereshkova's call sign, 1963)
    "Я — Чайка",
    # the world's first artificial Earth satellite (TASS on Sputnik, 1957)
    "Первый / искусственный / спутник Земли",
    # glory to the conquerors of space
    "Слава покорителям / космоса!",
    # Earth in the porthole (Трава у дома, the cosmonauts' song)
    "Земля / в иллюминаторе",
    # all power to the Soviets
    "Вся власть / Советам!",
    # peace! labour! May!
    "Мир! / Труд! / Май!",
    # long live the first of May
    "Да здравствует / Первое мая!",
    # study, study and study again (Lenin)
    "Учиться, учиться / и ещё раз учиться",
    # communism is Soviet power plus the electrification of the whole country (Lenin)
    "Коммунизм / есть / советская власть / плюс / электрификация / всей страны",
    # glory to the Soviet people
    "Слава / советскому / народу!",
    # Lenin lived, Lenin lives, Lenin will live (Mayakovsky)
    "Ленин жил, / Ленин жив, / Ленин будет жить",
    # forward to the victory of communism
    "Вперёд / к победе / коммунизма!",
    # the Party is our helmsman
    "Партия — / наш рулевой",
    # our cause is just, the enemy will be beaten, victory will be ours (Molotov, 1941)
    "Наше дело / правое, / враг / будет разбит, / победа / будет за нами",
    # he who does not work, neither shall he eat (1936 constitution)
    "Кто не работает, / тот не ест",
    # knowledge is power (popular science magazine, since 1926)
    "Знание — / сила",
    # peace to the world
    "Миру — мир!",
    "СССР",
    "Ура!",
)
SOVIET_PIECES = [piece for phrase in SOVIET_PHRASES for piece in phrase.split(" / ")]
assert len(set(SOVIET_PIECES)) == len(SOVIET_PIECES), "a rain piece appears twice"
assert len(set(RAIN_PIECES)) == len(RAIN_PIECES), "a rain piece appears twice"


def glyph_rain(i, n_loop, rng_seed=77, pieces=RAIN_PIECES):
    """Each pass of a column drops the next piece of text, falling with it.

    Each column falls 1 to 2 times per 60 frames, a whole number of times
    per loop, and the piece is picked by the pass number, so the last frame
    still runs into the first. The passes add up to the number of pieces, so
    every piece falls exactly once per loop and none shows twice at a time.
    """
    font = cjk_font(18)
    rng = random.Random(rng_seed)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    step = 22
    cols = SIZE // step
    lo, hi = n_loop // 60, 2 * n_loop // 60
    assert cols * lo <= len(pieces) <= cols * hi, "pieces don't fit the passes"
    speeds = [lo] * cols
    for _ in range(len(pieces) - cols * lo):
        speeds[rng.choice([c for c in range(cols) if speeds[c] < hi])] += 1
    columns = [(col, speeds[col], rng.random()) for col in range(cols)]
    # a column's passes take the next pieces in order, so it reads on
    passes = [(col, p) for col, speed, _ in columns for p in range(speed)]
    piece_of = {key: pieces[n] for n, key in enumerate(passes)}
    for col, speed, phase in columns:
        t = phase + speed * i / n_loop
        piece = piece_of[(col, math.floor(t) % speed)]
        trail = len(piece)
        head = (t % 1.0) * (SIZE + trail * step) - step
        for k in range(trail):
            y = head - k * step
            if y < -step or y > SIZE:
                continue
            if k == 0:
                fill = RAIN_HEAD + (255,)
            else:
                # fades up the trail, but the start of the piece stays readable
                a = int(220 * (1 - 0.6 * k / trail))
                fill = RAIN_NEAR + (a,) if k < 3 else RAIN_TAIL + (a,)
            # the head is the last character, so it reads top to bottom
            d.text((col * step + 2, y), piece[trail - 1 - k], font=font, fill=fill)
    a = ImageChops.multiply(img.getchannel("A"), circle_fade(0.5))
    img.putalpha(a)
    return glow(img, ((3, 0.6),))


TERM_X0, TERM_Y0 = 120, 470  # top left of the text in the terminal box
TERM_BOX = (TERM_X0 - 12, TERM_Y0 - 10, SIZE - TERM_X0 + 12, TERM_Y0 + 62)


def term_box(d):
    d.rectangle(TERM_BOX, fill=BG + (215,), outline=TERM_LINE + (120,), width=1)


def terminal_overlay(i, n_loop, intro_t=None):
    font = cjk_font(17)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0 = TERM_X0, TERM_Y0
    term_box(d)
    label = "SYS::BOOT // 启动中"
    if intro_t is not None:
        label = label[:int(len(label) * min(1, intro_t * 1.4))]
    cursor = "█" if (i // 6) % 2 == 0 else " "
    d.text((x0, y0), label + cursor, font=font, fill=TERM_TEXT + (255,))
    nblocks = 20
    filled = nblocks if intro_t is None else int(round(nblocks * intro_t))
    head = (i * nblocks * 2 // n_loop) % nblocks if intro_t is None else -1
    bw = (SIZE - 2 * x0) / nblocks
    for b in range(nblocks):
        bx = x0 + b * bw
        on = b < filled
        col = TERM_LINE + (90,) if on else TERM_LINE + (40,)
        if head >= 0 and (b == head or b == (head - 1) % nblocks):
            col = TERM_ACTIVE + (255,)
        d.rectangle([bx + 1, y0 + 32, bx + bw - 2, y0 + 48], fill=col)
    return glow(img, ((4, 0.5),))


# hex address, then what was done: connect, sync, verify, load, decode,
# signal, uplink, node
LOG_WORDS = ("连接", "同步", "校验", "加载", "解码", "信号", "上行", "节点")


def log_overlay(i, n_loop, intro_t=None):
    """Log lines jump up like a terminal, one new line every n_loop / 8
    frames, so the eight lines come round again at the end of the loop."""
    font = cjk_font(16)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    term_box(ImageDraw.Draw(img))
    text = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(text)
    n = len(LOG_WORDS)
    step = n_loop / n
    base, frac = int(i // step), (i % step) / step
    line_h = 19  # three lines, centred in the box
    rng = random.Random(31)
    addrs = [rng.randrange(0x1000, 0xFFFF) for _ in range(n)]
    times = [rng.randrange(2, 90) for _ in range(n)]
    for k in range(3):
        y = TERM_Y0 - 5 + k * line_h
        idx = (base + k) % n
        newest = k == 2
        x = TERM_X0
        for part, col in ((f"0x{addrs[idx]:04X}", TERM_LINE), (LOG_WORDS[idx], TERM_TEXT),
                          ("OK" if not newest or frac > 0.5 else "..", TERM_ACTIVE)):
            d.text((x, y), part, font=font, fill=col + (235,))
            x += d.textlength(part, font=font) + 18
        if not newest or frac > 0.5:
            ms = f"{times[idx]}ms"
            d.text((SIZE - TERM_X0 - d.textlength(ms, font=font), y), ms, font=font,
                   fill=TERM_LINE + (170,))
    if intro_t is not None:
        text = scale_alpha(text, min(1, intro_t * 1.4))
    return glow(Image.alpha_composite(img, text), ((4, 0.5),))


# Laika's telemetry from Sputnik 2 (1957), as intercepted by the US: the top
# trace ("waveform A from Fig. 112") of Fig. 119 in a declassified NSA
# publication, shown by the Smithsonian as "Laika's Heartbeat":
# https://airandspace.si.edu/multimedia-gallery/image/web11844-2011hjpg
# The figure is titled "Sputnik-2 Telemetry Associated with Respiration" and
# notes about 2.5 sec between events, so it is the breathing channel of the
# monitor: played once per 14.4s loop it gives an event about every 2.4s.
# Heights 0..99 every few pixels along the trace, traced from that image.
# None is the gap the label sits in, held at the last height.
LAIKA_TRACE = (
    75, 66, 56, 45, 37, 27, 15, 11, 11, 9, 8, 7, 6, 3, 2, 0, 1, 0, 1, 1, 1, 3, 4, 4, 6, 6,
    7, 7, 7, 8, 8, 9, 10, 12, 15, 16, 16, 18, 20, 24, 29, 45, 50, 48, 54, 63, 73, 70, 56,
    55, None, None, None, None, None, None, None, None, None, None, None, 15, 16, 17, 17,
    17, 21, 30, 40, 42, 37, 37, 46, 52, 48, 40, 30, 32, 38, 44, 51, 57, 62, 69, 71, 68, 60,
    53, 46, 39, 33, 26, 21, 16, 14, 8, 7, 6, 4, 3, 3, 6, 6, 7, 12, 20, 32, 35, 33, 34, 37,
    43, 45, 53, 60, 65, 69, 75, 82, 91, 99, 93, 91, 97, 96, 87, 74, 66, 61, 55, 53, 52, 51,
    48, 46, 46, 46, 45, 43, 30, 25, 26, 29, 40, 53, 57, 53, 48, 43, 42, 42, 44, 50, 54, 56,
    61, 65, 70, 75, 80, 83, 76, 72, 79, 80, 75, 71, 68, 64, 61, 58, 54, 50, 45, 43, 37, 33,
)


def laika_resp(u):
    """LAIKA_TRACE as a signal, 0..1, at u (0..1) along the trace."""
    vals, last = [], 0
    for v in LAIKA_TRACE:
        last = last if v is None else v
        vals.append(last)
    x = (u % 1) * (len(vals) - 1)
    k = int(x)
    a, b = vals[k], vals[min(k + 1, len(vals) - 1)]
    return (a + (b - a) * (x - k)) / 99


def ecg_at(tau, period):
    """ECG height (R peak = 1) at `tau` seconds after an R peak, for beats
    `period` seconds apart. The waves keep their real widths and only crowd
    together when the beats get closer than 0.45s."""
    k = min(1, period / 0.45)

    def bump(c, w, h):
        d = min(abs(tau - c), period - abs(tau - c))  # beats wrap round
        return h * math.exp(-(d / w) ** 2)
    return (bump(0, 0.012, 1.0) + bump(0.025, 0.010, -0.35) + bump(0.17 * k, 0.045, 0.25)
            + bump(period - 0.10 * k, 0.030, 0.12) + bump(period - 0.025, 0.008, -0.18))


def laika_bpm(n_loop):
    """Heart rate at each frame: 103 bpm before launch, 240 at the peak of the
    acceleration, back to 102 in orbit (Wikipedia, Laika), eased in between."""
    def ease(t):
        return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, t)))
    out = []
    for i in range(n_loop):
        u = i / n_loop
        if u < 0.17:
            v = 103
        elif u < 0.31:
            v = 103 + (240 - 103) * ease((u - 0.17) / 0.14)
        elif u < 0.74:
            v = 240 + (102 - 240) * ease((u - 0.31) / 0.43)
        else:
            v = 102
        out.append(round(v))
    return out


def running(rates, total):
    """Running sum of `rates`, scaled to end on the whole number `total`, so
    something moving at that rate is back where it started when the loop ends."""
    acc, out = 0.0, []
    for r in rates:
        out.append(acc)
        acc += r
    return [a / acc * total for a in out]


# pixel heart for the beat light, 7 x 6
HEART = ("XX.XX..", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X...")


def laika_monitor(i, n_loop, intro_t=None):
    """Heart monitor for Laika's flight on Sputnik 2, written live like a real
    one: each 2.4s sweep writes the new signal left to right and wipes just
    ahead of itself. Top channel ЭКГ (ECG), beats at the heart rate on the
    right, shaken by the rocket during the acceleration; bottom channel ДЫХ
    (breathing), her real telemetry (LAIKA_TRACE). On the right the heart rate
    (ЧСС), its trend over the flight with a cursor, the phase (launch,
    acceleration, orbit) and a heart that lights on each R peak."""
    x0, y0, x1, y1 = TERM_BOX
    wave = (x0 + 10, y0 + 12, x0 + 222, y1 - 12)
    div = x0 + 232
    px0, py0, px1, py1 = div + 8, y0 + 6, x1 - 8, y1 - 6
    bpm = laika_bpm(n_loop)
    # beats counted at each frame, a whole number per loop at 25 fps; the
    # extra last entry is the loop end, for reading between frames
    total = round(sum(b / 60 / 25 for b in bpm))
    beat = running(bpm, total) + [total]
    fade = 1 if intro_t is None else min(1, intro_t * 1.2)

    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    term_box(ImageDraw.Draw(img))
    big = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    rng = random.Random(i)  # static, the same each time the loop comes round
    for _ in range(260):
        sx, sy = rng.randrange(x0 + 2, x1 - 1) * SS, rng.randrange(y0 + 2, y1 - 1) * SS
        d.rectangle([sx, sy, sx + SS - 1, sy + SS - 1], fill=TERM_LINE + (rng.randrange(25, 70),))
    for gx in range(wave[0], wave[2] + 1, 12):
        for gy in range(y0 + 6, y1 - 3, 10):
            d.rectangle([gx * SS, gy * SS, gx * SS + 1, gy * SS + 1], fill=TERM_LINE + (130,))
    d.line([(div * SS, (y0 + 6) * SS), (div * SS, (y1 - 6) * SS)], fill=TERM_LINE + (110,), width=SS)

    # two channels swept live, as a light cycle trail
    secs = n_loop / 25
    sweep_s = 2.4  # a whole number of sweeps per loop
    now = i / 25

    def beats_at(t):
        f = (t % secs) * 25
        k = min(int(f), n_loop - 1)  # float rounding can land right on the end
        return beat[k] + (beat[k + 1] - beat[k]) * (f - k)

    def ecg_signal(t):
        f = int((t % secs) * 25) % n_loop
        period = 60 / bpm[f]
        tau = (beats_at(t) % 1) * period
        shake = 0.1 * max(0, (bpm[f] - 110) / 130)
        noise = random.Random(int((t % secs) * 300)).uniform(-1, 1) * shake
        return ecg_at(tau, period) + noise

    def resp_signal(t):
        return laika_resp((t % secs) / secs)

    wx0, wx1 = wave[0], wave[2]
    width = wx1 - wx0
    head_x = (now % sweep_s) / sweep_s * width
    channels = ((ecg_signal, y0 + 36, 22), (resp_signal, y1 - 10, 15))  # signal, baseline, height
    for signal, base, amp in channels:
        prev, head_pt = None, None
        for px in range(0, int(width) + 1):
            behind = (head_x - px) % width
            if behind > width * 0.93:
                prev = None
                continue  # wiped, just ahead of the head
            y = base - amp * signal(now - behind / width * sweep_s)
            pt = ((wx0 + px) * SS, y * SS)
            a = 1 - behind / width
            col = TERM_TEXT if a > 0.9 else RAY
            if prev:
                d.line([prev, pt], fill=col + (int((60 + 195 * a ** 1.5) * fade),), width=2 * SS)
            prev = pt
            if behind < 1:
                head_pt = pt
        if head_pt:
            hx, hy = head_pt
            d.rectangle([hx - 2.5 * SS, hy - 2.5 * SS, hx + 2.5 * SS, hy + 2.5 * SS],
                        fill=RAIN_HEAD + (int(255 * fade),))

    # trend over the flight, with a cursor where we are
    ty0, ty1 = py0 + 26, py1 - 16
    lo, hi = 90, 270
    step = max(1, n_loop // 100)
    trend = [(px0 + (px1 - px0) * k / n_loop, ty1 - (ty1 - ty0) * (bpm[k] - lo) / (hi - lo))
             for k in range(0, n_loop, step)]
    d.line([(x * SS, y * SS) for x, y in trend], fill=RAY + (200,), width=SS + 1, joint="curve")
    cx = px0 + (px1 - px0) * i / n_loop
    cy = ty1 - (ty1 - ty0) * (bpm[i] - lo) / (hi - lo)
    d.line([(cx * SS, ty0 * SS), (cx * SS, ty1 * SS)], fill=TERM_LINE + (120,), width=SS)
    d.ellipse([(cx - 2) * SS, (cy - 2) * SS, (cx + 2) * SS, (cy + 2) * SS], fill=RAIN_HEAD + (255,))

    # the heart lights on each beat and fades until the next
    glow_k = math.exp(-4 * (beat[i] % 1))
    hcol = STAR + (int(60 + 195 * glow_k),)
    cell = 2 * SS
    hx0, hy0 = (px1 - 14) * SS, (py1 - 12) * SS
    for r, row in enumerate(HEART):
        for c, ch in enumerate(row):
            if ch == "X":
                d.rectangle([hx0 + c * cell, hy0 + r * cell, hx0 + (c + 1) * cell - 1,
                             hy0 + (r + 1) * cell - 1], fill=hcol)
    out = glow(Image.alpha_composite(img, down(big)), ((3, 0.9), (12, 0.55)))

    t = ImageDraw.Draw(out)
    small, num = cjk_font(11), cjk_font(20)
    tiny = cjk_font(9)
    t.text((wave[0], y0 + 4), "ЭКГ", font=tiny, fill=TERM_LINE + (200,))  # ECG
    t.text((wave[0], y1 - 30), "ДЫХ", font=tiny, fill=TERM_LINE + (200,))  # breathing
    t.text((px0, py0 + 1), "ЧСС", font=small, fill=TERM_LINE + (230,))  # heart rate
    s = str(bpm[i])
    t.text((px1 - t.textlength(s, font=num), py0 - 5), s, font=num, fill=TERM_TEXT + (255,))
    # launch, acceleration, orbit
    u = i / n_loop
    phase = "СТАРТ" if u < 0.17 else ("ОРБИТА" if u >= 0.74 else "РАЗГОН")
    t.text((px0, py1 - 12), phase, font=small, fill=TERM_TEXT + (220,))
    return out


# box drawn over the picture, and the loop it repeats over
OVERLAYS = {"terminal": terminal_overlay, "rainterm": terminal_overlay,
            "rainlog": log_overlay, "rainlaika": laika_monitor}


INTRO_STYLE = "crt-bands"   # crt-bands | crt-tiles | crt-warmup | fade | short

OFF = ("off", 0, 0, 0)

# faulty CRT power-on plans: (mode, amount, vertical roll, glitch) per frame.
# The picture is always at full colour; the plan only decides which parts show.
CRT_PLANS = {
    # random horizontal bands flicker in while the picture rolls
    # starts on the beam right away: the screen is already black before the splash
    "crt-bands": (
        [("beam", 0, 0, 0), ("strip", 0, 0, 0)]
        + [OFF]
        + [("bands", 0.25, r, 0.6) for r in (140, 110, 80, 50)]
        + [OFF] * 2
        + [("bands", 0.15, -60, 0.8), ("bands", 0.15, -30, 0.8)]
        + [("bands", 0.55, r, 0.5) for r in (70, 50, 30, 18, 8, 0)]
        + [OFF]
        + [("bands", 0.85, r, 0.4) for r in (12, -6, 4, 0, 0, 0)]
        + [("full", 1, 0, 0.7), ("full", 1, 0, 0.45), ("full", 1, 0, 0.2)]
        + [("full", 1, 0, 0)] * 8
    ),
    # the picture lights up in rectangular pieces, a few at a time
    "crt-tiles": (
        [OFF] * 3
        + [("tiles", 0.08, 0, 0.3), ("tiles", 0.12, 0, 0.3), OFF, OFF]
        + [("tiles", 0.25, 0, 0.4), ("tiles", 0.3, 0, 0.4), ("tiles", 0.18, 0, 0.6), OFF]
        + [("tiles", 0.4, 0, 0.4), ("tiles", 0.5, 0, 0.4), ("tiles", 0.55, 0, 0.3)]
        + [("tiles", 0.2, 0, 0.8), OFF]
        + [("tiles", c, 0, 0.3) for c in (0.6, 0.68, 0.75, 0.8, 0.86)]
        + [("tiles", 0.5, 0, 0.6)]
        + [("tiles", c, 0, 0.2) for c in (0.9, 0.94, 0.97)]
        + [("full", 1, 0, 0.7), ("full", 1, 0, 0.4), ("full", 1, 0, 0.15)]
        + [("full", 1, 0, 0)] * 8
    ),
    # dot -> line -> picture stretches open, collapses once, opens again rolling
    "crt-warmup": (
        [OFF] * 3
        + [("dot", 0, 0, 0)] * 2
        + [("beam", 0, 0, 0)] * 2
        + [("squash", h, 0, 0.3) for h in (0.04, 0.12, 0.3, 0.45)]
        + [("squash", 0.2, 0, 0.5), ("beam", 0, 0, 0), OFF, OFF]
        + [("beam", 0, 0, 0)]
        + [("squash", h, r, 0.4) for h, r in ((0.25, 0), (0.55, 160), (0.8, 120), (0.95, 90))]
        + [("full", 1, r, 0.3) for r in (70, 50, 34, 22, 12, 6, 2)]
        + [OFF]
        + [("full", 1, 0, 0.7), ("full", 1, 0, 0.4), ("full", 1, 0, 0.15)]
        + [("full", 1, 0, 0)] * 8
    ),
}


def beam(height):
    """Bright horizontal CRT beam line through the middle."""
    m = Image.new("L", (SIZE, SIZE), 0)
    c = SIZE // 2
    d = ImageDraw.Draw(m)
    for x in range(40, SIZE - 40):
        k = math.sin(math.pi * (x - 40) / (SIZE - 80))
        d.line([(x, c - height), (x, c + height)], fill=int(255 * k))
    return glow(solid((0xFF, 0xFF, 0xFF), m), ((3, 1.0), (12, 0.8)))


def dot():
    m = Image.new("L", (SIZE, SIZE), 0)
    c = SIZE // 2
    ImageDraw.Draw(m).ellipse([c - 4, c - 4, c + 4, c + 4], fill=255)
    return glow(solid((0xFF, 0xFF, 0xFF), m), ((4, 1.0), (14, 0.9)))


def masked(frame, m):
    """Keep only the parts of `frame` where mask `m` is white.

    Uses `m` alone as the paste mask: multiplying it with the frame's alpha
    would apply the alpha twice and fade every see-through part.
    """
    out = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    out.paste(frame, (0, 0), m)
    return out


TILE_SEED = random.Random(4242)
TILES = []   # (box, threshold): a tile shows once coverage passes its threshold
_y = 0
while _y < SIZE:
    _h = TILE_SEED.randint(28, 90)
    _x = 0
    while _x < SIZE:
        _w = TILE_SEED.randint(40, 150)
        TILES.append(((_x, _y, _x + _w - 1, _y + _h - 1), TILE_SEED.random()))
        _x += _w
    _y += _h


def crt_frame(full, i, rng, plan):
    mode, amount, roll, g = plan[i]
    empty = Image.new("RGBA", full.size, (0, 0, 0, 0))
    if mode == "off":
        return empty
    if mode == "dot":
        return dot()
    if mode == "beam":
        return beam(1)
    frame = ImageChops.offset(full, 0, roll) if roll else full
    if mode == "strip":   # beam opens into a thin slice of the picture
        m = Image.new("L", full.size, 0)
        ImageDraw.Draw(m).rectangle([0, SIZE // 2 - 26, SIZE, SIZE // 2 + 26], fill=255)
        frame = Image.alpha_composite(masked(frame, m), scale_alpha(beam(2), 0.6))
    elif mode == "bands":
        m = Image.new("L", full.size, 0)
        d = ImageDraw.Draw(m)
        y = 0
        while y < SIZE:
            h = rng.randint(8, 44)
            if rng.random() < amount:
                d.rectangle([0, y, SIZE, y + h - 1], fill=255)
            y += h
        frame = masked(frame, m)
    elif mode == "tiles":
        m = Image.new("L", full.size, 0)
        d = ImageDraw.Draw(m)
        for box, th in TILES:
            # tiles past the threshold show, with a few dropping out each frame
            if th < amount and rng.random() > 0.12:
                d.rectangle(box, fill=255)
        frame = masked(frame, m)
    elif mode == "squash":   # picture squeezed into a strip that opens up
        h = max(2, int(SIZE * amount))
        strip = frame.resize((SIZE, h), Image.Resampling.BILINEAR)
        frame = empty.copy()
        frame.alpha_composite(strip, (0, (SIZE - h) // 2))
    if g:
        frame = glitch_frame(frame, rng, g)
        frame = corrupt_blocks(frame, rng, int(2 + 6 * g))
    return frame


def theme_sunburst_variant(style):
    period = 360 / 16
    cycle = 60      # frames per turn of the rays, star pulse and progress bar
    n_loop = 120    # frames in the loop: two cycles, so the rain varies more
    if style == "rainlaika":
        n_loop = 360  # 14.4s, so the launch can be followed on the monitor
    pieces = SOVIET_PIECES if style == "rainlaika" else RAIN_PIECES
    plan = CRT_PLANS.get(INTRO_STYLE)
    n_intro = len(plan) if plan else {"fade": 32, "short": 10}[INTRO_STYLE]
    gold = neon_star() if style == "neon" else star_layer(scale=0.6, color=STAR)
    bursts = {k + c: v for c in range(0, n_loop, cycle)
              for k, v in {18: 0.3, 19: 0.6, 20: 0.25, 44: 0.5, 45: 0.2}.items()}

    def rays(angle, reach):
        return neon_rays(angle, reach) if style == "neon" else sunburst(angle, reach)

    def overlay(j, intro_t):
        # the progress bar goes round once per cycle, the newer boxes once per loop
        n = cycle if OVERLAYS[style] is terminal_overlay else n_loop
        return OVERLAYS[style](j % n_loop, n, intro_t)

    def build(i, t, intro):
        rng = random.Random((7000 if intro else 15000) + i + sum(map(ord, style)))
        if intro and plan:
            return build_crt(i, t, rng)
        j = i - n_intro if intro else i  # counts like the loop, so the intro runs into it
        e = 1 - (1 - t) ** 3 if intro else 1.0
        frame = rays(period * j / cycle, 0.2 + 0.8 * e)
        if style.startswith("rain"):
            rain = glyph_rain(j % 120, 120, pieces=pieces)  # the rain repeats every 120 frames
            frame = Image.alpha_composite(frame, scale_alpha(rain, 0.75 * e))
        b = 0 if intro else bursts.get(i, 0)
        if intro:
            vis = t > 0.7 or rng.random() < 0.3 + 0.7 * t
            star = gold if vis else Image.new("RGBA", gold.size, (0, 0, 0, 0))
            star = glitch(scale_alpha(star, 0.4 + 0.6 * t), rng, (1 - t) ** 1.2)
        else:
            star = glitch(gold, rng, b)
        if style != "neon":
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * j / cycle)
            k = t if intro else 1.0
            star = glow(star, ((8, (0.6 + 0.4 * pulse) * k), (24, (0.35 + 0.35 * pulse) * k)))
        frame = Image.alpha_composite(frame, star)
        if style in OVERLAYS:
            frame = Image.alpha_composite(frame, overlay(j, t if intro else None))
        if style == "datamosh":
            g = 0.5 * (1 - t) if intro else b
            if g:
                frame = glitch_frame(frame, rng, g)
                frame = corrupt_blocks(frame, rng, int(3 + 10 * g))
            band_y = (i / (n_intro if intro else n_loop)) * (SIZE + 80) - 40
            frame = vhs_band(frame, band_y)
        elif intro:
            frame = glitch_frame(frame, rng, 0.35 * (1 - t))
        elif b:
            frame = glitch_frame(frame, rng, b * 0.6)
        return scanlines(frame, offset=j, strength=0.3)

    def build_crt(i, t, rng):
        """Picture is always at full colour; the CRT decides which parts show."""
        j = i - n_intro  # counts like the loop, so the intro runs into it
        frame = rays(period * j / cycle, 1.0)
        if style.startswith("rain"):
            frame = Image.alpha_composite(frame, scale_alpha(glyph_rain(j % 120, 120, pieces=pieces), 0.75))
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * j / cycle)
        frame = Image.alpha_composite(frame, glow(gold, ((8, 0.6 + 0.4 * pulse), (24, 0.35 + 0.35 * pulse))))
        if style in OVERLAYS:
            frame = Image.alpha_composite(frame, overlay(j, t))
        return scanlines(crt_frame(frame, i, rng, plan), offset=j, strength=0.3)

    intro = [build(i, (i + 1) / n_intro, True) for i in range(n_intro)]
    loop = [build(i, 1.0, False) for i in range(n_loop)]
    titles = {"datamosh": "VHS datamosh", "neon": "neon outline",
              "rain": "glyph rain", "terminal": "terminal readout", "rainterm": "glyph rain and terminal readout",
              "rainlog": "glyph rain and scrolling log",
              "rainlaika": "glyph rain and Laika telemetry"}
    suffix = "" if PALETTE_NAME == "red" else f"-{PALETTE_NAME}"
    if INTRO_STYLE != "crt-bands":
        suffix += f"-{INTRO_STYLE}"
    if BG == WALLPAPER_BG:
        suffix += "-wallpaper"
    save_theme(f"sunburst-{style}{suffix}", f"Sunburst {titles[style].title()}{suffix.replace('-', ' ').title()}",
               f"Red sunburst with a glitching star, {titles[style]} style", intro, loop)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    which = sys.argv[2:] or ["glitch", "qi", "sun"]
    if "glitch" in which:
        theme_glitch_star()
    if "qi" in which:
        theme_neon_qi()
    if "matrix" in which:
        use_palette("matrix")
    if "wallpaper" in which:
        BG = WALLPAPER_BG
    for intro_style in ("fade", "short", "crt-bands", "crt-tiles", "crt-warmup"):
        if intro_style in which:
            INTRO_STYLE = intro_style
    if "sun" in which:
        theme_sunburst()
    if "sunglitch" in which:
        theme_sunburst_glitch()
    for style in ("datamosh", "neon", "rain", "terminal", "rainterm", "rainlog", "rainlaika"):
        if style in which:
            theme_sunburst_variant(style)
