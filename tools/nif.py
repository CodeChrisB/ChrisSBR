"""Minimal Fallout 4 NIF reader (bs 130): nodes, transforms, BSTriShape geometry.  python -I nif.py file.nif... prints the tree."""
import struct, sys
import numpy as np
class Nif:
    def __init__(s, path):
        b = s.b = open(path, 'rb').read(); o = b.index(b'\n') + 1
        _v, _e, _u, nb, s.bs = struct.unpack_from('<IBIII', b, o); o += 17
        assert s.bs == 130, s.bs
        for _ in range(4): o += 1 + b[o]          # author, process, export, max path
        nt, = struct.unpack_from('<H', b, o); o += 2; T = []
        for _ in range(nt):
            n, = struct.unpack_from('<I', b, o); T.append(b[o+4:o+4+n].decode('cp1252')); o += 4 + n
        idx = struct.unpack_from(f'<{nb}H', b, o); o += 2 * nb
        sz = struct.unpack_from(f'<{nb}I', b, o); o += 4 * nb
        ns, _ = struct.unpack_from('<II', b, o); o += 8; s.S = []
        for _ in range(ns):
            n, = struct.unpack_from('<I', b, o); s.S.append(b[o+4:o+4+n].decode('cp1252')); o += 4 + n
        ng, = struct.unpack_from('<I', b, o); o += 4 + 4 * ng
        s.blocks = []
        for i, z in zip(idx, sz): s.blocks.append((T[i], o, z)); o += z
        s.nodes, s.parent = {}, {}
        for i, (t, off, z) in enumerate(s.blocks):
            if t in ('NiNode', 'BSFadeNode', 'BSLeafAnimNode', 'BSOrderedNode', 'NiSwitchNode', 'BSTriShape', 'BSSubIndexTriShape', 'BSMeshLODTriShape'): s._av(i, t, off)
    def _str(s, i): return s.S[i] if 0 <= i < len(s.S) else ''
    def _av(s, i, t, o):
        b = s.b; name, ne = struct.unpack_from('<iI', b, o); o += 8 + 4 * ne + 4
        flags, = struct.unpack_from('<I', b, o); o += 4
        f = struct.unpack_from('<13f', b, o); o += 52 + 4
        M = np.eye(4); M[:3, :3] = np.array(f[3:12]).reshape(3, 3) * f[12]; M[:3, 3] = f[:3]
        d = s.nodes[i] = dict(type=t, name=s._str(name), M=M, flags=flags)
        if 'Shape' not in t:
            n, = struct.unpack_from('<I', b, o); ch = struct.unpack_from(f'<{n}i', b, o + 4)
            for c in ch: s.parent[c] = i
            return
        o += 16; skin, shader, alpha = struct.unpack_from('<3i', b, o); o += 12
        desc, nt, nv, size = struct.unpack_from('<QIHI', b, o); o += 18
        d['skin'], d['alpha'] = skin, alpha
        if shader >= 0: d['mat'] = s._str(struct.unpack_from('<i', b, s.blocks[shader][1])[0])
        if not size: d['v'] = np.zeros((0, 3)); d['t'] = np.zeros((0, 3), int); return
        st = (desc & 15) * 4; fl = desc >> 44
        raw = np.frombuffer(b, 'u1', st * nv, o).reshape(nv, st)
        full = fl & 0x400
        at = lambda k: ((desc >> (4 * k)) & 15) * 4
        p = raw[:, :12].copy().view('<f4') if full else raw[:, :6].copy().view('<f2')
        d['v'] = p.astype(float)
        u = at(2); d['uv'] = raw[:, u:u+4].copy().view('<f2').astype(float)
        n_ = at(4); d['n'] = raw[:, n_:n_+3] / 127.5 - 1
        d['t'] = np.frombuffer(b, '<u2', nt * 3, o + st * nv).reshape(-1, 3).astype(int)
    def world(s, i):
        M = s.nodes[i]['M']
        while i in s.parent: i = s.parent[i]; M = s.nodes[i]['M'] @ M
        return M
    def shapes(s):
        for i, d in s.nodes.items():
            if 'v' in d and len(d['v']):
                M = s.world(i); yield i, d, d['v'] @ M[:3, :3].T + M[:3, 3], d['n'] @ np.linalg.inv(M[:3, :3])
if __name__ == '__main__':
    np.set_printoptions(precision=2, suppress=True)
    for p in sys.argv[1:]:
        n = Nif(p); print('==', p.split('/')[-1], sorted({t for t, *_ in n.blocks}))
        w = {i: (v.min(0), v.max(0)) for i, d, v, _ in n.shapes()}
        for i, d in n.nodes.items():
            q = n.nodes.get(n.parent.get(i, -1), {}).get('name', '-')
            M = n.world(i)
            print(f" {i:3} {d['type']:12} {d['name']!r} <- {q!r} pos {M[:3,3]}", (f"v{len(d['v'])} t{len(d['t'])} box {w[i][0]}..{w[i][1]} skin{d['skin']} a{d['alpha']} {d.get('mat','')}" if i in w else ''))
