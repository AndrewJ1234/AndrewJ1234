"""Patch egghead-crew.svg: Franky dances (Jamal-style footwork, arm pumps).

Cuts Franky's existing pixels out of the banner's base image into five parts
(torso, two arms, two legs), inpaints the base behind him, and animates the
parts with stepped CSS moves in whole art pixels (4px).

    python scripts/animate_franky.py     # reads git HEAD svg, rewrites egghead-crew.svg
Needs: pillow numpy scipy opencv-python-headless
"""
import base64, io, pathlib, re, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "egghead-crew.svg"
C = 4
OX, OY = 38, 50          # art-px origin of the polygon coordinate space
S = 10                   # polygon units per art px

svg = subprocess.check_output(["git", "show", "HEAD:egghead-crew.svg"], cwd=ROOT, text=True)
m = re.search(r'<image href="data:image/jpeg;base64,([^"]+)" x="0" y="0"', svg)
base = np.array(Image.open(io.BytesIO(base64.b64decode(m.group(1)))).convert("RGB"))
H, W, _ = base.shape
h, w = H // C, W // C
cells = base[: h * C, : w * C].astype(int).reshape(h, C, w, C, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, C * C, 3)
med = np.median(cells, axis=2)
art = np.take_along_axis(cells, np.abs(cells - med[:, :, None, :]).sum(3).argmin(2)[:, :, None, None], 2)[:, :, 0].astype(np.uint8)

PARTS = {  # polygons in S-units, origin (OX,OY) art px; z-order = dict order (back to front)
    "al": [(30,200),(66,172),(190,175),(190,335),(170,400),(175,520),(170,630),(88,630),(82,525),(40,500),(24,420),(26,300)],
    "ar": [(335,175),(430,174),(478,190),(498,250),(496,330),(484,400),(472,448),(350,448),(335,400),(330,330)],
    "l1": [(185,440),(270,440),(262,540),(245,560),(240,700),(250,745),(240,768),(150,768),(175,745),(190,700),(190,600)],
    "l2": [(255,440),(340,440),(345,640),(340,740),(352,768),(280,768),(290,745),(300,640),(285,560)],
    "t":  [(235,30),(285,30),(300,120),(335,175),(350,200),(355,330),(380,390),(345,450),(335,535),(190,535),(160,450),(130,390),(150,330),(150,200),(190,170),(220,120)],
}

r, g, b = (art[..., i].astype(int) for i in range(3))
not_bg = ~((g > r + 30) & (g > b + 30))   # drop dome-green slivers between limbs

sprites, hole = {}, np.zeros((h, w), bool)
for name, poly in PARTS.items():
    im = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(im).polygon([(x + OX * S, y + OY * S) for x, y in poly], fill=255)
    mask = np.array(im.resize((w, h), Image.BILINEAR)) >= 128
    mask &= not_bg
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([art, mask * 255]).astype(np.uint8)[y0:y1, x0:x1]
    buf = io.BytesIO(); Image.fromarray(rgba).save(buf, "PNG", optimize=True)
    sprites[name] = (base64.b64encode(buf.getvalue()).decode(), x0 * C, y0 * C, (x1 - x0) * C, (y1 - y0) * C)
    hole |= mask

# clean plate: erase Franky from the base so moving parts reveal background
hole_px = np.zeros((H, W), bool)
hole_px[: h * C, : w * C] = np.kron(hole, np.ones((C, C), bool))
plate = cv2.inpaint(base, (cv2.dilate(hole_px.astype(np.uint8), np.ones((3, 3))) * 255), 6, cv2.INPAINT_TELEA)
buf = io.BytesIO(); Image.fromarray(plate).save(buf, "JPEG", quality=92, subsampling=0)
svg = svg.replace(m.group(1), base64.b64encode(buf.getvalue()).decode(), 1)

# 16 half-beats = 4s loop. Moves are art-px offsets (x, y) per part per step.
N = 16
tdx = [0,-1,-1,0, 0,1,1,0,  0,-1,-1,0, 0,1,1,0]
tdy = [0,1,0,1, 0,1,0,1,   -2,0,-2,0, -2,0,-2,0]
al_e = [0,-1,-2,-1, 0,0,0,0, -2,0,-2,0, -2,0,-2,0]
ar_e = [0,0,0,0, 0,-1,-2,-1, 0,-2,0,-2, 0,-2,0,-2]
l1y  = [0,-2,0,0, 0,0,0,0,  -2,0,-2,0, -2,0,-2,0]
l2y  = [0,0,0,-2, 0,-2,0,0, 0,-2,0,-2, 0,-2,0,-2]
l1x  = [0,0,0,0, 0,0,0,0,   0,-1,0,-1, 0,-1,0,-1]
l2x  = [0,0,0,0, 0,0,0,0,   0,1,0,1, 0,1,0,1]
moves = {
    "t": (tdx, tdy),
    "al": (tdx, [a + b for a, b in zip(tdy, al_e)]),
    "ar": (tdx, [a + b for a, b in zip(tdy, ar_e)]),
    "l1": (l1x, l1y),
    "l2": (l2x, l2y),
}
css = ["@keyframes fk-%s { %s }" % (n, " ".join(
    f"{i * 100 / N:g}% {{ transform: translate({x * C}px, {y * C}px); }}" for i, (x, y) in enumerate(zip(*mv))))
    for n, mv in moves.items()]
css += [f".fk-{n} {{ animation: fk-{n} 4s step-end infinite; }}" for n in moves]
svg = svg.replace("</style>", "\n".join(css) + "\n</style>", 1)
svg = svg.replace(".zoro-run,", ".zoro-run, .fk-t, .fk-al, .fk-ar, .fk-l1, .fk-l2,", 1)

layer = "\n    <!-- Franky: footwork dance, 16 half-beats / 4s -->\n" + "".join(
    f'    <g class="fk-{n}"><image href="data:image/png;base64,{d}" x="{x}" y="{y}" width="{wd}" height="{ht}"/></g>\n'
    for n, (d, x, y, wd, ht) in sprites.items())
svg = svg.replace("    <!-- Zoro:", layer + "\n    <!-- Zoro:", 1)
OUT.write_text(svg, encoding="utf-8")
print("wrote", OUT.name, f"{OUT.stat().st_size/1024:.0f} KB")
