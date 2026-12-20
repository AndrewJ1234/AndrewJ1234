"""Pose Franky for his passinho (Jamal) dance: one full-canvas PNG per pose.

Rigs the source parts in characters/franky/*.png (cut from the original art):
torso, two arms (rotate at the shoulder), two legs split at the knee (2-bone IK
from hip to foot). Each pose is written to characters/franky/poses/<name>.png,
and the Franky block in template.svg is regenerated between its markers.
Also repairs background.jpg behind Franky so moving limbs reveal real background.

Run: python3 egghead/franky_dance.py && python3 egghead/build.py
Needs: pillow numpy
"""
import math, re
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
SRC, OUT = HERE / 'characters/franky', HERE / 'characters/franky/poses'
W, H = 1004, 554
PARTS = {'arm-left': (162, 270), 'arm-right': (285, 271), 'leg-left': (214, 377),
         'leg-right': (255, 377), 'torso': (206, 213)}
BEAT, HOLD = 0.25, 4.0   # seconds per dance beat; rest hold after the routine

def canvas(name):
    a = np.zeros((H, W, 4), np.uint8)
    im = np.array(Image.open(SRC / f'{name}.png').convert('RGBA'))
    x, y = PARTS[name]; a[y:y + im.shape[0], x:x + im.shape[1]] = im
    return a

def largest_blob(m):
    """Keep the biggest 8-connected region (drops background specks)."""
    lab = np.zeros(m.shape, int); best, n = (0, 0), 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]: continue
        n += 1; stack, size = [(y0, x0)], 0; lab[y0, x0] = n
        while stack:
            y, x = stack.pop(); size += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; stack.append((yy, xx))
        best = max(best, (size, n))
    return lab == best[1]

raw = {n: canvas(n) for n in PARTS}
src_alpha = {n: raw[n][..., 3] > 0 for n in PARTS}
tight = {}
for n, a in raw.items():
    r, g, b = (a[..., i].astype(int) for i in range(3))
    floor = (g > r + 25) & (b > r + 10)            # teal floor / rail, never on Franky
    if n == 'torso': floor &= np.arange(H)[:, None] > 330   # his hair is teal-ish
    floor |= (g > r + 15) & (g > b + 5)            # dome-green fringe left on outlines
    tight[n] = largest_blob(src_alpha[n] & ~floor)

# ---- background: real pixels where the old cut-outs grabbed background, row-fill under Franky
bg = np.array(Image.open(HERE / 'background.jpg').convert('RGB'))
for n in PARTS:
    keep = src_alpha[n] & ~tight[n]; bg[keep] = raw[n][..., :3][keep]
body = np.zeros((H, W), bool)
for m in tight.values(): body |= m
body[1:] |= body[:-1]; body[:-1] |= body[1:]; body[:, 1:] |= body[:, :-1]; body[:, :-1] |= body[:, 1:]
for y in np.nonzero(body.any(1))[0]:
    row, hole = bg[y].astype(float), body[y]
    xs = np.nonzero(~hole)[0]
    hx = np.nonzero(hole)[0]   # copy the nearest real pixel in the row: crisp, no smeared gradients
    near = xs[np.clip(np.searchsorted(xs, hx), 1, len(xs) - 1) - 1]
    right = xs[np.clip(np.searchsorted(xs, hx), 0, len(xs) - 1)]
    row[hx] = row[np.where(hx - near <= right - hx, near, right)]
    bg[y] = row.astype(np.uint8)
Image.fromarray(bg).save(HERE / 'background.jpg', quality=95, subsampling=0)

# ---- rig pieces
def piece(n, mask):
    a = raw[n].copy(); a[..., 3] = np.where(mask, 255, 0); return Image.fromarray(a)

KNEE_Y = 438   # thighs start at y 404: above that the shorts belong to the torso
rows = np.arange(H)[:, None]
shadow_mask = np.zeros((H, W), bool)
legs = {}
for side, n, hip, knee, ankle in (('L', 'leg-left', (238, 402), (237, KNEE_Y), (235, 496)),
                                  ('R', 'leg-right', (278, 402), (279, KNEE_Y), (281, 496))):
    m = tight[n]; a = raw[n]
    shade = m & (rows >= 500) & (a[..., :3].max(2) < 70)   # ground shadow stays put
    shadow_mask |= shade; m = m & ~shade
    legs[side] = dict(thigh=piece(n, m & (rows >= 404) & (rows < KNEE_Y + 2)), shin=piece(n, m & (rows >= KNEE_Y - 2)),
                      hip=hip, knee=knee, ankle=ankle,
                      out=-1 if side == 'L' else 1)
sh = np.zeros((H, W, 4), np.uint8)
for n in ('leg-left', 'leg-right'):
    m = shadow_mask & src_alpha[n]; sh[m, :3] = raw[n][m, :3]; sh[m, 3] = 255
shadow = Image.fromarray(sh)
torso = piece('torso', tight['torso'])
arms = {'L': (piece('arm-left', tight['arm-left']), (205, 288)),
        'R': (piece('arm-right', tight['arm-right']), (305, 288))}

def place(img, pivot, cw_deg, dx, dy, mirror=False):
    if mirror: img = img.transpose(Image.FLIP_LEFT_RIGHT).transform(
        img.size, Image.AFFINE, (1, 0, W - 1 - 2 * pivot[0], 0, 1, 0))
    return img.rotate(-cw_deg, Image.NEAREST, center=pivot, translate=(dx, dy))

def ang(v): return math.degrees(math.atan2(v[1], v[0]))

def ik(h, f, l1, l2, bend):
    """Knee for hip h, foot f; bend=-1 knee to the left of the hip->foot line, +1 right."""
    dx, dy = f[0] - h[0], f[1] - h[1]; d = min(math.hypot(dx, dy), l1 + l2 - 1e-6)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx) + bend * -a
    return (h[0] + l1 * math.cos(base), h[1] + l1 * math.sin(base))

def leg(L, body, foot, knee, mirror):
    h0, k0, f0 = L['hip'], L['knee'], L['ankle']
    l1, l2 = math.dist(h0, k0), math.dist(k0, f0)
    h = (h0[0] + body[0], h0[1] + body[1]); f = (f0[0] + foot[0], f0[1] + foot[1])
    toward = {'out': L['out'], 'in': -L['out']}[knee]   # screen-x direction the knee pushes
    k = ik(h, f, l1, l2, toward)
    th = place(L['thigh'], h0, ang((k[0] - h[0], k[1] - h[1])) - ang((k0[0] - h0[0], k0[1] - h0[1])),
               round(h[0] - h0[0]), round(h[1] - h0[1]))
    sh = place(L['shin'], k0, ang((f[0] - k[0], f[1] - k[1])) - ang((f0[0] - k0[0], f0[1] - k0[1])),
               round(k[0] - k0[0]), round(k[1] - k0[1]), mirror)
    return th, sh

def pose(body=(0, 0), fl=(0, 0), fr=(0, 0), kl='out', kr='out', ml=False, mr=False, al=0, ar=0):
    out = Image.new('RGBA', (W, H)); out.alpha_composite(shadow)
    for side, foot, kn, mi in (('L', fl, kl, ml), ('R', fr, kr, mr)):
        th, sh = leg(legs[side], body, foot, kn, mi); out.alpha_composite(sh); out.alpha_composite(th)
    for side, a in (('L', al), ('R', ar)):
        img, pv = arms[side]; out.alpha_composite(place(img, pv, a, *body))
    out.alpha_composite(place(torso, (0, 0), 0, *body))
    return out

# Passinho vocabulary: bouncy knees in/out, heel-out twists, quick kicks, loose arms.
POSES = {
    'rest':    dict(),
    'in':      dict(body=(0, 3), kl='in', kr='in', ml=True, mr=True, al=4, ar=-1),
    'out':     dict(body=(0, 4), al=-2, ar=1),
    'kick-l':  dict(body=(4, 2), fl=(-6, -10), kr='in', al=5),
    'kick-r':  dict(body=(-4, 2), fr=(6, -10), kl='in', al=-3, ar=-1),
    'twist-l': dict(body=(-4, 3), fl=(-4, 0), fr=(-4, 0), ml=True, kr='in', al=4),
    'twist-r': dict(body=(4, 3), fl=(4, 0), fr=(4, 0), mr=True, kl='in', al=-2, ar=-1),
    'swivel':  dict(body=(0, 2), fl=(-2, 0), fr=(2, 0), ml=True, kl='in', al=3),
}
ROUTINE = ['in', 'out', 'in', 'out', 'kick-l', 'out', 'kick-r', 'out',
           'twist-l', 'twist-r', 'twist-l', 'twist-r', 'in', 'out', 'swivel', 'rest']

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for name, kw in POSES.items():
        pose(**kw).save(OUT / f'{name}.png', optimize=True)
    total = len(ROUTINE) * BEAT + HOLD
    pct = lambda t: f'{100 * t / total:.3f}'.rstrip('0').rstrip('.') + '%'
    css, svg = [], []
    for name in POSES:
        beats = [i for i, p in enumerate(ROUTINE) if p == name]
        on = [(i * BEAT, (i + 1) * BEAT) for i in beats]
        if name == 'rest': on.append((len(ROUTINE) * BEAT, total))
        merged = []
        for t0, t1 in on:
            if merged and abs(merged[-1][1] - t0) < 1e-9: merged[-1] = (merged[-1][0], t1)
            else: merged.append((t0, t1))
        on = merged
        frames = [] if on and on[0][0] == 0 else ['0% { opacity: 0; }']
        for t0, t1 in on:
            frames += [f'{pct(t0)} {{ opacity: 1; }}', f'{pct(t1)} {{ opacity: 0; }}' if t1 < total else '']
        css.append(f'@keyframes fkp-{name} {{ {" ".join(f for f in frames if f)} }}')
        css.append(f'.fkp-{name} {{ animation: fkp-{name} {total:g}s step-end infinite; }}')
        svg.append(f'    <image class="fkp fkp-{name}" href="characters/franky/poses/{name}.png" '
                   f'x="0" y="0" width="{W}" height="{H}"/>')
    t = (HERE / 'template.svg').read_text()
    t = re.sub(r'(/\* franky:begin \*/).*?(\n\s*/\* franky:end \*/)', lambda m: m[1] + '\n' + '\n'.join(css) + m[2], t, flags=re.S)
    t = re.sub(r'(<!-- franky:begin -->).*?(\n\s*<!-- franky:end -->)', lambda m: m[1] + '\n' + '\n'.join(svg) + m[2], t, flags=re.S)
    (HERE / 'template.svg').write_text(t)
    print(f'{len(POSES)} poses, routine {total:g}s')
