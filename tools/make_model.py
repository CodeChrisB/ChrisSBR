"""The Chriss SBR 2 (brand CC), our own gun in the style of a KRISS Vector, modelled from scratch: every shape is written down here, nothing is read from another model.
   python tools/make_model.py [prop ...]     -> build/kv_*.obj + build/<sheet>_d.png / _n.png     (then render.py, build_assets.py, make_colours.py)
Runs twice: plain Python draws the engravings, then Blender builds, unwraps and bakes. With names only those props are made again.
Shapes are in mm in gun space: x right, y muzzle, z up, origin = pistol grip. Side views are lists of (y, z)."""
import sys, os, math, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '..', 'build')
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe'
S = 2048
SHEETS = ['body', 'stock', 'sight', 'small', 'att', 'att2', 'att3', 'att4', 'att5', 'att6']
q = lambda sh, i: (sh, i % 2 * 1024, i // 2 * 1024, 1024, 1024)
# prop -> sheet, x, y, w, h. make_colours.py expects stockl in the top left quarter of att3.
CELL = {'body': ('body', 0, 0, 2048, 1856), 'trigger': ('body', 0, 1856, 512, 192), 'stock': ('stock', 0, 0, 2048, 2048),
        'sight': ('sight', 0, 0, 2048, 1024), 'fold': ('sight', 0, 1024, 2048, 1024),
        'mag': q('small', 0), 'magsm': q('small', 2), 'bolt': q('small', 1), 'handle': ('small', 1024, 1024, 1024, 512),
        'barrel': ('small', 1024, 1536, 512, 512), 'triggerc': ('small', 1536, 1536, 512, 512),
        'magmed': q('att', 0), 'supp': q('att', 1), 'grip': q('att', 2), 'gript': q('att2', 0), 'gripa': q('att2', 1), 'gripf': q('att2', 2), 'laser': q('att2', 3),
        'stockl': q('att3', 0), 'stocku': q('att3', 1), 'laserf': q('att3', 2), 'aim': q('att3', 3), 'eo': q('att4', 0), 'eof': q('att4', 1), 'acog': q('att4', 2), 'rmr': q('att4', 3),
        'barska': q('att5', 0), 'aimf': q('att5', 1), 'rmrf': q('att5', 2), 'suppl': q('att5', 3), 'rail': q('att6', 0), 'pgrip': q('att6', 1)}
# engravings of the body: pictures of its two sides, 10 px per mm, grey 128 = flat, darker = cut in
Y0, Y1, Z0, Z1, PX = -60, 310, -90, 95, 10

def draw():
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(7)
    for side in 'LR':
        h = Image.new('L', ((Y1 - Y0) * PX, (Z1 - Z0) * PX), 128); w = Image.new('L', h.size, 0); d, m = ImageDraw.Draw(h), ImageDraw.Draw(w)
        at = lambda y, z: ((Y1 - y if side == 'L' else y - Y0) * PX, (Z1 - z) * PX)
        def line(pts, mm, c=60): d.line([at(*p) for p in pts], fill=c, width=int(mm * PX), joint='curve')
        # the two halves of the lower and the lines around the panels
        line([(301, 22), (226, 22), (219, 12)], .5); line([(116, 41), (104, 30), (68, -72)], .5)
        line([(296, 57), (120, 57)], .5); line([(-30, 57), (80, 57)], .5); line([(212, 81), (212, 58)], .4)
        # grip: raised dots in a frame, ridges in front
        g = [(17, 26), (-22, 26), (-31, 4), (-39, -24), (-42, -42), (-14, -52)]
        d.polygon([at(*p) for p in g], fill=96)
        a = np.asarray(h).copy(); mask = Image.new('L', h.size, 0); ImageDraw.Draw(mask).polygon([at(*p) for p in g], fill=255); mk = np.asarray(mask) > 0
        dots = Image.new('L', h.size, 96); dd = ImageDraw.Draw(dots)
        for y in np.arange(-45, 20, 1.7):
            for z in np.arange(-55, 30, 1.7):
                x, k = at(y + rng.uniform(-.35, .35), z + rng.uniform(-.35, .35)); r = rng.uniform(4.5, 7.5); dd.ellipse((x - r, k - r, x + r, k + r), fill=190)
        a[mk] = np.asarray(dots)[mk]; h = Image.fromarray(a)
        h.save(f'{B}/eng_{side}.png'); w.save(f'{B}/ink_{side}.png')

if __name__ == '__main__' and 'bpy' not in sys.modules and not sys.executable.lower().endswith('blender.exe') and '--' not in sys.argv:
    os.makedirs(B, exist_ok=True); draw(); want = sys.argv[1:] or list(CELL)
    # three Blenders side by side; a texture sheet always belongs to one of them only
    jobs = [[n for n in want if CELL[n][0] in g] for g in (('body', 'small', 'att6'), ('stock', 'sight', 'att', 'att2'), ('att3', 'att4', 'att5'))]
    run = [subprocess.Popen([BLENDER, '-b', '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', *j], stdout=open(f'{B}/model_{i}.log', 'w'), stderr=subprocess.STDOUT) for i, j in enumerate(jobs) if j]
    bad = [p.wait() for p in run]; sys.exit(print('Blender failed, see build/model_*.log') or 1 if any(bad) else 0)

import bpy, bmesh
from mathutils import Vector, Matrix
# ---------------------------------------------------------------- tools
C = {'tan': (190, 163, 126), 'black': (40, 41, 43), 'steel': (62, 64, 67), 'rubber': (27, 28, 29), 'brass': (176, 128, 62), 'lens': (24, 34, 58), 'glow': (150, 40, 30), 'dark': (14, 14, 15)}
def obj(bm, mat, bevel=0, seg=2, angle=40):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('m'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('o', me); bpy.context.collection.objects.link(o)
    me.materials.append(bpy.data.materials[mat])
    if bevel:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); apply(o)
    return o
def apply(o):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
def rnd(pts, r, n=4):
    """Rounds the corners of an outline; a point (y, z, r) has its own radius."""
    out = []; k = len(pts)
    for i in range(k):
        p, a, b = (np.array(pts[j % k][:2], float) for j in (i, i - 1, i + 1)); rr = pts[i][2] if len(pts[i]) > 2 else r
        u, v = a - p, b - p; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; ang = math.acos(np.clip(u @ v, -1, 1))
        if rr <= 0 or ang > 3.0: out.append(tuple(p)); continue
        t = min(rr / math.tan(ang / 2), lu * .48, lv * .48); p0, p1 = p + u * t, p + v * t
        for s in np.linspace(0, 1, n + 1): out.append(tuple((1 - s) ** 2 * p0 + 2 * s * (1 - s) * p + s * s * p1))
    return out
def prism(pts, lo, hi, axis, mat, bevel=0, seg=2):
    f = {'x': lambda a, b, c: (c, a, b), 'y': lambda a, b, c: (a, c, b), 'z': lambda a, b, c: (a, b, c)}[axis]
    bm = bmesh.new(); v0, v1 = ([bm.verts.new(f(*p[:2], c)) for p in pts] for c in (lo, hi)); n = len(pts)
    bm.faces.new(v0); bm.faces.new(v1)
    for i in range(n): bm.faces.new((v0[i], v0[(i + 1) % n], v1[(i + 1) % n], v1[i]))
    return obj(bm, mat, bevel, seg)
def plate(pts, w, mat, bevel=1.5, r=0, seg=2, x=None):
    """Side view outline (y, z), as wide as +-w or from x[0] to x[1]."""
    lo, hi = x or (-w, w); return prism(rnd(pts, r) if r or any(len(p) > 2 for p in pts) else pts, lo, hi, 'x', mat, bevel, seg)
def front(pts, y0, y1, mat, bevel=1, r=0): return prism(rnd(pts, r) if r else pts, y0, y1, 'y', mat, bevel)
def box(x0, x1, y0, y1, z0, z1, mat='black', bevel=1, seg=2): return prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, 'x', mat, bevel, seg)
def circ(cx, cy, r, n=24, k=1, a0=0): return [(cx + r * math.cos(a), cy + k * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) + a0]
def cyl(axis, a, b, r, lo, hi, mat='black', bevel=.6, n=24): return prism(circ(a, b, r, n), lo, hi, axis, mat, bevel)
def capsule(p0, p1, r, n=6):
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    return [(p1[0] + r * math.cos(a + t), p1[1] + r * math.sin(a + t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)] + [(p0[0] + r * math.cos(a + t), p0[1] + r * math.sin(a + t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, n + 1)]
def bar(path, t, w, mat='black', bevel=.8, x=None):
    """A bent flat bar along a path in side view."""
    p = [np.array(a, float) for a in path]; L, R = [], []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]; u = p[i] - a; v = b - p[i]
        u, v = (k / np.linalg.norm(k) if np.linalg.norm(k) else None for k in (u, v)); u = v if u is None else u; v = u if v is None else v
        n = np.array([-(u + v)[1], (u + v)[0]]); n /= np.linalg.norm(n); s = t / 2 / max(n @ np.array([-u[1], u[0]]), .4); L.append(tuple(p[i] + n * s)); R.append(tuple(p[i] - n * s))
    return plate(L + R[::-1], w, mat, bevel, x=x)
def lathe(profile, mat, y=None, z=None, x=0, n=28, sx=1, sy=1):
    """Turned part. profile = (radius, along); along the barrel if z is given, upright if y is given. The profile runs round a closed section or starts and ends at radius 0."""
    bm = bmesh.new(); rings = []
    for r, t in profile:
        pt = lambda a: (x + sx * r * math.cos(a), t, z + sy * r * math.sin(a)) if z is not None else (x + sx * r * math.cos(a), y + sy * r * math.sin(a), t)
        rings.append([bm.verts.new(pt(0))] if r == 0 else [bm.verts.new(pt(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if len(rings[0]) > 1 else [])
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n; f = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]; f = list(dict.fromkeys(f))
            if len(f) > 2: bm.faces.new(f)
    return obj(bm, mat)
def tube(r_in, r_out, y0, y1, z, mat='black', c=1, x=0, n=28): return lathe([(r_in, y0), (r_out - c, y0), (r_out, y0 + c), (r_out, y1 - c), (r_out - c, y1), (r_in, y1)], mat, z=z, x=x, n=n)
def cut(o, *cutters):
    """Each cut is checked: it may only take something away, and not nearly everything. Blender's solvers fail silently now and then."""
    def size(me): bm = bmesh.new(); bm.from_mesh(me); v = bm.calc_volume(signed=False); bm.free(); a = np.array([v_.co[:] for v_ in me.vertices]).reshape(-1, 3); return v, a.min(0) if len(a) else 0, a.max(0) if len(a) else 0
    for c in cutters:
        old = o.data; v, lo, hi = size(old); cv = size(c.data)[0]
        for solver, own in (('EXACT', False), ('EXACT', True), ('MANIFOLD', False), ('FLOAT', False)):
            o.data = old; m = o.modifiers.new('c', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = solver
            if solver == 'EXACT': m.use_self = own
            apply(o); w, l2, h2 = size(o.data)
            if max(v - cv, v * .15) * .98 <= w <= v * 1.001 and np.all(l2 >= lo - .01) and np.all(h2 <= hi + .01): break
            print('cut retry', solver, own, round(v), round(cv), round(w), flush=True)
        else: raise SystemExit('no solver can make this cut')
        bpy.data.objects.remove(c)
    return o
def screw(y, z, r, x, side, mat='black', hexa=True):
    """Round head with a hexagon socket on the left (-1) or right (1) side; x = the surface it sits on."""
    a, b = sorted((side * (x - 3), side * (x + 1.4))); o = cyl('x', y, z, r, a, b, mat, .7, 20)
    a, b = sorted((side * (x + .2), side * (x + 5)))
    return cut(o, prism(circ(y, z, r * .5, 6), a, b, 'x', 'dark')) if hexa else o
def turn(objs, deg, y, z):
    M = Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation((0, -y, -z))
    for o in objs: o.data.transform(M)
    return objs
def rail(y0, y1, z, mat='black', down=False, w=10.6, pitch=10):
    s = -1 if down else 1; out = [front([(-8, z - s * 2), (8, z - s * 2), (8, z + s * 3), (-8, z + s * 3)], y0, y1, mat, 0)]; y = y0 + 1.5
    while y + 5.2 <= y1:
        out.append(front([(-8, z + s * 1), (-w, z + s * 3), (-w, z + s * 3.8), (-w + 2.2, z + s * 6), (w - 2.2, z + s * 6), (w, z + s * 3.8), (w, z + s * 3), (8, z + s * 1)], y, y + 5.2, mat, 0)); y += pitch
    return out
# ---------------------------------------------------------------- the gun
TILT, MY, MZ = -17.28, 174.5, 27.     # the magazine: tilt, and the middle of its top. Same way as MAG_DOWN in the script.
def body():
    out = []; T, K = 'tan', 'black'
    up = plate([(-34, 50), (303, 50), (303, 78, 2), (300, 81, 2), (-34, 81)], 20, K, 1.6)
    cut(up, box(-25, -18.6, 26, 296, 60, 74, K, 0), box(18.6, 25, 26, 148, 60, 74, K, 0), box(-26, -8, 176, 299, 47, 57, K, 0),
        prism(capsule((243, 77), (212, 77), 1.9), -26, -15, 'x', 'dark'), prism(capsule((243, 77), (212, 77), 1.9), 15, 26, 'x', 'dark'),
        box(8, 27, 154, 200, 38, 64, 'dark', 0), box(-12.5, 12.5, 296, 310, 40, 72, 'dark', 0))
    out += [up, box(-18.8, -10, 27, 170, 60.6, 73.4, K, .6)] + rail(-20, 298, 83)
    cap = plate([(300, 12), (306, 12), (306, 79), (300, 81)], 20.6, K, 1); out += [cut(cap, prism(circ(0, 58.5, 10.5), 290, 320, 'y', 'dark'), box(-13, 13, 304, 320, 18, 40, 'dark', 0))]
    out += [box(-13, 13, 302, 304.6, 18, 40, 'dark', 0), tube(8.6, 12.5, 301, 309, 58.5, K)]
    # lower
    low = plate([(304, 55), (304, 18, 2), (229, 18, 6), (221, 9, 5), (174, -73, 4), (166, -80, 4), (58, -84, 3), (59, -74), (96, 31, 14), (111, 45, 8), (117, 55)], 22, T, 2.2, seg=3)
    slots = [prism(rnd([(m + 3, z), (m - 11, z - 4), (m - 11, z - 6.4), (m + 3, z - 2.4)], 0), s * 20.2, s * 30, 'x', T) for z in range(-14, -66, -6) for m in [221 + (z - 9) * .573] for s in (-1, 1)]
    well = turn([box(-16.7, 16.7, MY - 23, MY + 23, -180, 32, 'dark', 0)], TILT, MY, MZ)[0]
    cut(low, well, *slots, box(-30, 30, 118, 310, 53.5, 60, T, 0))
    for s in (-1, 1):
        a, b = sorted((s * 19.6, s * 30))
        cut(low, prism(capsule((181, 4), (160, -48), 7.5, 8), a, b, 'x', T), prism(rnd([(207, 40), (152, 40), (152, 24), (207, 24)], 3), a, b, 'x', T), prism(capsule((87, -28), (77, -58), 6), *sorted((s * 17.6, s * 30)), 'x', T),
            prism(capsule((144, 31.5), (134, 31.5), 3.6), *sorted((s * 17.5, s * 30)), 'x', 'dark'), prism(circ(143, -86, 15, 28), *sorted((s * 17.4, s * 30)), 'x', T),
            *[prism([(y, z), (y + 13, z), (y + 13, z + 2.6), (y, z + 2.6)], a, b, 'x', T) for y in (210, 137) for z in (39, 44.5)], prism(rnd([(207, -4), (196, -4), (189, -20), (200, -20)], 2), *sorted((s * 18.4, s * 30)), 'x', 'dark'))
    # the ejection port goes through upper and lower
    cut(low, box(8, 40, 156, 198, 40, 62, 'dark', 0)); fr = plate([(204, 36), (150, 36), (150, 68), (156, 74), (198, 74), (204, 68)], 0, T, 1.4, r=2, x=(17, 24)); out += [cut(fr, box(8, 40, 157, 197, 42, 62, 'dark', 0)), low]
    out += [box(-13, 8, 150, 206, 38, 63, 'dark', 0)]
    # left: bolt catch in its recess; right: a cover plate
    out += [plate([(203, 38), (156, 38), (156, 26), (188, 26), (192, 29), (203, 29)], 0, K, 1, x=(-22.6, -18)), box(-25.4, -21, 162, 178, 29, 37, K, 1), *[box(-24.2, -21, y, y + 1.6, 29, 37, K, .3) for y in (183, 186.4, 189.8, 193.2)],
            plate([(203, 37), (156, 37), (156, 27), (203, 27)], 0, K, 1, r=2, x=(17, 21.4))]
    for s in (-1, 1):
        out += [plate(capsule((86.2, -30.5), (77.8, -55.5), 4.2), 0, K, .6, x=sorted((s * 16, s * 19.4))), plate([(204, -7), (197, -7), (192, -18), (199, -18)], 0, K, .8, r=1.5, x=sorted((s * 17, s * 22.8)))]
        out += [screw(y, z, r, x, s) for y, z, r, x in ((286, 34, 7.5, 21.9), (238, 34, 7.5, 21.9), (216, 25, 5.4, 21.9), (147, -2, 5.4, 21.9), (128, -58, 5.4, 21.9), (108, -69, 7.4, 21.9), (43, -70, 7.4, 16.9), (90, 66, 7, 18.8 if s < 0 else 18.8), (237, 66, 6.6, 18.6 if s < 0 else 19.8), (162 if s < 0 else 140, 67, 4.6, 18.8))]
    # rear frame, trigger guard, grip
    out += [plate([(114, 52), (80, 52), (80, 46, 7), (47, -50, 5), (34, -64, 4), (30, -82), (36, -84.5), (62, -84.5), (62, -74), (98, 31), (112, 46)], 17, K, 2),
            plate([(50, -51), (20, -68, 5), (-24, -51), (-24, -61.5), (20, -81, 5), (34, -84), (52, -84)], 9, K, 2), plate([(84, 46), (84, 53), (20, 53), (20, 46)], 15, K, 1),
            plate([(31, 54), (26, 46, 5), (18, 26, 14), (-1, -29, 20), (-11, -57, 3), (-15, -63, 3), (-46, -51, 4), (-50, -46, 4), (-45, -18, 20), (-34, 13, 20), (-25, 33, 8), (-31, 45, 4), (-33, 54)], 15.2, K, 5, seg=3),
            bar([(82, 13), (74, 11), (37, 11), (30, 14), (17, 26)], 3.4, 6, K)]
    out += [box(-9.6, 9.6, y - 5, y + .9, z, z + 2.4, K, .4) for y, z in [(18.4 - i * 1.93, 24 - i * 5.6) for i in range(12)]]
    # safety and selector levers
    out += [o for s in (-1, 1) for o in (cyl('x', 16, 66, 6, *sorted((s * 18, s * 21.6)), K, .8), bar([(17, 68), (11, 52)], 5, 0, K, .8, sorted((s * 20.6, s * 23.6))))]
    out += [cyl('x', 136, 67, 7, -21.6, -18, K, .8), bar([(137, 69), (133, 52)], 5.4, 0, K, .8, (-24, -20.6)), box(-6, 6, -34, -27, 80, 93, K, 1.4)]
    return out + rail(228, 299, 17, K, True)
def lettering():
    """Words and marks as real, slightly raised shapes: in the texture they were a blur in the game. -> [(mesh object, 'white' or 'ink')]"""
    font = bpy.data.fonts.load('C:/Windows/Fonts/bahnschrift.ttf'); out = []
    def place(o, y, z, side, x): # flat shape (right, up, out) -> on the left (-1) or right (1) side of the gun
        o.data.transform(Matrix(((0, 0, side, side * x), (side, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)))); return o
    def word(s, y, z, x, high, kind, bold=0., wide=None):
        for side in (-1, 1):
            c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = font; c.size = 10; c.resolution_u = 2; c.offset = bold; c.extrude = .5
            o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o)
            v = np.array([k.co[:] for k in me.vertices]); lo, hi = v.min(0), v.max(0); k = high / (hi[1] - lo[1]); kx = wide / (hi[0] - lo[0]) if wide else k
            me.transform(Matrix.Diagonal((kx, k, .5, 1)) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0))); out.append((place(o, y, z, side, x[side > 0] if isinstance(x, tuple) else x), kind))
    UP = (18.65, 20.05)     # the upper has a sunk panel on the left there
    word('CHRISS SBR 2', 270, 67.4, UP, 7, 'white', .22, 46.5); word('.45 ACP', 124, 14, 22, 6.4, 'ink'); word('CC', 110, -16, 22, 8.4, 'ink', .25)
    word('S', 3, 73, 20, 4, 'white', .2); word('F', 3, 63, 20, 4, 'white', .2)
    for side in (-1, 1):
        ring = prism(circ(0, 0, 12.4, 6, a0=math.pi / 6), -.25, .25, 'z', 'dark'); cut(ring, prism(circ(0, 0, 10.9, 6, a0=math.pi / 6), -5, 5, 'z', 'dark')); out.append((place(ring, 110, -16, side, 22), 'ink'))
        for i, z in enumerate((71.6, 68, 64.4)):
            for j in range(i + 1): out.append((place(prism([(-.9, -.9), (.9, -.9), (.9, .9), (-.9, .9)], -.25, .25, 'z', 'dark'), 121 - j * 3, z, side, 18.8 if side < 0 else 18.6), 'white'))
    for o, _ in out: o.data.transform(Matrix.Scale(.001, 4))
    return out
# plain colour for the lettering, in the empty corner of the body sheet: x, y, w, h, colour. Big, so that nothing else bleeds in from far away.
PATCH = {'white': (560, 1880, 640, 144, (214, 216, 219)), 'ink': (1280, 1880, 640, 144, (46, 43, 40))}
def barrel():
    t = lathe([(5.8, 330), (5.8, 338), (8.4, 338), (9.2, 337), (9.2, 318), (8.4, 317), (6.8, 317), (6.8, 314), (8, 313), (8, 204), (0, 204), (0, 330)], 'steel', z=58.5)
    return [cut(t, *[box(s * 8.2 if s > 0 else -11, 11 if s > 0 else -8.2, 321, 333, 50, 67, 'steel', 0) for s in (-1, 1)])]
def bolt():
    b = plate([(148, 36), (202, 36), (206, 40), (206, 56), (148, 56)], 0, 'steel', 1, x=(-9, 11.6))
    cut(b, prism(rnd([(168, 45), (178, 45), (178, 52), (168, 52)], 1), 10.2, 20, 'x', 'steel'), *[box(10.8, 14, y, y + 1.4, 38, 54, 'steel', 0) for y in (152, 155, 158, 161)])
    return [b, box(-5, 5, 200, 262, 44, 53, 'steel', 1), cyl('y', 0, 48.5, 4, 255, 299, 'steel', .6)]
def handle():
    return [box(-19, -2, 226, 290, 49.4, 55.4, 'black', .8), cut(box(-24, -18, 224, 293, 48.4, 56, 'black', 1.4), *[box(-30, -23.2, y, y + 1.5, 40, 60, 'black', 0) for y in range(232, 262, 4)]),
            cyl('z', -22, 285, 5.2, 48, 56.2, 'steel', .6), plate([(292, 49), (292, 55.4), (276, 55.4), (270, 52), (274, 49)], 0, 'black', 1.2, x=(-34, -20))]
def trigger(m='black'):
    b = plate([(37, 58), (49.6, 58), (48.6, 47, 6), (45.4, 37, 8), (47.6, 24), (45.6, 21, 1), (42, 22, 1), (38.6, 34, 8), (38, 46)], 3.8, m, 1.2)
    return [b, cyl('x', 26, 53, 4.6, -3, 3, m, .6), box(-2.4, 2.4, 24, 42, 53, 57, m, .5)]
def mag(z_end=-204, m='black'):
    n = (MZ - z_end) / math.cos(math.radians(TILT)) - 6     # length of the tube: ends at height z_end
    z = MZ - n; Y = lambda a, b: (MY + a, MY + b); out = []
    top = box(-13, 13, *Y(-20.4, 17.5), z + 60, MZ - 4, m, 2.2, 3); cut(top, box(-8, 8, *Y(-14, 24), MZ - 10, MZ + 5, 'dark', 0))
    low = box(-15.6, 15.6, *Y(-20.8, 20.8), z + 2, MZ - 82, m, 2.6, 3)
    cut(low, *[prism(capsule((MY + 12.5, MZ - 96), (MY + 12.5, z + 32), 1.6), s * 14.8, s * 20, 'x', m) for s in (-1, 1)], *[prism(capsule((MY - 12.5, MZ - 96), (MY - 12.5, z + 32), 1.6), s * 14.8, s * 20, 'x', m) for s in (-1, 1)],
        *[prism(circ(MY, h, 1.7, 12), s * 13.6, s * 20, 'x', 'brass') for s in (-1, 1) for h in np.arange(MZ - 100, z + 34, -16)], *[prism(rnd([(MY - 8, z + 9), (MY + 8, z + 9), (MY + 8, z + 24), (MY - 8, z + 24)], 3), s * 14.6, s * 20, 'x', m) for s in (-1, 1)])
    out += [top, low, box(-16, 16, *Y(-22, 21.6), z - 5, z + 3.4, m, 1.6), box(-14.4, 14.4, *Y(-19, 19), MZ - 83, MZ - 79, m, 1.4), *[plate(rnd([(MY - 5, z + 12), (MY + 5, z + 12), (MY + 5, z + 19), (MY - 5, z + 19)], 2), 0, m, .6, x=sorted((s * 14, s * 15.8))) for s in (-1, 1)]]
    for x, h in ((-3, MZ - 5.6), (3, MZ - 12)): out.append(lathe([(0, MY - 13), (4.6, MY - 13), (5.6, MY - 12), (5.6, MY + 4), (5.2, MY + 7), (3.6, MY + 12), (0, MY + 14.5)], 'brass', z=h, x=x, n=16))
    return turn(out, TILT, MY, MZ)
def hinge(m, k='black'):
    return [plate([(-18, 58), (-18, 78), (-36, 78), (-36, 58)], 12, k, 1), plate([(-36, 53), (-36, 84), (-46, 87, 4), (-66, 83, 6), (-92, 74), (-92, 50), (-56, 50, 6)], 17, m, 3, seg=3), cyl('x', -50, 67, 11, -19.6, 19.6, k, 1.2, 32)] + \
           [box(*sorted((s * 19, s * 20.8)), -51 + i, -49.4 + i, 59, 75, k, .4) for s in (-1, 1) for i in (-6, -2, 2, 6)]
def stock():
    T, K = 'tan', 'black'
    link = plate([(-176, 45), (-258, 45), (-258, -80, 5), (-232, -80, 6), (-222, -62), (-190, 28)], 11, T, 2.6, r=4, seg=3)
    cut(link, plate([(-212, 15), (-250, 15), (-250, -32), (-236, -36), (-230, -33)], 40, T, 0, r=6), prism(capsule((-248, -72), (-238, -72), 3), -40, 40, 'x', T))
    out = hinge(T) + [plate([(-86, 75), (-186, 74, 8), (-196, 66, 8), (-208, 36, 3), (-190, 36, 3), (-181, 53, 8), (-86, 53)], 13, K, 4, seg=3), link, plate([(-86, 56), (-175, 56, 4), (-181, 47, 4), (-86, 47)], 10, T, 2)]
    pad = plate([(-253, 48), (-272, 49, 5), (-280, 42, 6), (-277.5, 0, 60), (-280, -50, 30), (-279, -86, 6), (-270, -89, 5), (-253, -86)], 20, K, 4, seg=3)
    out += [cut(pad, *[box(-30, 30, -290, -276.6, z, z + 1.8, K, 0) for z in range(-78, 42, 7)])]
    for z in (30, -50): out += [cyl('y', 0, z, 13.4, -254, -205 if z > 0 else -228, T, 1.6, 28)] + [screw(-243, z, 7.6, 13.7, s, K) for s in (-1, 1)]
    return out + [box(-9, 9, -200, -188, 24, 42, K, 2), box(-9, 9, -231, -219, -64, -46, K, 2)]
def stockl():
    K = 'black'; arm = plate([(-86, 76), (-216, 60, 12), (-276, 62, 5), (-280, 56, 3), (-262, -88, 7), (-262, -95, 5), (-248, -95, 5), (-247, -78, 6), (-262, 36, 10), (-216, 40, 12), (-86, 54)], 8.4, K, 2.4, seg=3)
    grooves = [prism([(-100, 69), (-100, 63), (-214, 49), (-214, 55)], *sorted((s * 7, s * 20)), 'x', K) for s in (-1, 1)]
    return hinge(K) + [cut(arm, *grooves, cyl('x', -256, -84, 3.6, -20, 20, K, 0)), plate([(-268, 64), (-280, 64, 3), (-277.6, 20, 30), (-268.4, -72, 3), (-261, -72)], 15, 'rubber', 2.4, seg=3)] + [box(-15.4, 15.4, -280 + (56 - z) * .083 - 1, -274 + (56 - z) * .083, z, z + 2.4, 'rubber', .6) for z in range(-60, 52, 9)]
def stocku():
    T, K = 'tan', 'black'
    b = plate([(-88, 78), (-104, 84, 8), (-284, 84), (-284, -56, 4), (-222, -56, 8), (-200, -34, 8), (-150, 34, 14), (-88, 46)], 17, T, 4, seg=3)
    cut(b, plate([(-184, 30), (-262, 34), (-258, -30), (-226, -32)], 60, T, 0, r=8), *[prism(capsule((-112, 72), (-250, 72), 2.4), *sorted((s * 15.4, s * 30)), 'x', T) for s in (-1, 1)], *[prism(capsule((-120, 58), (-168, 50), 5), *sorted((s * 15.6, s * 30)), 'x', T) for s in (-1, 1)], prism(capsule((-262, -47), (-236, -47), 3), -40, 40, 'x', T))
    pad = plate([(-282, 85), (-291, 85, 4), (-295, 76, 6), (-291, 10, 60), (-295, -50, 6), (-290, -59, 4), (-282, -58)], 18.4, 'rubber', 3, seg=3)
    out = hinge(K) + [b, cut(pad, *[box(-30, 30, -300, -291.4, z, z + 2, K, 0) for z in range(-48, 78, 7)]), box(-10, 10, -126, -108, 36, 50, K, 2), cyl('x', -132, 44, 6, -18, 18, K, 1)]
    return out + [screw(y, z, 4.6, 16.8, s) for s in (-1, 1) for y, z in ((-104, 70), (-272, 60), (-272, -40), (-208, -30))]
def clamp(y0, y1, z=97, m='black', w=14):
    """Foot of everything that sits on the top rail."""
    return [front([(-w, 82), (-w + 2, 80.6), (-11.4, 84), (-11.4, 88.6), (11.4, 88.6), (11.4, 84), (w - 2, 80.6), (w, 82), (w, z - 2), (w - 2, z), (-w + 2, z), (-w, z - 2)], y0, y1, m, .7), cyl('x', (y0 + y1) / 2, 86.5, 4.6, -w - 3.6, -w + 1, m, .8, 16), prism(circ((y0 + y1) / 2, 86.5, 3.4, 6), w - 1, w + 2.6, 'x', 'steel', .4)]
def tower(y, rear):
    o = front([(-10, 98), (10, 98), (9, 112), (11, 126), (9.4, 135), (4, 135), (3.4, 132), (-3.4, 132), (-4, 135), (-9.4, 135), (-11, 126), (-9, 112)], y - 3, y + 3, 'black', .9)
    out = [cut(o, front(circ(0, 125, 6.4 if rear else 7.4, 24), y - 9, y + 9, 'black', 0), front(rnd([(-5, 103), (5, 103), (5, 113), (-5, 113)], 2), y - 9, y + 9, 'black', 0)), cyl('x', y, 99, 3.6, -11.5, 11.5, 'steel', .5, 16)]
    return out + ([tube(1.6, 5, y - 1, y + 1, 125, 'black', .3, n=20), box(-.8, .8, y - .8, y + .8, 116, 121, 'black', 0), *[box(a, a + 3, y - .8, y + .8, 124.4, 125.6, 'black', 0) for a in (-7, 4)]] if rear else [cyl('z', 0, y, 1.1, 112, 125, 'steel', .2, 12)])
def sight(fold=False):
    out = clamp(-8, 20, 96) + clamp(264, 292, 96)
    out += [plate([(y - 9, 95), (y - 7, 100, 3), (y, 103.4, 3), (y + 7, 100, 3), (y + 9, 95)], 0, 'black', .8, x=sorted((s * 11, s * 14.4))) for y in (6, 278) for s in (-1, 1)] + [screw(y, 97, 3.6, 13.6, s, 'steel') for y in (6, 278) for s in (-1, 1)]
    r, f = tower(6, True), tower(278, False)
    return out + (turn(r, 90, 6, 98) + turn(f, 90, 278, 98) if fold else r + f)
def supp():
    ring = lambda k, y0, y1, m='black', b=1: front([(-12 * k, 54 - 11 * k), (-7 * k, 54 - 16 * k), (7 * k, 54 - 16 * k), (12 * k, 54 - 11 * k), (12 * k, 54 + 11 * k), (7 * k, 54 + 16 * k), (-7 * k, 54 + 16 * k), (-12 * k, 54 + 11 * k)], y0, y1, m, b)
    o = ring(1, 312, 451); cut(o, front(circ(0, 58.5, 6), 380, 470, 'dark', 0), *[prism(capsule((330, z), (432, z), 1.2), *sorted((s * 11.2, s * 20)), 'x', 'black') for s in (-1, 1) for z in (47, 54, 61)])
    return [o, ring(.86, 307, 314, 'steel'), *[cyl('y', x, z, 1.7, 450, 451.8, 'steel', .3, 12) for x in (-7, 7) for z in (42, 66)]]
def suppl():
    p = [(0, 440), (6, 440), (6, 487), (15, 487), (17, 485)]
    for y in range(470, 340, -22): p += [(17, y), (15.6, y - 1.6), (15.6, y - 5), (17, y - 6.6)]
    p += [(17, 330), (15, 326), (15, 307), (0, 307)]
    o = lathe(p, 'black', z=55, n=36); return [o] + [box(-1.2 + 0, 1.2, 309, 324, 69.4, 71.2, 'steel', .3)]
def foot(y0, y1, m):
    """Clamp of a foregrip on the lower rail."""
    return [front([(-15, 2), (-15, -8), (-12, -11), (12, -11), (15, -8), (15, 2), (12.4, 3.6), (11.4, 0), (-11.4, 0), (-12.4, 3.6)], y0, y1, m, .8)]
def grip(m='black'):
    o = lathe([(0, -76), (11, -76), (13.4, -73), (14, -60), (13, -40), (13.4, -20), (14.6, -9), (0, -9)], m, y=279, n=32, sy=1.42)
    cut(o, *[prism(capsule((262, z), (296, z), 1.3), *sorted((s * 11.6, s * 20)), 'x', m) for s in (-1, 1) for z in range(-62, -16, 6)])
    return [o, *foot(252, 306, m), cyl('x', 262, -4, 3.6, -16.4, 16.4, 'steel', .5, 16), lathe([(0, -77.4), (9, -77.4), (10, -75), (0, -75)], 'rubber', y=279, sy=1.42)]
def gript():
    p = [(0, -73), (12, -73), (14.6, -70)]
    for z in (-62, -51, -40, -29): p += [(14.6, z - 4), (16.4, z - 2), (16.4, z + 2), (14.6, z + 4)]
    return [lathe(p + [(15, -14), (16.6, -9), (0, -9)], 'black', y=272.5, n=32), *foot(249, 296, 'black'), cyl('x', 290, -4, 3.6, -17, 17, 'steel', .5, 16), lathe([(0, -74.6), (10, -74.6), (11, -72), (0, -72)], 'rubber', y=272.5)]
def gripa():
    b = plate([(295, 1), (295, -12, 3), (284, -18, 5), (264, -17, 10), (208, -51, 5), (194, -52, 5), (190, -44, 4), (232, 1)], 11, 'black', 3, seg=3)
    cut(b, plate([(256, -5), (238, -5), (216, -34), (212, -40), (222, -36)], 30, 'black', 0, r=3), *[box(-20, 20, y, y + 1.8, z - 3, z + 1.4, 'black', 0) for y, z in [(214 + i * 6, -47.4 + i * 3.64) for i in range(8)]])
    return [b, *foot(240, 295, 'black'), cyl('x', 286, -4, 3.6, -16.4, 16.4, 'steel', .5, 16)]
def laser(m='black'):
    b = box(29, 60, 240, 342, 26, 80, m, 3, 3); cut(b, box(58.6, 70, 262, 312, 38, 70, m, 0), *[box(28, 62, y, y + 2, 79, 90, m, 0) for y in (252, 257, 262)])
    out = [b, box(57, 60.6, 264, 310, 40, 68, m, 1), box(24, 31, 256, 326, 38, 70, 'black', 1), box(20, 26, 268, 312, 46, 62, 'black', 1), cyl('x', 330, 53, 7, 58, 66.6, 'black', 1), cyl('x', 250, 40, 6, 58, 64, 'black', 1), cyl('z', 44, 290, 7, 79, 85, 'rubber', 1.4)]
    for x, z, r in ((38, 66, 7), (51, 66, 7), (44, 41, 11)):
        out += [tube(r - 2, r, 340, 356, z, 'black', .8, x=x), prism(circ(x, z, r - 1.6), 346, 349, 'y', 'lens')]
    return out + [cyl('y', 44, 53, 6, 232, 242, 'black', .8)] + [screw(y, z, 2.8, 59.8, 1, 'steel') for y in (247, 336) for z in (74, 32)]
def rail_():
    out = []
    for s in (-1, 1):
        o = plate([(229, 12), (355, 12), (355, 74, 6), (340, 80, 6), (308, 80), (308, 45), (229, 45)], 0, 'black', 1, x=sorted((s * 19.6, s * 23)))
        cut(o, *[prism(capsule((y, 24), (y + 13, 24), 4), *sorted((s * 10, s * 40)), 'x', 'dark') for y in (243, 268, 293, 321)], prism(capsule((322, 62), (340, 62), 5), *sorted((s * 10, s * 40)), 'x', 'dark'), cyl('x', 286, 34, 8, *sorted((s * 10, s * 40)), 'x' and 'dark', 0), cyl('x', 238, 34, 8, *sorted((s * 10, s * 40)), 'dark', 0))
        out.append(o)
    base = box(-23, 23, 229, 355, 10, 14, 'black', 1); cut(base, *[box(-5, 5, y, y + 12, 0, 30, 'dark', 0) for y in (312, 332)])
    return out + [base, box(-23, 23, 312, 316, 74, 80, 'black', .8), box(-23, 23, 344, 352, 74, 79, 'black', .8)] + rail(229, 353, 10, 'black', True)
def pgrip():
    return [plate([(20.6, 36), (18.6, 26, 14), (-.2, -29, 20), (-10.4, -57, 3), (-15, -64, 3), (-46.6, -51.8, 4), (-51, -46, 4), (-46, -18, 20), (-35, 13, 20), (-26.6, 36)], 16.2, 'tan', 5, seg=3)] + \
           [box(-10.4, 10.4, y - 5, y + 1.2, z, z + 2.6, 'tan', .4) for y, z in [(18.9 - i * 1.93, 24 - i * 5.6) for i in range(12)]]
def aim(m='black'):
    out = clamp(94, 140, 106, m) + [plate([(98, 104), (136, 104), (132, 122), (102, 122)], 9, m, 1.4), tube(13.4, 17, 88, 146, 138, m, 1.2, n=36), tube(12.8, 18.6, 80, 90, 138, m, 1.2, n=36), tube(12.8, 18.6, 142, 151, 138, m, 1.2, n=36),
           cyl('z', 0, 116, 8, 152, 158, m, 1), cyl('x', 116, 138, 8, 15, 22, m, 1), cyl('x', 116, 138, 6.4, 21, 27, m, .8), box(-2, 2, 110, 122, 156.6, 158.4, 'steel', .3)]
    return out + [screw(y, 114, 3, 8.8, s, 'steel') for y in (108, 128) for s in (-1, 1)]
def rmr(m='black'):
    w = front([(-14, 108), (14, 108), (14, 134), (10, 146), (4, 149), (-4, 149), (-10, 146), (-14, 134)], 118, 128, m, 1.2); cut(w, front(rnd([(-11, 118), (11, 118), (11, 133), (8, 143), (-8, 143), (-11, 133)], 3), 100, 140, m, 0))
    out = clamp(78, 136, 104, m) + [box(-13, 13, 80, 134, 102, 110, m, 1.2), w, plate([(82, 109), (82, 116, 2), (104, 119, 3), (119, 132), (127, 109)], 0, m, 1, x=(-14, -11)), plate([(82, 109), (82, 116, 2), (104, 119, 3), (119, 132), (127, 109)], 0, m, 1, x=(11, 14)), box(-12, 12, 83, 104, 108, 116, m, 1.4)]
    return out + [box(-7, 7, 88, 98, 115, 117, 'rubber', .8), cyl('x', 96, 112, 4, 13, 16, 'steel', .5, 16), cyl('y', 0, 114, 2, 103, 106, 'glow', .3, 12)]
def barska():
    r = front(circ(0, 121, 20.6, 36, .92), 114, 122, 'black', 1.2); cut(r, front(circ(0, 121, 17.6, 36, .92), 100, 140, 'black', 0))
    return clamp(48, 120, 100) + [plate([(44, 98), (44, 108, 4), (70, 112, 4), (84, 106, 3), (124, 104, 3), (124, 98)], 12, 'black', 2), r, cyl('x', 62, 104, 7, -16, 16, 'black', 1), cyl('z', 0, 58, 6, 108, 114, 'black', 1), cyl('y', 0, 109.6, 2.4, 78, 86, 'glow', .3, 12)] + [screw(y, 95, 3, 13.8, s, 'steel') for y in (56, 112) for s in (-1, 1)]
def acog():
    Z = 130; out = clamp(66, 134, 102) + [plate([(70, 100), (130, 100), (140, 118), (62, 118)], 10, 'black', 1.6), lathe([(13, 18), (15.6, 18), (17, 20), (17, 40), (15, 43), (13.6, 60), (15.6, 66), (16.6, 118), (20, 140), (21, 144), (21, 168), (19.6, 170), (17.6, 170), (17.6, 160), (13, 28)], 'black', z=Z, n=36),
        prism(circ(0, Z, 14), 26, 29, 'y', 'lens'), prism(circ(0, Z, 18.4), 160, 163, 'y', 'lens'), cyl('z', 0, 88, 9, 142, 153, 'black', 1), cyl('x', 88, Z, 9, 12, 24, 'black', 1), cyl('x', 88, Z, 7, -20, 0, 'black', 1), box(-4, 4, 100, 150, 144, 152, 'black', 1.4), box(-1.6, 1.6, 102, 148, 151, 153, 'glow', .6)]
    return out + [box(-17.6, -12, y, y + 2.4, Z - 7, Z + 7, 'black', .6) for y in (108, 114)] + [screw(y, 109, 3.4, 9.8, s, 'steel') for y in (80, 122) for s in (-1, 1)]
def eo(m='black'):
    h = front([(-22, 96), (22, 96), (22, 126), (16, 142), (12, 145), (-12, 145), (-16, 142), (-22, 126)], 58, 100, m, 2); cut(h, front(rnd([(-17, 108), (17, 108), (17, 125), (12, 138), (-12, 138), (-17, 125)], 3), 40, 120, m, 0), *[prism(rnd([(66, 112), (92, 112), (88, 132), (70, 132)], 4), *sorted((s * 20.6, s * 30)), 'x', m) for s in (-1, 1)])
    w = plate([(44, 96), (44, 104, 3), (58, 110, 3), (100, 110), (112, 113, 4), (180, 113, 5), (187, 106, 5), (187, 96)], 21, m, 3, seg=3); cut(w, *[box(-30, 30, y, y + 1.6, 111.6, 120, m, 0) for y in range(122, 176, 6)])
    return clamp(60, 150, 97, m) + [h, w, cyl('x', 176, 104, 6.6, 20, 25, 'black', 1), cyl('x', 176, 104, 6.6, -25, -20, 'black', 1), *[cyl('x', y, 102, 3.6, -23.4, -20, 'rubber', .8, 16) for y in (118, 130)], box(-9, 9, 98, 112, 107, 112, m, 1)] + [screw(y, 102, 3, 20.8, 1, 'steel') for y in (70, 90)]
MODEL = dict(body=body, barrel=barrel, bolt=bolt, handle=handle, trigger=trigger, triggerc=lambda: trigger('brass'), mag=mag, magsm=lambda: mag(-147), magmed=lambda: mag(-287), stock=stock, stockl=stockl, stocku=stocku,
             sight=sight, fold=lambda: sight(True), supp=supp, suppl=suppl, grip=grip, gripf=lambda: grip('tan'), gript=gript, gripa=gripa, laser=laser, laserf=lambda: laser('tan'), rail=rail_, pgrip=pgrip,
             aim=aim, aimf=lambda: aim('tan'), rmr=rmr, rmrf=lambda: rmr('tan'), barska=barska, acog=acog, eo=eo, eof=lambda: eo('tan'))
# ---------------------------------------------------------------- surfaces
def surfaces():
    """One material per colour. It gives its colour as light, so that one bake writes the finished texture: grain, dirt, dark corners, worn edges."""
    img = {k: bpy.data.images.load(f'{B}/{k}.png') for k in ('eng_L', 'eng_R', 'ink_L', 'ink_R')}
    for i in img.values(): i.colorspace_settings.name = 'Non-Color'
    for name, rgb in C.items():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
        def node(t, *ins, **props):
            n = N.new('ShaderNode' + t)
            for k, v in props.items(): setattr(n, k, v)
            for i, v in enumerate(ins):
                if v is None: continue
                if hasattr(v, 'links'): L.new(v, n.inputs[i])
                else: n.inputs[i].default_value = v
            return n
        math_ = lambda op, a, b=0., c=None, clamp=False: node('Math', a, b, c, operation=op, use_clamp=clamp).outputs[0]
        def mix(f, a, b):
            n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; s = [i for i in n.inputs if i.type == 'RGBA'] ; fac = n.inputs[0]
            for v, i in ((f, fac), (a, s[0]), (b, s[1])): L.new(v, i) if hasattr(v, 'links') else setattr(i, 'default_value', v)
            return [o for o in n.outputs if o.type == 'RGBA'][0]
        lin = lambda c: tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c) + (1,)
        pos = node('NewGeometry'); P, G = pos.outputs['Position'], pos.outputs['True Normal']
        noise = lambda scale, detail=4.: node('TexNoise', P, None, scale, detail).outputs[0]
        # engravings, only on faces that look sideways, only while the body is baked (value node "body")
        sw = node('Value'); sw.name = 'body'; sep = node('SeparateXYZ', P); nx = node('SeparateXYZ', G).outputs[0]
        def side(kind, s):
            u = math_('DIVIDE', math_('SUBTRACT', Y1 * .001, sep.outputs[1]) if s == 'L' else math_('SUBTRACT', sep.outputs[1], Y0 * .001), (Y1 - Y0) * .001); v = math_('DIVIDE', math_('SUBTRACT', sep.outputs[2], Z0 * .001), (Z1 - Z0) * .001)
            t = N.new('ShaderNodeTexImage'); t.image = img[f'{kind}_{s}']; t.extension = 'EXTEND'; L.new(node('CombineXYZ', u, v).outputs[0], t.inputs[0])
            on = math_('MULTIPLY', math_('GREATER_THAN', math_('MULTIPLY', nx, -1. if s == 'L' else 1.), .8), sw.outputs[0]); return t.outputs[0], on
        (el, ol), (er, or_), (il, _), (ir, _) = side('eng', 'L'), side('eng', 'R'), side('ink', 'L'), side('ink', 'R')
        flat = 128 / 255; h = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', el, flat), ol), math_('MULTIPLY', math_('SUBTRACT', er, flat), or_)); ink = math_('ADD', math_('MULTIPLY', il, ol), math_('MULTIPLY', ir, or_))
        # shape: rounded edges + engraving + grain
        rough = {'steel': .012, 'brass': .006, 'lens': 0., 'glow': 0.}.get(name, .035)
        bev = node('Bevel', .0005, samples=8).outputs[0]
        b1 = node('Bump', normal=False) if False else node('Bump'); b1.inputs['Strength'].default_value = 1; b1.inputs['Distance'].default_value = .0014; L.new(h, b1.inputs['Height']); L.new(bev, b1.inputs['Normal'])
        b2 = node('Bump'); b2.inputs['Strength'].default_value = 1; b2.inputs['Distance'].default_value = rough * .001; L.new(noise(2200., 2.), b2.inputs['Height']); L.new(b1.outputs[0], b2.inputs['Normal'])
        # colour
        base = lin(rgb); up = lambda k: tuple(min(c * k, 1) for c in base[:3]) + (1,)
        ao = node('AmbientOcclusion', samples=16, inside=False); ao.inputs['Distance'].default_value = .009
        occ = math_('POWER', ao.outputs['AO'], 1.1); cav = math_('MULTIPLY', h, -2.2, clamp=True)
        ramp = lambda v, a, b: math_('DIVIDE', math_('SUBTRACT', v, a), b - a, clamp=True)
        col = mix(ramp(noise(45.), .35, .65), up(.88), up(1.1)); col = mix(math_('MULTIPLY', ramp(noise(900., 2.), .55, .75), .16), col, up(.6))
        dot = node('VectorMath', bev, G, operation='DOT_PRODUCT'); edge = math_('MULTIPLY', ramp(math_('SUBTRACT', 1., [o for o in dot.outputs if o.type == 'VALUE'][0]), .02, .2), ramp(ao.outputs['AO'], .75, .95))
        wear = math_('MULTIPLY', edge, ramp(noise(160.), .42, .62)); worn = {'tan': lin((222, 202, 170)), 'black': lin((92, 94, 97)), 'steel': lin((128, 131, 135))}.get(name, up(1.5))
        col = mix(math_('MULTIPLY', wear, .55), col, worn); col = mix(math_('MULTIPLY', cav, .75, clamp=True), col, up(.3)); col = mix(ink, col, lin((215, 217, 220)))
        # baked light: brighter from above, darker underneath and towards big neighbours
        wide = node('AmbientOcclusion', samples=16, inside=False); wide.inputs['Distance'].default_value = .045
        sky = math_('ADD', math_('MULTIPLY', node('SeparateXYZ', bev).outputs[2], .16), .84)
        low = ramp(sep.outputs[2], -.11, .06) if name == 'tan' else 1.
        soft = math_('MULTIPLY', math_('MULTIPLY', sky, math_('ADD', math_('MULTIPLY', wide.outputs['AO'], .4), .6)), math_('ADD', math_('MULTIPLY', low, .22), .78))
        k = math_('MULTIPLY', math_('ADD', math_('MULTIPLY', occ, .72), .28), soft); dark = mix(k, up(.12), col)
        em = node('Emission', dark, 1.); df = node('BsdfDiffuse'); L.new(b2.outputs[0], df.inputs['Normal']); add = node('AddShader'); L.new(em.outputs[0], add.inputs[0]); L.new(df.outputs[0], add.inputs[1])
        out = node('OutputMaterial'); L.new(add.outputs[0], out.inputs[0]); t = N.new('ShaderNodeTexImage'); t.name = 'target'; N.active = t
def finish(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = o = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o.name = name; o.data.transform(Matrix.Scale(.001, 4)); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-12], context='FACES_ONLY')
    bm.to_mesh(o.data); bm.free(); me = o.data
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(32)); w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 80; apply(o)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    w, h = CELL[name][3:]; pad = 5 / max(w, h)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=pad, margin_method='FRACTION', area_weight=.3, scale_to_bounds=False)
    if w != h:   # keep pixels square: pack for the shape of the cell
        bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.object.mode_set(mode='OBJECT'); uv = me = o.data; l = me.uv_layers.active.data; a = np.zeros(len(l) * 2, 'f4'); l.foreach_get('uv', a); a = a.reshape(-1, 2)
    a = (a - a.min(0)) / (a.max(0) - a.min(0)) * (1 - 6 / np.array([w, h])) + 3 / np.array([w, h]); l.foreach_set('uv', a.ravel()); return o
def bake(o, name, sheets):
    sh, x, y, w, h = CELL[name]; sc = bpy.context.scene
    for m in bpy.data.materials: m.node_tree.nodes['body'].outputs[0].default_value = float(name == 'body')
    for kind in 'dn':
        im = bpy.data.images.new('bake', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        for m in bpy.data.materials: m.node_tree.nodes['target'].image = im
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        r = sc.render.bake; r.margin = 6; sc.cycles.samples = 48 if kind == 'd' else 24
        if kind == 'd': bpy.ops.object.bake(type='EMIT')
        else: bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', normal_g='NEG_Y')
        a = np.zeros(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3]
        if kind == 'd': a = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)
        sheets[sh + '_' + kind][y:y + h, x:x + w] = (np.clip(a, 0, 1) * 255).round(); bpy.data.images.remove(im)
def write(o, name, extra=()):
    me = o.data; _, cx, cy, cw, ch = CELL[name]; me.calc_loop_triangles(); uv = me.uv_layers.active.data; seen, rows, tris = {}, [], []
    for t in me.loop_triangles:
        f = []
        for li in t.loops:
            v = me.vertices[me.loops[li].vertex_index].co; n = me.corner_normals[li].vector; u = uv[li].uv
            k = ('%.6f %.6f %.6f' % v[:], '%.6f %.6f' % ((cx + u[0] * cw) / S, 1 - (cy + (1 - u[1]) * ch) / S), '%.4f %.4f %.4f' % n[:])
            if k not in seen: seen[k] = len(rows) + 1; rows.append(k)
            f.append(seen[k])
        if len(set(f)) == 3: tris.append(f)
    for e, kind in extra:
        m = e.data; m.calc_loop_triangles(); x, y, w, h, _ = PATCH[kind]; mid = np.mean([v.co[:] for v in m.vertices], axis=0)
        for t in m.loop_triangles:
            if t.normal[0] * mid[0] < -.005: continue   # the back lies inside the gun
            f = []
            for i in t.vertices:   # 1 px per mm inside the patch, only so that every triangle has a direction
                v = m.vertices[i].co; k = ('%.6f %.6f %.6f' % v[:], '%.6f %.6f' % ((x + w / 2 + (v[1] - mid[1]) * 1000 + (v[0] - mid[0]) * 300) / S, 1 - (y + h / 2 - (v[2] - mid[2]) * 1000 + (v[0] - mid[0]) * 200) / S), '%.4f %.4f %.4f' % t.normal[:])
                if k not in seen: seen[k] = len(rows) + 1; rows.append(k)
                f.append(seen[k])
            if len(set(f)) == 3: tris.append(f)
    with open(f'{B}/kv_{name}.obj', 'w') as fh:
        fh.write('mtllib kv.mtl\nusemtl kv\n'); [fh.writelines(p + ' ' + r[i] + '\n' for r in rows) for i, p in enumerate(('v', 'vt', 'vn'))]
        fh.writelines('f ' + ' '.join(f'{i}/{i}/{i}' for i in t) + '\n' for t in tris)
    c = np.array([v.co[:] for v in me.vertices]); print('MADE', name, len(rows), 'vertices', len(tris), 'triangles', (c.min(0) * 1000).round(1), (c.max(0) * 1000).round(1), flush=True)
def picture(path, a=None):
    if a is None:
        i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; a = np.zeros(S * S * 4, 'f4'); i.pixels.foreach_get(a); bpy.data.images.remove(i); return (a.reshape(S, S, 4)[::-1, :, :3] * 255).round()
    i = bpy.data.images.new('out', S, S); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.dstack([a / 255, np.ones((S, S))])[::-1].astype('f4').ravel()); i.filepath_raw = path; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
def main(names):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; sc.cycles.device = 'GPU'
    surfaces(); names = names or list(MODEL); used = {CELL[n][0] for n in names}; sheets = {}
    for s in used:
        whole = all(n in names for n in CELL if CELL[n][0] == s)
        for k, c in (('d', (40, 41, 43)), ('n', (128, 128, 255))): sheets[f'{s}_{k}'] = np.full((S, S, 3), c, 'f4') if whole else picture(f'{B}/{s}_{k}.png')
    for n in names:
        o = finish(n, MODEL[n]()); extra = lettering() if n == 'body' else []; write(o, n, extra)
        for e, _ in extra: bpy.data.objects.remove(e)
        bake(o, n, sheets); bpy.data.objects.remove(o)
        if extra:
            for x, y, w, h, c in PATCH.values(): sheets['body_d'][y:y + h, x:x + w] = c; sheets['body_n'][y:y + h, x:x + w] = (128, 128, 255)
    for k, a in sheets.items(): picture(f'{B}/{k}.png', a)
main(sys.argv[sys.argv.index('--') + 1:])
