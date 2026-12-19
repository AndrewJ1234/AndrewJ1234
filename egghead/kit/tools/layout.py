"""Layout A: equal gaps between each character's extents across the banner. Prints the x shift per character.
Edit EXT when a sprite changes (left/right edge in banner px, measured at the character's current position).
For windowed sprites (franky/chopper/zoro/luffy) the shift is added to the window's x.
"""
EXT = {'jinbe': (48, 179), 'franky': (148, 367), 'chopper': (21, 170), 'nami': (368, 427), 'zoro': (76, 223),
       'luffy': (499, 596), 'sanji': (596, 671), 'usopp': (692, 755), 'robin': (768, 847), 'brook': (848, 939)}
WIN_X = {'franky': 144, 'chopper': 0, 'zoro': 0, 'luffy': 459}   # current window x (chopper/zoro: offsets measured from 0)
L, R = 24, 980
gap = (R - L - sum(r - l for l, r in EXT.values())) / (len(EXT) - 1)
x, out = L, {}
for n, (l, r) in EXT.items():
    out[n] = round(x - l) + WIN_X.get(n, 0); x += (r - l) + gap
print(f'gap {gap:.1f}px (negative = slight overlap)')
print(out)
