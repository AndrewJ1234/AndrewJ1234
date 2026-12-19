"""Turn snapped frames into a sprite strip + play order for pack.py.

usage: python make_strip.py FRAMES.npy SCALE X0 X1 Y0 Y1 KEEP ORDER OUT.png
  SCALE        banner px per art px (4 for the whole set; Chopper uses 3)
  X0 X1 Y0 Y1  crop box in art px (same for every frame, so feet never drift)
  KEEP         comma list of frame indexes to use, e.g. 0,1,2,3,4,9,10
  ORDER        play order over KEEP positions at 12fps, json list, e.g. "[0,0,0,1,2,1]"
  --idle EYES  add a 1px upper-body bob + blink to frame 0 only (for a single still).
               EYES = x0:x1:y0,x0:x1:y0 (eye boxes, 4 rows tall from y0), legs below row LEGS=50
Writes OUT.png and OUT.order.json; then run pack.py OUT.png FW FH OUT.order.json SHEET.png NAME.
"""
import json, sys
import numpy as np
from PIL import Image

fr = np.load(sys.argv[1]); S = int(sys.argv[2])
X0, X1, Y0, Y1 = map(int, sys.argv[3:7])
keep = [int(i) for i in sys.argv[7].split(',')]
order = json.loads(sys.argv[8]); out = sys.argv[9]
frames = [fr[i, Y0:Y1, X0:X1] for i in keep]

if '--idle' in sys.argv:
    eyes = [tuple(map(int, e.split(':'))) for e in sys.argv[sys.argv.index('--idle') + 1].split(',')]
    a = frames[0]; LEGS = 50 - Y0
    TAN = a[eyes[0][2] - Y0, eyes[0][1] + 2].copy(); DARK = a[eyes[0][2] - Y0 - 1, eyes[0][0] - 1].copy()

    def bob(f):
        g = f.copy(); g[1:LEGS] = f[0:LEGS - 1]; g[0] = 0; return g

    def blink(f, dy=0):
        g = f.copy()
        for x0, x1, y0 in eyes:
            y = y0 - Y0 + dy; box = g[y:y + 4, x0 - X0:x1 - X0]
            eye = (box[..., :3].astype(int).sum(2) < 200) | (box[..., :3].min(2) > 220)
            box[eye] = TAN; g[y + 2, x0 - X0:x1 - X0][eye.any(0)] = DARK
        return g
    frames = [a, bob(a), blink(a), blink(bob(a), 1)]

big = [np.array(Image.fromarray(f).resize((f.shape[1] * S, f.shape[0] * S), Image.NEAREST)) for f in frames]
Image.fromarray(np.hstack(big)).save(out)
json.dump(order, open(out.replace('.png', '.order.json'), 'w'))
print(f'frame {big[0].shape[1]}x{big[0].shape[0]}, {len(big)} frames, {len(order)} steps = {len(order) / 12:.2f}s')
