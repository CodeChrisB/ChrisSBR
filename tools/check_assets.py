"""python check_assets.py : reads the built game files back with an independent decoder (Modmee's) and compares with the OBJ."""
import sys, struct, os, glob, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); D = H + '/../dist/files/mods/'
sys.path.insert(0, 'D:/Coding/GTA6Mods/_extracted/tools/ModmeeCharacterEditor-0.42.4-Universal/tools/characters')
from gta6imp import rsc, drawable as d
keys = set()
for f in glob.glob(D + 'textures/kriss_vector/*.dgtex'):
    h = open(f, 'rb').read(); assert h[:4] == b'DGTX' and len(h) == 512 + struct.unpack_from('<I', h, 0x28)[0], f
    keys.add(struct.unpack_from('<Q', h, 0x10)[0])
for n in ('body', 'trigger', 'handle', 'bolt', 'mag', 'stock', 'sight', 'barrel', 'supp', 'grip', 'magmed', 'suppl', 'magsm', 'triggerc', 'gripf', 'gript', 'gripa', 'stockl', 'stocku', 'laser', 'laserf', 'fold', 'aim', 'aimf', 'rmr', 'rmrf', 'barska', 'acog', 'eo', 'eof', 'rail', 'pgrip', 'shop_body', 'shop_stock'):
    b = open(D + f'stream/addon/kv_{n}.zdr', 'rb').read(); v, g = struct.unpack_from('<II', b, 8); v &= 0x7FFFFFF0; g &= 0x7FFFFFF0
    assert b[:4] == b'RSC8' and len(b) == 16 + v + g
    r = rsc.Resource(bytearray(b[16:16+v]), bytearray(b[16+v:])); bufs = d.find_buffers(r); geo = d.find_geometries(r, bufs)
    q = geo[0]; vb, ib = bufs[q['vb']], bufs[q['ib']]
    m = d.decode_geometry(bytes(r.gfx[vb.gfx_off:vb.gfx_off+vb.bytes]), bytes(r.gfx[ib.gfx_off:ib.gfx_off+ib.bytes]))
    o = np.array([[float(x) for x in l.split()[1:4]] for l in open(H + f'/../build/w_{n}.obj') if l[:2] == 'v '])
    uv = np.array([[float(x) for x in l.split()[1:3]] for l in open(H + f'/../build/w_{n}.obj') if l[:3] == 'vt ']); uv[:, 1] = 1 - uv[:, 1]
    nt = sum(l[:2] == 'f ' for l in open(H + f'/../build/w_{n}.obj'))
    assert np.abs(m['pos'].min(0) - o.min(0)).max() < 1e-4 and np.abs(m['pos'].max(0) - o.max(0)).max() < 1e-4, n
    assert len(m['tris']) == nt, (n, len(m['tris']), nt)
    assert np.abs(m['uv0'].min(0) - uv.min(0)).max() < 2e-3 and np.abs(m['uv0'].max(0) - uv.max(0)).max() < 2e-3, (n, m['uv0'].min(0), uv.min(0))
    t = m['pos'][m['tris']]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); out = (fn * m['normal'][m['tris']].mean(1)).sum(1)
    assert (out >= -1e-12).mean() > .97, (n, (out >= 0).mean())
    assert sum(struct.pack('<Q', k) in b for k in keys) == 3, (n, 'textures not linked')
    print('asset ok: kv_' + n, len(m['pos']), 'vertices', nt, 'triangles, faces outward', round(float((out >= 0).mean()), 3))
# colours: the same model as the plain part, with a texture of its own
own = {os.path.basename(f)[3:-6]: struct.unpack_from('<Q', open(f, 'rb').read(24), 0x10)[0] for f in glob.glob(D + 'textures/kriss_vector/kv_*.dgtex')}
assert len(set(own.values())) == len(own), 'two textures share a key'
SHEET = {'body': 'body', 'stock': 'stock', 'stockl': 'att3', 'stocku': 'att3'}; n = 0
for s, sheet in SHEET.items():
    a = open(D + f'stream/addon/kv_{s}.zdr', 'rb').read()
    for c in [k[5:] for k in own if k.startswith('body_') and k != 'body_d' and k != 'body_n']:
        b = open(D + f'stream/addon/kv_{s}_{c}.zdr', 'rb').read(); k = struct.pack('<Q', own[f'{sheet}_{c}'])
        at = a.index(struct.pack('<Q', own[sheet + '_d']))   # 16 bytes before the key: the name's 32-bit hash
        assert b.index(k) == at and len(a) == len(b) and a[:at-16] == b[:at-16] and a[at-12:at] == b[at-12:at] and a[at+8:] == b[at+8:], (s, c)
        assert os.path.exists(D + f'stream/addon/kv_{s}_{c}.ztyp'); n += 1
assert n == 33 * 4, n; print('colours ok:', n, 'props')
