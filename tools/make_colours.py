"""python -I tools/make_colours.py [n] : body and stocks in the store's colours, added to dist (run after build_assets.py).
Copies the finished props and points them at a recoloured texture. With n only the first n colours."""
import concurrent.futures as cf, re, shutil, sys, os
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); import build_assets as b
sys.path.insert(0, str(b.V / 'stream-prop')); import map_types
RGB = dict(aluminum_gray=0xB4B6B8, antique_yellow=0xC9A84E, battleship_gray=0x6F767A, brick_red=0x8E2F26, cobalt_blue=0x1F4AA0, coyote_beige=0x9A7B55,
    dark_bronze_brown=0x4F3E2C, dirt_brown=0x6B5138, dune_beige=0xCDB489, engine_gray=0x4A4E52, foliage_green=0x4E6535, galaxy_blue=0x232C5A, glacier_blue=0x9CC4D6,
    gull_gray=0x9A9EA0, iron_gray=0x5C5E60, lake_blue=0x3A6E94, light_bronze_brown=0x8C6B45, military_green=0x4F5633, panther_black=0x1C1C1E, plum_purple=0x5B2C5E,
    ranger_green=0x5B614A, raspberry_pink=0xC22E63, red_fox_orange=0xB5521F, sapphire_blue=0x173A8C, shark_gray=0x7B858D, sierra_brown=0x7D5437, stealth_black=0x26282A,
    sunset_orange=0xE0702A, teal_blue=0x1E7F80, titanium_gray=0x85837E, tungsten_gray=0x696765, wasabi_green=0x9DB548, woodland_green=0x35472B)
PARTS = {'body': 'body', 'stock': 'stock', 'stockl': 'att3', 'stocku': 'att3'}
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
def sheets():
    out = {}
    for s in ('body', 'stock', 'att3'):
        a = np.asarray(Image.open(b.B / f'{s}_d.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)) / 255.
        mask = np.clip((a[..., :1] - a[..., 2:]) / .1, 0, 1); l = lin(a) @ [.2126, .7152, .0722]
        ref = np.full(l.shape, np.median(l[mask[..., 0] > .9]))
        if s == 'att3': mask[:512, :512] = 1; q = l[:512, :512]; ref[:512, :512] = np.median(q[q > .003])   # the light stock is all black: paint all of it
        out[s] = lin(a), mask, np.clip(l / ref, 0, 1.8)[..., None]
    return out
def paint(sheet, c):
    a, mask, shade = sheet; v = RGB[c]; rgb = lin(np.array([v >> 16, v >> 8 & 255, v & 255]) / 255.)
    return Image.fromarray((srgb(np.clip(a * (1 - mask) + mask * shade * rgb, 0, 1)) * 255).round().astype('uint8'))
def main():
    lua = re.search(r'M\.COLOURS = \{(.*?)\}', (b.P / 'scripts/lib/kriss_vector_parts.luau').read_text(), re.S).group(1)
    assert re.findall(r'"(\w+)"', lua) == sorted(RGB), 'colour list differs from the script'
    sh = sheets(); out = b.B / 'colours'; out.mkdir(exist_ok=True); names = sorted(RGB)[:int(sys.argv[1]) if len(sys.argv) > 1 else None]
    t = b.run(b.V / 'stream-texture/stream_texture.py', 'list', '--pool', b.G / 'weapons/ttdb_weapons.ttpf')
    tpl = '0x' + re.search(r'^\s*\d+ ([0-9A-F]{16}) BC7_UNORM_SRGB\s+1024x1024 mips 9 mode 0', t, re.M).group(1)
    A = b.D / 'mods/stream/addon'; typ, flags = b.donor()[1]
    def one(s, c):
        p = out / f'{s}_{c}.png'; paint(sh[s], c).save(p)
        tex = b.texture(f'kv_{s}_{c}', p, 'weapons/ttdb_weapons.ttpf', tpl)[0]
        for n in [n for n, k in PARTS.items() if k == s]:
            z = A / f'kv_{n}_{c}.zdr'; shutil.copy(A / f'kv_{n}.zdr', z)   # a drawable does not hold its own name
            b.run(b.V / 'stream-texture/stream_texture.py', 'slot', z, '--slot', 'DiffuseTex', '--texture', tex)
            z.with_suffix('.ztyp').write_bytes(map_types.resource(map_types.make(typ.read_bytes(), b.DONOR.name, f'kv_{n}_{c}'), *(int(x, 16) for x in flags.split(','))))
        return s, c, tex
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(lambda x: one(*x), [(s, c) for c in names for s in sh]): print(*r)
if __name__ == '__main__': main()
