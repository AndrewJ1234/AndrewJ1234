"""Build ../egghead-crew.svg from template.svg by inlining every image it links to.

GitHub renders README SVGs without loading linked files, so each layer
(background, characters, fx) is edited as its own image here and embedded at build time.
Run: python3 egghead/build.py
"""
import base64, re
from pathlib import Path

HERE = Path(__file__).parent
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg'}

def inline(m):
    f = HERE / m.group(1)
    return f'href="data:{MIME[f.suffix]};base64,{base64.b64encode(f.read_bytes()).decode()}"'

svg = re.sub(r'href="([^"#:]+\.(?:png|jpg))"', inline, (HERE / 'template.svg').read_text())
(HERE.parent / 'egghead-crew.svg').write_text(svg)
print(f'egghead-crew.svg: {len(svg):,} bytes')
