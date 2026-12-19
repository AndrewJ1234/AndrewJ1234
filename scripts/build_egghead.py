# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Build egghead-crew.svg as true pixel art.

Every layer is snapped to one 4px grid (251x138 art pixels) and one shared
64-colour palette, then all motion moves in whole art pixels (CSS steps)
on a single 12s loop.

    uv run scripts/build_egghead.py            # writes egghead-crew.svg
"""
import base64
import io
import pathlib

import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "scripts" / "egghead_src"
OUT = ROOT / "egghead-crew.svg"

C = 4                      # screen px per art px
W, H = 1004, 552           # canvas (251 x 138 art px)
AW, AH = W // C, H // C
LOOP = 12                  # seconds; every cycle divides this
PALETTE_SIZE = 64

# Source layers and where they sit on the 1004px canvas.
LAYERS = {
    "foreground": (0, 250),
    "palm_l": (0, 140),
    "palm_r": (839, 140),
    "luffy": (498, 314),
}


# ---------------------------------------------------------------- snapping
def snap_rgb(rgb: np.ndarray) -> np.ndarray:
    """Full-res RGB -> art-res RGB: each cell takes its most typical pixel."""
    h, w = rgb.shape[0] // C, rgb.shape[1] // C
    cells = rgb[: h * C, : w * C].astype(np.int32)
    cells = cells.reshape(h, C, w, C, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, C * C, 3)
    med = np.median(cells, axis=2)
    idx = np.abs(cells - med[:, :, None, :]).sum(3).argmin(2)
    return np.take_along_axis(cells, idx[:, :, None, None], 2)[:, :, 0].astype(np.uint8)


def snap_alpha(a: np.ndarray) -> np.ndarray:
    h, w = a.shape[0] // C, a.shape[1] // C
    cells = a[: h * C, : w * C].reshape(h, C, w, C).mean(axis=(1, 3))
    return cells >= 128


def despeckle(img: np.ndarray) -> np.ndarray:
    """Replace lone pixels that nearly match a 3-of-4 neighbour majority (JPEG noise)."""
    out = img.copy()
    p = np.pad(img, ((1, 1), (1, 1), (0, 0)), mode="edge").astype(np.int32)
    nb = [p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]
    cur = img.astype(np.int32)
    for cand in nb:
        votes = sum((np.abs(n - cand).sum(2) == 0).astype(int) for n in nb)
        close = np.abs(cur - cand).sum(2) < 60
        fix = (votes >= 3) & close
        out[fix] = cand[fix].astype(np.uint8)
    return out


class Palette:
    def __init__(self, art_rgb: np.ndarray):
        q = Image.fromarray(art_rgb).quantize(
            PALETTE_SIZE, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE, kmeans=4
        )
        self.img = q

    def apply(self, rgb: np.ndarray) -> np.ndarray:
        q = Image.fromarray(rgb).quantize(palette=self.img, dither=Image.Dither.NONE)
        return np.asarray(q.convert("RGB"))


def b64_png(rgba: np.ndarray) -> str:
    """Art-res RGBA -> base64 PNG upscaled nearest-neighbour to screen px."""
    im = Image.fromarray(rgba, "RGBA")
    im = im.resize((im.width * C, im.height * C), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def full_canvas(name: str) -> np.ndarray:
    """Place a source layer on a transparent full-size canvas."""
    canvas = Image.new("RGBA", (W, H))
    if name == "luffy":  # three masked parts of one box; union = whole Luffy
        for part in ("luffy_leg_l", "luffy_leg_r", "luffy_torso"):
            canvas.alpha_composite(Image.open(SRC / f"{part}.png").convert("RGBA"), LAYERS["luffy"])
    else:
        canvas.alpha_composite(Image.open(SRC / f"{name}.png").convert("RGBA"), LAYERS[name])
    return np.asarray(canvas)


def crop_sprite(rgb: np.ndarray, mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = rgb[y0:y1, x0:x1]
    rgba[..., 3] = mask[y0:y1, x0:x1] * 255
    return rgba, int(x0), int(y0)


# ---------------------------------------------------------------- vector props
def raster(draw_fn, size, bg=None) -> np.ndarray:
    """Draw screen-px shapes, return art-res RGBA (alpha snapped)."""
    im = Image.new("RGBA", size, bg or (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im, "RGBA"))
    a = np.asarray(im)
    rgba = np.zeros((size[1] // C, size[0] // C, 4), np.uint8)
    rgba[..., :3] = snap_rgb(a[..., :3])
    rgba[..., 3] = snap_alpha(a[..., 3]) * 255
    return rgba


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (int(a * 255),)


def train_sprite():
    """The monorail, drawn at screen scale then snapped. Origin x=0, y=272."""
    def d(g):
        r = lambda x, y, w, h, c: g.rectangle([x, y - 272, x + w - 1, y - 272 + h - 1], fill=hexc(c))
        r(4, 275, 524, 41, "#091538"); r(528, 280, 8, 34, "#091538"); r(536, 287, 8, 23, "#091538")
        r(8, 276, 516, 4, "#7792e3"); r(8, 280, 520, 4, "#17286d")
        r(8, 284, 524, 8, "#102154")
        for car in range(4):
            for k in range(4):
                x = 12 + car * 128 + k * 28
                if car == 3 and k == 3:
                    r(x, 284, 32, 8, "#77ecff")
                else:
                    r(x, 284, 20, 8, "#4cceff")
        for x in (132, 260, 388):
            r(x, 276, 4, 40, "#102154")
        r(8, 292, 524, 8, "#233c85"); r(8, 300, 532, 4, "#77ecff")
        r(8, 304, 520, 8, "#1b3069")
        r(4, 296, 4, 8, "#fb7185"); r(536, 296, 4, 8, "#ffffff")
    return raster(d, (548, 48))


def cloud_sprite(sky):
    rows = ["....wwwwwwwwwww.....",
            "..wwwwwwwwwwwwwwww..",
            "lllllllllllllllllll.",
            ".lllllllllllllllll..",
            "...bbbbbbbbbbbbbb..."]
    return pixel_rows(rows, {"w": blend("#ffffff", sky, .55), "l": blend("#e0f2fe", sky, .5),
                             "b": blend("#7dd3fc", sky, .35)})


def drone_sprite():
    rows = [".....wwww...",
            "tt.bbbbbbb..",
            "....dddd...."]
    return pixel_rows(rows, {"w": "#f8fafc", "b": "#38bdf8", "d": "#1e293b", "t": "#5a8fd6"})


def sparkle_sprite():
    return pixel_rows([".w.", "wcw", ".w."], {"w": "#ffffff", "c": "#bae6fd"})


def alert_sprite():
    return pixel_rows(["kyk", "kyk", "kyk", "kkk", "kyk", "kkk"], {"y": "#fde047", "k": "#0f172a"})


def blend(fg, bg, a):
    f, b = np.array(hexc(fg)[:3]), np.array(bg[:3])
    return tuple(int(v) for v in f * a + b * (1 - a))


def pixel_rows(rows, colors):
    rgba = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                c = colors[ch]
                c = hexc(c)[:3] if isinstance(c, str) else c
                rgba[y, x] = (*c, 255)
    return rgba


def shear_frames(rgba: np.ndarray, offsets, pivot_frac=0.75):
    """Palm sway frames: rows above the pivot shift sideways, more at the top."""
    h = rgba.shape[0]
    pivot = int(h * pivot_frac)
    pad = max(abs(o) for o in offsets)
    frames = []
    for off in offsets:
        f = np.zeros((h, rgba.shape[1] + 2 * pad, 4), np.uint8)
        for y in range(h):
            s = round(off * max(0, pivot - y) / pivot)
            f[y, pad + s: pad + s + rgba.shape[1]] = rgba[y]
        frames.append(f)
    return frames, pad


# ---------------------------------------------------------------- sky clip
def sky_clip_rects(base_full: np.ndarray) -> str:
    r, g, b = (base_full[..., i].astype(int) for i in range(3))
    sky = (r < 70) & (g > 50) & (g < 160) & (b > 135) & ((b - r) > 80)
    sky[224:] = False
    cell = 8
    gh, gw = H // cell, W // cell
    blocks = sky[: gh * cell, : gw * cell].reshape(gh, cell, gw, cell).mean(axis=(1, 3)) >= 0.88
    out = []
    for row in range(gh):
        c = 0
        while c < gw:
            if blocks[row, c]:
                c0 = c
                while c < gw and blocks[row, c]:
                    c += 1
                out.append(f'<rect x="{c0 * cell}" y="{row * cell}" width="{(c - c0) * cell}" height="{cell}"/>')
            else:
                c += 1
    return "".join(out)


# ---------------------------------------------------------------- animation css
def stepped(name, frames):
    """frames: list of (percent, css transform/opacity); holds each value until the next."""
    body = " ".join(f"{p}% {{ {v} }}" for p, v in frames)
    return f"@keyframes {name} {{ {body} }}"


def strip_anim(name, n, w, dur):
    return (f"@keyframes {name} {{ to {{ transform: translateX(-{n * w}px); }} }}\n"
            f".{name} {{ animation: {name} {dur}s steps({n}) infinite; }}")


def slide(name, x0, x1, dur, delay=0):
    n = abs(x1 - x0) // C
    return (f"@keyframes {name} {{ from {{ transform: translateX({x0}px); }} to {{ transform: translateX({x1}px); }} }}\n"
            f".{name} {{ animation: {name} {dur}s steps({n}) {delay}s infinite; }}")


def main():
    base_full = np.asarray(Image.open(SRC / "base.jpg").convert("RGB"))[:H, :W]
    layers_full = {n: full_canvas(n) for n in LAYERS}

    # One palette from the flattened scene so every layer shares colours.
    flat = Image.fromarray(base_full).convert("RGBA")
    for n in LAYERS:
        flat.alpha_composite(Image.fromarray(layers_full[n]))
    flat_art = snap_rgb(np.asarray(flat)[..., :3])
    pal = Palette(flat_art)

    base_art = pal.apply(despeckle(snap_rgb(base_full)))
    sprites = {}
    for n, full in layers_full.items():
        mask = snap_alpha(full[..., 3])
        rgb = pal.apply(snap_rgb(full[..., :3]))
        sprites[n] = crop_sprite(rgb, mask)

    def pal_rgba(rgba):
        out = rgba.copy()
        out[..., :3] = pal.apply(rgba[..., :3])
        return out

    sky = tuple(int(v) for v in base_art[15, 40])
    train = pal_rgba(train_sprite())
    cloud = pal_rgba(cloud_sprite(sky))
    drone = pal_rgba(drone_sprite())
    sparkle = pal_rgba(sparkle_sprite())
    alert = pal_rgba(alert_sprite())

    # Palm sway: 6 frames, 0.5s each -> 3s cycle (divides the 12s loop).
    sway = [0, 1, 2, 1, 0, -1]
    palm_svg, palm_css = [], []
    for side, phase in (("palm_l", 0), ("palm_r", -1.5)):
        rgba, ax, ay = sprites[side]
        frames, pad = shear_frames(rgba, sway)
        fw, fh = frames[0].shape[1] * C, frames[0].shape[0] * C
        strip = np.concatenate(frames, axis=1)
        x, y = (ax - pad) * C, ay * C
        palm_svg.append(
            f'<svg x="{x}" y="{y}" width="{fw}" height="{fh}" overflow="hidden">'
            f'<image class="{side}" href="data:image/png;base64,{b64_png(strip)}" width="{strip.shape[1] * C}" height="{fh}"/></svg>')
        palm_css.append(strip_anim(side, len(sway), fw, 3).replace(
            "infinite;", f"{phase}s infinite;"))

    # Luffy: 1-px breathing bob every second, hop at 9s with a pop-up "!".
    lf, lx, ly = sprites["luffy"]
    u = -C
    luffy_frames = [(0, "transform: translateY(0);"), (8.33, f"transform: translateY({u}px);"),
                    (16.67, "transform: translateY(0);"), (25, f"transform: translateY({u}px);"),
                    (33.33, "transform: translateY(0);"), (41.67, f"transform: translateY({u}px);"),
                    (50, "transform: translateY(0);"), (58.33, f"transform: translateY({u}px);"),
                    (66.67, "transform: translateY(0);"),
                    # hop: crouch, rise, hang, fall, land, small bounce
                    (75, f"transform: translateY({-u}px);"), (76.5, f"transform: translateY({3 * u}px);"),
                    (77.5, f"transform: translateY({6 * u}px);"), (79, f"transform: translateY({7 * u}px);"),
                    (80.5, f"transform: translateY({6 * u}px);"), (81.5, f"transform: translateY({3 * u}px);"),
                    (82.5, f"transform: translateY({-u}px);"), (84, "transform: translateY(0);"),
                    (85, f"transform: translateY({2 * u}px);"), (86.5, "transform: translateY(0);"),
                    (91.67, f"transform: translateY({u}px);"), (100, "transform: translateY(0);")]
    alert_frames = [(0, "opacity: 0;"), (76.5, "opacity: 1;"), (86.5, "opacity: 0;"), (100, "opacity: 0;")]

    sp_pos = [(24, 8, "twinkle-a"), (215, 10, "twinkle-a"), (54, 20, "twinkle-b"), (191, 19, "twinkle-b"),
              (152, 30, "twinkle-c")]

    css = "\n".join([
        "image { image-rendering: pixelated; }",
        *palm_css,
        stepped("luffy", luffy_frames),
        f".luffy {{ animation: luffy {LOOP}s step-end infinite; }}",
        stepped("alert", alert_frames),
        f".alert {{ animation: alert {LOOP}s step-end infinite; }}",
        slide("train", -560, 1060, LOOP),
        slide("cloud-1", -100, 1080, 4 * LOOP, -20),
        slide("cloud-2", -100, 1080, 3 * LOOP, -9),
        slide("drone", -60, 1068, LOOP, -4),
        stepped("twinkle", [(0, "opacity: 1;"), (50, "opacity: .35;"), (75, "opacity: 0;"), (100, "opacity: 0;")]),
        f".twinkle-a {{ animation: twinkle 3s step-end infinite; }}",
        f".twinkle-b {{ animation: twinkle 4s step-end -1.5s infinite; }}",
        f".twinkle-c {{ animation: twinkle 6s step-end -2s infinite; }}",
        "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }",
    ])

    def img(rgba, x, y, cls=""):
        c = f' class="{cls}"' if cls else ""
        return (f'<image{c} x="{x}" y="{y}" width="{rgba.shape[1] * C}" height="{rgba.shape[0] * C}" '
                f'href="data:image/png;base64,{b64_png(rgba)}"/>')

    base_rgba = np.dstack([base_art, np.full((AH, AW), 255, np.uint8)])
    fg, fx, fy = sprites["foreground"]

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Straw Hat Crew on Egghead Island, pixel art banner">
<defs>
<clipPath id="frame-clip"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<clipPath id="sky-mask">{sky_clip_rects(base_full)}</clipPath>
<clipPath id="train-band"><rect y="272" width="{W}" height="48"/></clipPath>
<style>
{css}
</style>
</defs>
<g clip-path="url(#frame-clip)">
{img(base_rgba, 0, 0)}
<g clip-path="url(#sky-mask)">
<g class="cloud-1">{img(cloud, 0, 28)}</g>
<g class="cloud-2">{img(cloud, 0, 88)}</g>
<g class="drone">{img(drone, 0, 60)}</g>
</g>
{"".join(f'<g class="{cls}">{img(sparkle, x * C, y * C)}</g>' for x, y, cls in sp_pos)}
<g clip-path="url(#train-band)"><g class="train">{img(train, 0, 272)}</g></g>
{img(fg, fx * C, fy * C)}
{"".join(palm_svg)}
<g class="luffy">{img(lf, lx * C, ly * C)}<g class="alert">{img(alert, (lx + lf.shape[1] // 2 - 1) * C, (ly - 8) * C)}</g></g>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="#1e293b" stroke-width="2"/>
</svg>
'''
    OUT.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT.name} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
