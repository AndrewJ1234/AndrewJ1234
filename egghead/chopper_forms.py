"""Chopper transformations: one full-canvas layer per form, swapped behind a smoke puff.

Forms come from the owner's sprites in incoming/chopper/<form>.png (8px cells,
transparent bg). Brain Point is the existing characters/chopper.png.
Writes characters/chopper/<form>.png, fx/puff-<n>.png and the template block
between the chopper markers. Run, then build.py.
"""
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
W, H = 1004, 554
FEET = (328, 500)          # Brain Point's feet centre, so every form stands on the same spot
CELL = 1.5                 # banner px per sprite cell: Walk Point ~1.3x Brain Point's height
FORMS = ['walk']           # cycle: brain -> walk -> brain; add names as sprites arrive
HOLD, PUFF = 5.0, 0.12     # seconds per form, per puff frame


def form_layer(name):
    im = np.array(Image.open(ROOT / f'incoming/chopper/{name}.png').convert('RGBA'))
    cells = im[4::8, 4::8]                         # one sample per 8px cell
    ys, xs = np.nonzero(cells[..., 3] > 128)
    cells = cells[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    cells[..., 3] = np.where(cells[..., 3] > 128, 255, 0)
    h, w = cells.shape[:2]
    sp = Image.fromarray(cells).resize((round(w * CELL), round(h * CELL)), Image.NEAREST)
    out = Image.new('RGBA', (W, H))
    out.alpha_composite(sp, (FEET[0] - sp.width // 2, FEET[1] - sp.height))
    return out


def puff(n):
    """Smoke cloud on a 3px grid: 0 = burst, 1 = full, 2 = thinning."""
    g = 3
    blobs = [(0, -30, 26), (-22, -16, 18), (22, -18, 18), (-14, -48, 16), (16, -50, 16),
             (0, -64, 14), (-30, -38, 12), (30, -40, 12), (0, -6, 16)]
    scale, shrink = [(0.6, 1.0), (1.35, 1.0), (1.6, 0.55)][n]   # 1 hides both forms; 2 breaks into wisps
    yy, xx = np.mgrid[0:H:g, 0:W:g]
    cx, cy = FEET[0], FEET[1] - 40
    shade = np.zeros(xx.shape)
    for bx, by, r in blobs:
        d = np.hypot(xx - (cx + bx * scale), yy - (cy + by * scale)) / (r * scale * shrink)
        shade = np.maximum(shade, (d < 1) * (1 - d))
    a = shade > 0
    rgb = np.where(shade[..., None] > 0.35, [250, 250, 255], [196, 210, 228])
    img = np.zeros(xx.shape + (4,), np.uint8)
    img[..., :3] = rgb
    img[..., 3] = a * 255
    return Image.fromarray(img).resize((W, H), Image.NEAREST)


def css_frames(name, on, total):
    frames = [] if on and on[0][0] == 0 else ['0% { opacity: 0; }']
    for t0, t1 in on:
        frames += [f'{t0 / total * 100:.4g}% {{ opacity: 1; }}', f'{t1 / total * 100:.4g}% {{ opacity: 0; }}']
    return (f'@keyframes chp-{name} {{ {" ".join(frames)} }}\n'
            f'.chp-{name} {{ animation: chp-{name} {total:g}s step-end infinite; }}')


def main():
    (ROOT / 'characters/chopper').mkdir(exist_ok=True)
    for f in FORMS:
        form_layer(f).save(ROOT / f'characters/chopper/{f}.png', optimize=True)
    for n in range(3):
        puff(n).save(ROOT / f'fx/puff-{n}.png', optimize=True)

    # timeline: each form holds, then 3 puff frames; the form swaps under the full puff (frame 1)
    seq = ['brain'] + FORMS
    step = HOLD + 3 * PUFF
    total = step * len(seq)
    on = {k: [] for k in seq + ['puff-0', 'puff-1', 'puff-2']}
    for i, f in enumerate(seq):
        t = i * step
        on[f].append((t, t + HOLD + PUFF))                         # still visible under the burst
        nxt = seq[(i + 1) % len(seq)]
        on[nxt].append((t + HOLD + 2 * PUFF, t + step))            # visible under the thinning puff
        for n in range(3):
            on[f'puff-{n}'].append((t + HOLD + n * PUFF, t + HOLD + (n + 1) * PUFF))
    for k, iv in on.items():                                        # merge touching intervals
        iv.sort()
        m = [iv[0]]
        for a, b in iv[1:]:
            if abs(m[-1][1] - a) < 1e-9: m[-1] = (m[-1][0], b)
            else: m.append((a, b))
        on[k] = m
    css = '\n'.join(css_frames(k, v, total) for k, v in on.items())

    href = {'brain': 'characters/chopper.png', **{f: f'characters/chopper/{f}.png' for f in FORMS}}
    href.update({f'puff-{n}': f'fx/puff-{n}.png' for n in range(3)})
    layers = '\n'.join(f'    <image class="px chp chp-{k}" href="{href[k]}" x="0" y="0" width="{W}" height="{H}"/>'
                       for k in on)

    t = (ROOT / 'template.svg').read_text()
    t = re.sub(r'(/\* chopper:begin \*/).*?(\n\s*/\* chopper:end \*/)', lambda m: m[1] + '\n' + css + m[2], t, flags=re.S)
    t = re.sub(r'(<!-- chopper:begin -->).*?(\n\s*<!-- chopper:end -->)', lambda m: m[1] + '\n' + layers + m[2], t, flags=re.S)
    (ROOT / 'template.svg').write_text(t)
    print(f'{len(seq)} forms, cycle {total:g}s')


if __name__ == '__main__':
    main()
