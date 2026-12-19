"""Pack a played frame sequence into a grid sheet of unique frames and print its CSS keyframes.

usage: python pack.py STRIP.png FRAME_W FRAME_H ORDER(file: json list or 'seq') OUT.png NAME
"""
import json, sys
import numpy as np
from PIL import Image

strip, fw, fh, order_arg, out, name = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
im = Image.open(strip).convert('RGBA')
frames = [np.asarray(im.crop((i * fw, 0, i * fw + fw, fh))) for i in range(im.size[0] // fw)]
txt = open(order_arg).read() if order_arg != 'seq' else None
order = (json.loads(txt) if txt.strip().startswith('[') else list(map(int, txt.split()))) if txt else list(range(len(frames)))

uniq, remap = [], {}
for i in sorted(set(order)):
    for j, u in enumerate(uniq):
        if np.array_equal(u, frames[i]):
            remap[i] = j; break
    else:
        remap[i] = len(uniq); uniq.append(frames[i])
cols = max(1, min(len(uniq), 2048 // fw))
rows = -(-len(uniq) // cols)
sheet = Image.new('RGBA', (cols * fw, rows * fh))
for j, u in enumerate(uniq):
    sheet.paste(Image.fromarray(u), ((j % cols) * fw, (j // cols) * fh))
sheet.save(out, optimize=True)

n = len(order)
pos = lambda i: f'translate(-{(remap[i] % cols) * fw}px, -{(remap[i] // cols) * fh}px)'
lines, prev = [], None
for k, i in enumerate(order):                     # only emit a step where the frame changes
    if remap[i] != prev:
        lines.append(f'        {k / n * 100:.3f}% {{ transform: {pos(i)}; }}')
        prev = remap[i]
print(f'      @keyframes {name}-frames {{\n' + '\n'.join(lines) + f'\n        100% {{ transform: {pos(order[-1])}; }}\n      }}')
print(f'      .{name}-run {{ animation: {name}-frames {n / 12:.4f}s steps(1, end) infinite; }}')
print(f'<!-- sheet {sheet.size[0]}x{sheet.size[1]}, {len(uniq)} unique of {n} -->', file=sys.stderr)
