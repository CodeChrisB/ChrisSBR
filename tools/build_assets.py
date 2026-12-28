"""python -I build_assets.py : OBJ + atlas -> dist files (mods/stream/addon/*.zdr+ztyp, mods/textures/*.dgtex, sounds).
Jobs run side by side. Needs the VISE repo (MIT) and one add-on prop pair made from VISE's default donor."""
import concurrent.futures as cf, glob, os, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
P = Path(__file__).resolve().parent.parent; B = P / 'build'; D = P / 'dist' / 'files'
V = (Path.home() / 'gta6-analysis/vise-src/VISE/scripts')
G = Path('D:/GameLauncher/GTAVI/Grand Theft Auto VI/game/data/ttdb')
DONOR = Path('D:/Coding/GTA6Mods/_extracted/maps/Real-Florida-Overhaul-Lite-v2-8-1/bin/mods/stream/addon/bigw_cornhole')
PROPS = ['body', 'trigger', 'handle', 'bolt', 'mag', 'stock', 'sight', 'barrel', 'supp', 'grip', 'magmed',
         'suppl', 'magsm', 'triggerc', 'gripf', 'gript', 'gripa', 'stockl', 'stocku', 'laser', 'laserf', 'fold', 'aim', 'aimf', 'rmr', 'rmrf', 'barska', 'acog', 'eo', 'eof', 'rail', 'pgrip']
# Second copies for the store preview only: the shop's light bleaches the sand colour. FACTOR (linear light, r g b) was
# worked out from a store photo so that the gun looks there like its texture; the sand parts change, black stays.
SHOP = {'shop_body': 'body', 'shop_stock': 'stock'}; FACTOR = (1.21, .96, .63); PROPS += SHOP
SHEET = {'shop_body': 'shop_body', 'shop_stock': 'shop_stock', 'body': 'body', 'trigger': 'body', 'stock': 'stock', 'sight': 'sight', 'supp': 'att', 'grip': 'att', 'magmed': 'att',
         'gripf': 'att2', 'gript': 'att2', 'gripa': 'att2', 'laser': 'att2', 'stockl': 'att3', 'stocku': 'att3', 'laserf': 'att3', 'aim': 'att3',
         'eo': 'att4', 'eof': 'att4', 'acog': 'att4', 'rmr': 'att4', 'barska': 'att5', 'aimf': 'att5', 'rmrf': 'att5', 'suppl': 'att5', 'fold': 'sight', 'rail': 'att6', 'pgrip': 'att6'}   # texture sheet, the rest: small
def run(*a):
    r = subprocess.run([sys.executable, '-I', *map(str, a)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{a}\n{r.stdout}{r.stderr}')
    return r.stdout
def donor():
    """The loose pair without its 16-byte heads = what VISE's tool calls an extracted donor."""
    out = []
    for ext in ('.zdr', '.ztyp'):
        b = Path(str(DONOR) + ext).read_bytes(); f = np.frombuffer(b, '<u4', 4)
        p = B / ('donor' + ext); p.write_bytes(b[16:]); out.append((p, f'{f[2]:#x},{f[3]:#x}'))
    return out
def texture(name, png, pool, template, *extra):
    o = D / 'mods/textures/kriss_vector' / (name + '.dgtex')
    t = run(V / 'stream-texture/stream_texture.py', 'add', '--pool', G / pool, '--template', template, '--png', png, '--name', name, '--out', o, *extra)
    return re.search(r"added texture '([^']+)'", t).group(1), t.splitlines()[-3] if len(t.splitlines()) > 2 else t
def prop(name, d):
    (dr, df), (ty, tf) = d
    # weapon space: +x muzzle, +z up. The OBJ is +y muzzle: (x, y, z) -> (y, -x, z)
    src, dst = B / f'kv_{name}.obj', B / f'w_{name}.obj'
    turn = lambda l: '{} {} {:.6f} {}\n'.format(l.split()[0], l.split()[2], -float(l.split()[1]), l.split()[3]) if l[:2] in ('v ', 'vn') else l
    dst.write_text(''.join(turn(l) for l in open(src)))
    return run(V / 'stream-prop/stream_prop.py', '--obj', dst, '--name', 'kv_' + name, '--out', D / 'mods/stream', '--donor-dr', dr, '--dr-flags', df,
               '--donor-typ', ty, '--typ-flags', tf, '--donor-model', DONOR.name, '--lod-dist', '30,60,120,9998')
def shop_colour(name, src):
    a = np.asarray(Image.open(B / f'{src}_d.png').convert('RGB')) / 255.
    lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    sand = np.clip((a[..., :1] - a[..., 2:]) / .1, 0, 1)  # 0 for grey and black, 1 for sand, soft in between
    lin = np.clip(lin * (1 + sand * (np.array(FACTOR) - 1)), 0, 1)
    out = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
    Image.fromarray((out * 255).round().astype('uint8')).save(B / f'{name}_d.png')
    shutil.copy(B / f'{src}_n.png', B / f'{name}_n.png'); shutil.copy(B / f'kv_{src}.obj', B / f'kv_{name}.obj')
def main():
    for f in (P / 'paint').glob('*.png'): shutil.copy(f, B)   # sheets touched up by hand win over the baked ones
    for n, src in SHOP.items(): shop_colour(n, src)
    shutil.rmtree(D, ignore_errors=True); (D / 'mods/textures/kriss_vector').mkdir(parents=True)
    Image.new('RGB', (4, 4), (255, 255, 255)).save(B / 'white.png')
    W = 'weapons/ttdb_weapons.ttpf'
    with cf.ThreadPoolExecutor(6) as ex:
        d = donor()
        tex = {k: {'DiffuseTex': ex.submit(texture, f'kv_{k}_d', B / f'{k}_d.png', W, COLOUR),
                   'BumpTex': ex.submit(texture, f'kv_{k}_n', B / f'{k}_n.png', W, NORMAL, '--normal-map')} for k in ('body', 'stock', 'sight', 'small', 'att', 'att2', 'att3', 'att4', 'att5', 'att6', *SHOP)}
        white = ex.submit(texture, 'kv_vector_white', B / 'white.png', W, '0x59932052CC65CBEE')
        ic = ex.submit(run, V / 'stream-texture/stream_texture.py', 'replace', '--pool', G / 'ui/ttdb_ui.ttpf', '--name', 'weaponspec_smg_compact_default', '--png', B / 'icon.png', '--out', D / 'mods/textures/kriss_vector/icon.dgtex')
        pr = [ex.submit(prop, n, d) for n in PROPS]
        for f in pr: print(f.result().strip())
        print(ic.result().strip())
        names = {k: {s: f.result()[0] for s, f in t.items()} | {'0x2C8D7182': white.result()[0]} for k, t in tex.items()}
    print(names)
    for n in PROPS:
        z = D / f'mods/stream/addon/kv_{n}.zdr'
        for s, t in names[SHEET.get(n, 'small')].items(): run(V / 'stream-texture/stream_texture.py', 'slot', z, '--slot', s, '--texture', t)
    print(run(V / 'stream-texture/stream_texture.py', 'slots', D / 'mods/stream/addon/kv_body.zdr'))
def template(kind):
    t = run(V / 'stream-texture/stream_texture.py', 'list', '--pool', G / 'weapons/ttdb_weapons.ttpf')
    return '0x' + re.search(r'^\s*\d+ ([0-9A-F]{16}) ' + kind + r'\s+2048x2048 mips 10 mode 0', t, re.M).group(1)
if __name__ == '__main__':
    NORMAL, COLOUR = template('BC7_UNORM'), template('BC7_UNORM_SRGB'); main()
