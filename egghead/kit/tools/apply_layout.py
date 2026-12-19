"""Write character positions, sprite sheets and animation timing into template.svg, then run build.py.
Edit POS / SHEETS. Animation CSS comes from pack.py output saved as work/NAME_css.txt.
usage: python apply_layout.py ../template.svg   (run from kit/)
"""
import os
import re, sys
POS = {  # full-canvas layers: x offset. windows: (x, y)
    'jinbe': -24, 'nami': 104, 'sanji': 127, 'usopp': 89, 'robin': 59, 'brook': 41,
    'chopper': (319, 313), 'zoro': (438, 309), 'luffy': (603, 184)}
SHEETS = {'chopper': (192, 192, 576, 192), 'zoro': (248, 216, 1736, 216)}   # frame w,h, sheet w,h
p = sys.argv[1]; s = open(p).read()
for n, v in POS.items():
    if isinstance(v, int):
        s, k = re.subn(r'(<image class="px" href="characters/%s\.png") x="-?\d+"' % n, r'\1 x="%d"' % v, s)
    else:
        s, k = re.subn(r'<svg x="-?\d+" y="-?\d+"( width="\d+" height="\d+" viewBox="[^"]+" overflow="hidden"><image class="px %s-run")' % n,
                       r'<svg x="%d" y="%d"\1' % v, s)
    assert k == 1, n
for n, (fw, fh, sw, sh) in SHEETS.items():
    s, k = re.subn(r'width="\d+" height="\d+" viewBox="0 0 \d+ \d+" overflow="hidden"><image class="px %s-run" href="characters/%s\.png" width="\d+" height="\d+"' % (n, n),
                   f'width="{fw}" height="{fh}" viewBox="0 0 {fw} {fh}" overflow="hidden"><image class="px {n}-run" href="characters/{n}.png" width="{sw}" height="{sh}"', s)
    assert k == 1, n
for n in SHEETS:
    css = f'work/{n}_css.txt'
    if not os.path.exists(css):
        continue
    lines = open(css).read().strip().split('\n')
    kf = '\n'.join(l for l in lines if not l.strip().startswith('.')) + '\n'
    run = next(l for l in lines if l.strip().startswith(f'.{n}-run'))
    i = s.index(f'      @keyframes {n}-'); j = s.index('\n      }\n', i) + len('\n      }\n')
    s = s[:i] + kf + s[j:]
    s, k = re.subn(r'      \.%s-run\s*\{[^}]*\}' % n, run, s, count=1); assert k == 1, n
open(p, 'w').write(s)
