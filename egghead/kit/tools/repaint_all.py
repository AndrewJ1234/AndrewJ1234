"""Repaint every smeared character ghost in the background, band by band (procedural, no smear reuse).

usage: python repaint_all.py BG_IN.jpg MASK.png BG_OUT.jpg
"""
import sys
import numpy as np
from PIL import Image

src = np.asarray(Image.open(sys.argv[1]).convert('RGB')).copy()
M = np.asarray(Image.open(sys.argv[2])) > 0
out = src.copy()
H, W = M.shape
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

RAIL = src[312:338, 300].copy()          # clean rail profile
SEA = src[414:476, 300].copy()           # clean sea-wall profile
INK = hx('0c1430')


def wall(x, y):
    """Colour behind the rail (y 338..414) at column x."""
    seam = (y - 338) % 24 == 0
    if 56 <= x < 70: return hx('162b48') if 58 <= x < 68 else INK
    if x < 188: return hx('c1e9f5')
    if x < 192: return INK
    if x < 200: return hx('3dc44c')
    if x < 466: return hx('0b7d4c') if seam else hx('0d9158')
    if x < 470: return INK
    if x < 545: return hx('a3c0ea')
    if x < 549: return INK
    if x < 556: return hx('c070e0')
    if x < 684: return hx('8a34b4') if seam else hx('9f3ccb')
    if x < 696: return hx('7a2fa0')
    if x < 700: return INK
    if x < 714: return hx('a3c0ea')
    if x < 718: return INK
    if x < 726: return hx('fee044')
    if x < 916: return hx('e8b400') if seam else hx('f7c607')
    if x < 930: return hx('d49a00')
    if x < 934: return INK
    return hx('c4ebf0')


def pillar(x, y):
    """Rail support posts (dark navy) in front of the walls."""
    for px0 in (757,):
        if px0 <= x < px0 + 14:
            return hx('162b48') if px0 + 2 <= x < px0 + 12 else INK
    return None


# whole-band repaints where smear fringes escaped the mask
M = M.copy()
M[338:414, 200:934] = True       # walls between the rail and the sea wall
M[414:476, 20:940] = True        # sea wall
M[486:524, 20:985] = True        # floor
M[338:414, 56:70] = True         # post under the lone pillar cap on the left


def sky_right(y, x):
    for xx in range(x + 1, W):
        if not M[y, xx]:
            r, g, b = src[y, xx]
            if b > r + 30:       # sky, not palm trunk
                return src[y, xx]
    return hx('2aa0e0')


ys, xs = np.nonzero(M)
for y, x in zip(ys, xs):
    if y < 312:
        if x < 470:                                          # train cars repeat every 80px
            for k in (1, 2, 3, 4, 5, 6, -1, -2, -3, -4, -5, -6):
                xx = x + 80 * k
                if 0 <= xx < W and not M[y, xx]:
                    out[y, x] = src[y, xx]; break
        elif x < 805:                                        # plain sky / building: nearest clean in the row
            for d in range(1, W):
                if x - d >= 0 and not M[y, x - d]: out[y, x] = src[y, x - d]; break
                if x + d < W and not M[y, x + d]: out[y, x] = src[y, x + d]; break
        else:                                                # yellow dome: mirror its left half
            m = src[y, 1610 - x].astype(int)
            yellow = m[0] > 200 and m[1] > 150 and m[2] < 140
            dark = m.sum() < 120
            if yellow: out[y, x] = hx('f7c607') if x < 870 else hx('d49a00')
            elif dark: out[y, x] = m
            else: out[y, x] = sky_right(y, x)
    elif y < 338:
        out[y, x] = RAIL[y - 312]
    elif y < 414:
        out[y, x] = pillar(x, y) or wall(x, y)
    elif y < 476:
        out[y, x] = SEA[y - 414]
    elif y < 524:
        s = 87.5 + 0.18 * (y - 515)
        c = hx('11bbbb')
        if y < 480: c = hx('13696f')
        elif y < 484: c = hx('65ebe2')
        else:
            for k in range(-7, 8):
                cx = round(501 + k * s)
                if cx - 4 <= x < cx + 4: c = hx('0a7478')
                elif cx + 4 <= x < cx + 8: c = hx('62e8da')
        out[y, x] = c

Image.fromarray(out).save(sys.argv[3], quality=95, subsampling=0)
