"""python -I ba2.py in.ba2 outdir : unpack a Fallout 4 BA2 (GNRL files, DX10 textures -> .dds)."""
import sys, struct, zlib, os
src, out = sys.argv[1:3]
root = os.path.realpath(out)
b = open(src, 'rb').read()
magic, ver, typ, n, nt = struct.unpack_from('<4sI4sIQ', b, 0)
assert magic == b'BTDX', magic
names, o = [], nt
for _ in range(n):
    l, = struct.unpack_from('<H', b, o); names.append(b[o+2:o+2+l].decode('cp1252').replace('\\', '/')); o += 2 + l
def chunk(off, pk, un):
    d = zlib.decompress(b[off:off+pk]) if pk else b[off:off+un]
    assert len(d) == un; return d
def dds(h, w, mips, fmt, cube, data):
    hd = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, h, w, 0, 1, mips)
    hd += struct.pack('<II4s5I', 32, 4, b'DX10', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0xFE00 if cube else 0, 0, 0, 0)
    return hd + struct.pack('<5I', fmt, 3, 4 if cube else 0, 1, 0) + data
o = 24
for name in names:
    if typ == b'GNRL':
        *_, off, pk, un, _a = struct.unpack_from('<I4sIIQIII', b, o); o += 36
        data = chunk(off, pk, un); info = ''
    else:
        _h, _e, _d, _u, nc, _cs, h, w, mips, fmt, cube, _t = struct.unpack_from('<I4sIBBHHHBBBB', b, o); o += 24
        parts = []
        for _ in range(nc):
            off, pk, un, *_r = struct.unpack_from('<QIIHHI', b, o); o += 24; parts.append(chunk(off, pk, un))
        data = dds(h, w, mips, fmt, cube & 1, b''.join(parts)); info = f'{w}x{h} dxgi{fmt} mips{mips}'
    p = os.path.realpath(os.path.join(root, name))
    assert p.startswith(root + os.sep), name
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
    print(len(data), name, info)
