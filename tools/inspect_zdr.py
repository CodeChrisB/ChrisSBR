"""python -I inspect_zdr.py <dir holding gta6imp> file.zdr...  : print the structure of loose RSC8 drawables."""
import sys, struct
sys.path.insert(0, sys.argv[1])
from gta6imp import rsc, drawable as d
for p in sys.argv[2:]:
    b = open(p, 'rb').read()
    magic, ver, v, g = struct.unpack_from('<4sIII', b, 0)
    vs, gs = v & 0x7FFFFFF0, g & 0x7FFFFFF0
    print('==', p.split('/')[-1], magic, hex(ver), 'virt', hex(v), 'phys', hex(g), 'file', len(b), 'sum', vs + gs + 16)
    r = rsc.Resource(bytearray(b[16:16 + vs]), bytearray(b[16 + vs:]))
    print(' pagemap', r.page_map())
    print(' lods', [hex(rsc.u64(r.sys, 0x50 + 8 * i)) for i in range(4)], 'matgroup', hex(rsc.u64(r.sys, 0x10)), 'skel', hex(rsc.u64(r.sys, 0x18)))
    bufs = d.find_buffers(r)
    for x in bufs:
        print('  ', x, [(s, hex(o), hex(f)) for s, o, f in x.blob['sections']] if x.blob else '')
    for q in d.find_geometries(r, bufs):
        vb, ib = bufs[q['vb']], bufs[q['ib']]
        try:
            m = d.decode_geometry(bytes(r.gfx[vb.gfx_off:vb.gfx_off + vb.bytes]), bytes(r.gfx[ib.gfx_off:ib.gfx_off + ib.bytes]))
            print('  geo rec', hex(q['record']), 'nv', m['nv'], 'nt', len(m['tris']), 'min', m['pos'].min(0), 'max', m['pos'].max(0))
        except Exception as e:
            print('  geo fail', hex(q['record']), repr(e))
    o = 0
    pat = struct.pack('<I', 0xC8E8C282)
    while (o := r.sys.find(pat, o)) >= 0:
        print('  DiffuseTex slot @', hex(o), r.sys[max(0, o - 16):o + 32].hex(' ', 8)); o += 4
