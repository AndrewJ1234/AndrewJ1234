"""Snap upscaled pixel art (PNG or GIF, your own art) back onto its real pixel grid and cut out the background.

usage: python snap_grid.py IN.(png|gif) OUT.npy --pitch N [--bg black|dark]
  black: background is exact #000 (e.g. sources/chopper_user.png)
  dark : dark, noisy background with particles (e.g. sources/zoro_user.gif); keeps the largest blob only
Writes OUT.npy (frames x H x W x RGBA, 1 cell = 1 art px) and OUT_preview.png. Prints the detected grid.
"""
import sys
import numpy as np
from PIL import Image, ImageSequence
from scipy import ndimage

src, out = sys.argv[1], sys.argv[2]
mode = sys.argv[sys.argv.index('--bg') + 1] if '--bg' in sys.argv else 'black'
fr = [np.array(f.convert('RGB')).astype(int) for f in ImageSequence.Iterator(Image.open(src))]
H, W = fr[0].shape[:2]


def edges(axis):
    d = np.abs(np.diff(fr[0], axis=axis)).sum(2) > 60
    return np.nonzero(d)[1 - axis] + 1


xs, ys = edges(1), edges(0)
score = lambda p, e: abs(np.exp(2j * np.pi * e / p).mean())
if '--pitch' not in sys.argv:   # auto-pick is unreliable (fractions/multiples score too): show candidates, let you choose
    cand = sorted(np.arange(3, 20.25, 0.25), key=lambda p: -(score(p, xs) + score(p, ys)))[:6]
    sys.exit(f'pass --pitch N (screen px per art px). strongest candidates: {[float(c) for c in cand]}; '
             'pick the largest one that matches the visible pixel size (chopper_user.png = 16, zoro_user.gif = 4.5)')
P = float(sys.argv[sys.argv.index('--pitch') + 1])
ph = lambda e: (np.angle(np.exp(2j * np.pi * e / P).mean()) / (2 * np.pi) * P + P / 2) % P - P / 2   # grid offset in (-P/2, P/2]
cx = (ph(xs) + P / 2 + np.arange(int((W - ph(xs) - P / 2) // P) + 1) * P).astype(int)
cy = (ph(ys) + P / 2 + np.arange(int((H - ph(ys) - P / 2) // P) + 1) * P).astype(int)
print(f'pitch {P}px -> art {len(cx)}x{len(cy)}, {len(fr)} frame(s)')

res = []
for f in fr:
    r = max(1, int(P / 4))                      # median of the cell's middle, robust to soft edges
    art = np.stack([np.median(f[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3), 0) for y in cy for x in cx]
                   ).reshape(len(cy), len(cx), 3).astype(int)
    if mode == 'black':
        lab, _ = ndimage.label(art.max(2) == 0)
        fg = ~np.isin(lab, list(set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}))
    else:
        blur = ndimage.median_filter(art, size=(15, 15, 1))
        bg = (np.abs(art - blur).sum(2) < 40) | ((art.max(2) < 70) & (np.ptp(art, 2) < 30))
        fg = ndimage.binary_closing(~bg)
        lab, n = ndimage.label(fg)
        if n:
            fg = lab == (np.argmax(ndimage.sum(fg, lab, range(1, n + 1))) + 1)
        fg = ndimage.binary_fill_holes(fg)
    res.append(np.dstack([art, fg * 255]).astype(np.uint8))
res = np.stack(res)
np.save(out, res)
h, w = res.shape[1:3]
cols = min(len(res), 6)
m = Image.new('RGBA', (w * cols, h * -(-len(res) // cols)), (90, 140, 200, 255))
for k, r in enumerate(res):
    m.alpha_composite(Image.fromarray(r), ((k % cols) * w, (k // cols) * h))
m.resize((m.width * 4, m.height * 4), Image.NEAREST).save(out.replace('.npy', '_preview.png'))
