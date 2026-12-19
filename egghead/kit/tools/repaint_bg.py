"""Repaint the smeared fill behind Franky and Chopper (x 156..372) band by band.
usage: python repaint_bg.py IN.jpg OUT.jpg"""
import sys
import numpy as np
from PIL import Image

src = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.int16)
a = src.copy()
X0, X1 = 156, 372
H = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.int16)

# 1. dome above the train: mirror the clean right half (axis x=324.5), relight teal shadow to green
for y in range(184, 274):
    for x in range(186, 325):
        p = src[y, 649 - x]
        r, g, b = p
        if not (g > b + 20 or r + g + b < 200):     # mirrored pixel is sky: leave the left sky alone
            continue
        if r < 0x40 and g > 0x70 and b > 0x50:      # right-side teal shadow band
            p = H('2ccf28')
        a[y, x] = p
for y in range(244, 274):                           # smear just left of the train nose
    for x in range(325, 349):
        if not (src[y, x][1] > 0xb8 and src[y, x][0] < 0x50):
            a[y, x] = H('2ccf28')
for y in range(196, 242):                           # keep the original highlight spot
    for x in range(252, 306):
        r, g, b = src[y, x]
        if r > 90 and g > 200 and b < 200:
            a[y, x] = src[y, x]

# 2. train + rail beam: tile one car (80px period) from the clean cars on the left
for y in range(274, 338):
    for x in range(X0, 349):
        a[y, x] = src[y, 44 + (x - 28) % 80]

# 3. below the rail: dome base wall inside x>=190, pale sky outside
for y in range(338, 414):
    for x in range(X0, X1):
        if x < 188:
            a[y, x] = H('c1e9f5')
        elif x < 192:
            a[y, x] = H('0c1430')
        elif x < 200:
            a[y, x] = H('3dc44c')
        else:
            a[y, x] = H('0d9158') if (y - 338) % 24 < 20 else H('0b7d4c')   # panel seams
a[338:342, X0:X1] = H('000410')                    # shadow under the beam

# 4. sea wall: tile 40 clean columns right of Nami (stripes are horizontal)
for y in range(412, 476):
    for x in range(X0, X1):
        a[y, x] = src[y, 452]

# 5. floor: perspective tiles, lines converge on x=501
FLOOR, DARK, LIGHT = H('11bbbb'), H('0a7478'), H('62e8da')
for y in range(476, 518):
    for x in range(X0, X1):
        a[y, x] = FLOOR
    s = 87.5 + 0.18 * (y - 515)
    for k in range(-6, 0):
        cx = 501 + k * s
        for x in range(int(cx) - 4, int(cx) + 4):
            if X0 <= x < X1:
                a[y, x] = DARK
        for x in range(int(cx) + 4, int(cx) + 8):
            if X0 <= x < X1:
                a[y, x] = LIGHT
a[472:476, X0:X1] = H('000811')
a[476:480, X0:X1] = H('13696f')
a[480:484, X0:X1] = H('65ebe2')

Image.fromarray(a.astype(np.uint8)).save(sys.argv[2], quality=95, subsampling=0)
