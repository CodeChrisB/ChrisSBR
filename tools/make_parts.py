"""Turns the Fallout 4 Kriss Vector into OBJ parts + one 2048 texture atlas.   python make_parts.py
Parts are kept in ONE shared gun space (metres, +y muzzle, +z up, origin = pistol grip), so every
part attaches with the same offset; only the animated ones get moved by the script."""
import os, sys
import numpy as np
from PIL import Image
import texture2ddecoder as t2d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from nif import Nif
SRC = os.path.join(HERE, '../source/unpacked'); OUT = os.path.join(HERE, '../build')
N, T = SRC + '/meshes/Weapons/KrissVector/', SRC + '/textures/weapons/KrissVector/'
# overall length of a Vector SMG with the stock out is 617 mm (KRISS data sheet), barrel tip to butt
REAL_LENGTH = 0.617
# sheet, x, y, w, h: every part keeps its original pixels (only the barrel is halved in height)
S = 2048
CELL = {'body': ('body', 0, 0, 2048, 2048), 'stock': ('stock', 0, 0, 2048, 2048), 'sight': ('sight', 0, 0, 2048, 2048),
        'mag': ('small', 0, 0, 1024, 2048), 'bolt': ('small', 1024, 0, 1024, 1024), 'handle': ('small', 1024, 1024, 1024, 512),
        'barrel': ('small', 1024, 1536, 512, 512), 'brass': ('small', 1536, 1536, 512, 512),
        'maglarge': ('att', 0, 0, 1024, 2048), 'muzzle': ('att', 1024, 0, 1024, 1024), 'grip': ('att', 1024, 1024, 1024, 1024),
        **{k: (sh, x, y, 1024, 1024) for sh, ks in (('att2', ('tango', 'angle', 'gripf', 'laser')), ('att3', ('stockl', 'stocku', 'laserf', 'aim')),
                                                    ('att4', ('eo', 'eof', 'acog', 'rmr')), ('att5', ('barska', 'aimf', 'rmrf', 'muzzlef')), ('att6', ('strike', 'pgrip')))
           for k, (x, y) in zip(ks, ((0, 0), (1024, 0), (0, 1024), (1024, 1024)))}}
SHEETS = ['body', 'stock', 'sight', 'small', 'att', 'att2', 'att3', 'att4', 'att5', 'att6']
TEX = {'body': ('Skin/Krissbody_fde_d', 'Krissbody_n'), 'stock': ('Attachments/kriss_stock_Std_tan_d', 'Attachments/kriss_stock_Std_n'),
       'sight': ('Attachments/Sight_Diamondhead_d', 'Attachments/Sight_Diamondhead_n'), 'mag': ('kriss_magazine_d', 'kriss_magazine_n'),
       'handle': ('kriss_bolthandle_d', 'kriss_bolthandle_n'), 'bolt': ('kriss_bolt_d', 'kriss_bolt_n'),
       'barrel': ('Kriss_barrel_d', 'Kriss_barrel_n'), 'maglarge': ('maglarge_d', 'kriss_magazine_n'),
       'muzzle': ('Attachments/kriss_muzzle_d', 'Attachments/kriss_muzzle_n'), 'grip': ('Attachments/kriss_Grip_RVG_blk_d', 'Attachments/kriss_Grip_RVG_n'),
       'gripf': ('Attachments/kriss_Grip_RVG_fde_d', 'Attachments/kriss_Grip_RVG_n'), 'tango': ('Attachments/kriss_Grip_Tango_D', 'Attachments/kriss_Grip_Tango_N'),
       'angle': ('Attachments/grip_angle_d', 'Attachments/grip_angle_n'), 'stockl': ('Attachments/kriss_stock_light_d', 'Attachments/kriss_stock_light_n'),
       'stocku': ('Attachments/kriss_stock_ubr_tan_d', 'Attachments/kriss_stock_ubr_n'),
       'laser': ('Attachments/tactical_insight_anpeq15_blk_d', 'Attachments/tactical_insight_anpeq15_n'), 'laserf': ('Attachments/tactical_insight_anpeq15_fde_d', 'Attachments/tactical_insight_anpeq15_n'),
       'strike': ('Attachments/tactical_StrikeRail_d', 'Attachments/tactical_StrikeRail_n'), 'pgrip': ('Skin/Krissbody_fde_d', 'Krissbody_n'),
       'aim': ('Attachments/scopes/Sight_Aimpoint_T-1M2_D', 'Attachments/scopes/Sight_Aimpoint_T-1M2_N'), 'eo': ('Attachments/scopes/Scope_EOtech_blk_D', 'Attachments/scopes/Scope_EOtech_N'),
       'eof': ('Attachments/scopes/Scope_EOtech_fde_D', 'Attachments/scopes/Scope_EOtech_N'), 'acog': ('Attachments/scopes/Sight_ACOG_blk_D', 'Attachments/scopes/Sight_ACOG_N'),
       'rmr': ('Attachments/scopes/Scope_RMR_D', 'Attachments/scopes/Scope_RMR_N'), 'barska': ('Attachments/scopes/Sight_Barska_D', 'Attachments/scopes/Sight_Barska_N')}
TEX['aimf'], TEX['rmrf'], TEX['muzzlef'] = TEX['aim'], TEX['rmr'], TEX['muzzle']   # sand copies, see sand()
# (nif, shape) -> (prop, texture)
SHAPES = [('KrissReceiver', 'kriss', 'body', 'body'), ('KrissReceiver', 'Trigger', 'trigger', 'body'),
          ('KrissReceiver', 'bolt1', 'handle', 'bolt'), ('KrissReceiver', 'bolt2', 'bolt', 'bolt2'),
          ('KrissMag', 'magazine', 'mag', 'mag'), ('KrissMag', '10mmBullet_0', 'mag', 'brass'), ('KrissMag', '10mmBullet_1', 'mag', 'brass'),
          ('KrissMag', '10mmBullet_002', 'mag', 'brass'), ('KrissMag', '10mmBullet_003', 'mag', 'brass'),
          ('KrissBarrelStd', 'BarrelStd', 'barrel', 'barrel'), ('KrissStock_Std', 'stock1', 'stock', 'stock'),
          ('IronSights_Diamondhead', 'IronSights_Diamondhead_rear', 'sight', 'sight'), ('IronSights_Diamondhead', 'IronSights_Diamondhead_front', 'sight', 'sight')]
# Attachments, worn only when chosen. The long magazine is a top, five equal pieces and a foot; STEP = one piece (FO4 units).
STEP = np.array([0, 2.42, 7.205])
BULLETS = [('10mmBullet_0', 'brass', 0), ('10mmBullet_1', 'brass', 0), ('10mmBullet_002', 'brass', 0), ('10mmBullet_003', 'brass', 0)]
EXTRA = {'supp': ('KrissSuppressor', [('Angry_Suppressor', 'muzzle', 0)]), 'grip': ('KrissFortGrip_RVG', [('RVG', 'grip', 0)]),
         'suppl': ('KrissBarrelShroud', [('CRB_ENHANCED_SHROUD', 'muzzlef', 0)]),
         # 40 rounds = a third longer than the normal 30; 15 = the normal one with its foot moved up. All seven pieces looked absurd.
         'magmed': ('KrissMagLange', [('magazine', 'maglarge', 0), ('1', 'maglarge', 0), ('6', 'maglarge', 4)] + BULLETS),
         'magsm': ('KrissMag', [('magazine', 'mag', 0)] + BULLETS), 'triggerc': ('KrissReceiver', [('Trigger', 'brass', 0)]),
         'gripf': ('KrissFortGrip_RVG', [('RVG', 'gripf', 0)]), 'gript': ('KrissFortGrip_tango', [('tango', 'tango', 0)]), 'gripa': ('KrissFortGrip_MVG', [('Angled_grip', 'angle', 0)]),
         'stockl': ('KrissStock_light', [('Stock_light', 'stockl', 0), ('Stock_light_1', 'stockl', 0)]), 'stocku': ('KrissStock_UBR', [('Stock_0', 'stocku', 0)]),
         'laser': ('Kriss_ANPEQ15_R', [('tactical_AN_PEQ15_R', 'laser', 0)]), 'laserf': ('Kriss_ANPEQ15_R', [('tactical_AN_PEQ15_R', 'laserf', 0)]),
         'rail': ('KrissBarrelStrikeRail', [('Strike_Rail_System', 'strike', 0)]),
         # the pistol grip is one piece with the body: its skin once more, a little thicker and sand coloured
         'pgrip': ('KrissReceiver', [('kriss', 'pgrip', 0)]),
         # any other sight: the iron sights fold down
         'fold': ('Scope/KrissScopeBarska', [('IronSights_Diamondhead_front_fold', 'sight', 0), ('IronSights_Diamondhead_rear_fold', 'sight', 0)]),
         **{p: ('Scope/KrissScope' + n, [(s, t, 0)]) for p, n, s, t in (
             ('aim', 'AimpointT1M2', 'Scope_AimpointT1_M2', 'aim'), ('aimf', 'AimpointT1M2', 'Scope_AimpointT1_M2', 'aimf'), ('rmr', 'TrijiconRMR', 'Scope_Trijicon_rmr', 'rmr'),
             ('rmrf', 'TrijiconRMR', 'Scope_Trijicon_rmr', 'rmrf'), ('barska', 'Barska', 'Scope_Barska', 'barska'), ('acog', 'TrijiconACOG', 'Scope_Trijicon_ACOG', 'acog'),
             ('eo', 'EOtech552', 'Scope_EOtech_552', 'eo'), ('eof', 'EOtech552', 'Scope_EOtech_552', 'eof'))}}
MOVE = {'laser': np.array([.35, -7, 1.2]), 'laserf': np.array([.35, -7, 1.2]), **{g: np.array([0, 0, -1.05]) for g in ('grip', 'gripf', 'gript', 'gripa')}}   # the pack hangs it on a longer rail in front of the gun; foregrips sit under the rail handguard, without it the store does not offer them
SHRINK = {'supp': (.8, np.array([0, 40.84, 1.125])), 'suppl': (np.array([.95, .64, .95]), np.array([0, 40.84, 1.125]))}   # size, and the point that stays: where the barrel leaves the body
def dds(path):
    b = open(path, 'rb').read(); h, w = np.frombuffer(b, '<u4', 2, 12); f, = np.frombuffer(b, '<u4', 1, 128); d = b[148:]
    w, h, f = int(w), int(h), int(f)
    fn = {70: t2d.decode_bc1, 71: t2d.decode_bc1, 72: t2d.decode_bc1, 77: t2d.decode_bc3, 78: t2d.decode_bc3, 83: t2d.decode_bc5, 98: t2d.decode_bc7, 99: t2d.decode_bc7}
    if f in fn: a = np.frombuffer(fn[f](d, w, h), 'u1').reshape(h, w, 4)[..., [2, 1, 0, 3]].copy()
    elif f in (87, 88, 91): a = np.frombuffer(d, 'u1', w * h * 4).reshape(h, w, 4)[..., [2, 1, 0, 3]].copy()
    elif f in (28, 29): a = np.frombuffer(d, 'u1', w * h * 4).reshape(h, w, 4).copy()
    else: raise SystemExit(f'{path}: dxgi {f}')
    return a
def main():
    os.makedirs(OUT, exist_ok=True)
    dif, nrm = ({k: Image.new('RGB', (S, S), c) for k in SHEETS} for c in ((40, 40, 42), (128, 128, 255)))
    for k, (sh, x, y, w, h) in CELL.items():
        if k == 'brass': dif[sh].paste((176, 128, 62), (x, y, x + w, y + h)); continue
        d, n = (dds(T + t + '.dds') for t in TEX[k])
        if k in ('body', 'stock', 'stocku', 'gripf', 'laserf', 'eof'): d = lighter_tan(d)
        if k in ('aimf', 'rmrf', 'muzzlef', 'pgrip'): d = sand(d)
        xy = n[..., :2] / 127.5 - 1; z = np.sqrt(np.clip(1 - (xy ** 2).sum(-1), 0, 1))
        n = np.dstack([n[..., :2], (z * 127.5 + 127.5).astype('u1')])
        dif[sh].paste(Image.fromarray(d[..., :3]).resize((w, h), Image.LANCZOS), (x, y)); nrm[sh].paste(Image.fromarray(n).resize((w, h), Image.LANCZOS), (x, y))
    # FO4 units -> metres; origin at the grip
    raw = []
    for nif, shape, prop, tex in SHAPES:
        for _, d, v, n in Nif(N + nif + '.nif').shapes():
            if d['name'] == shape: raw.append((nif, prop, {'bolt2': 'bolt'}.get(tex, tex) if shape != 'bolt1' else 'handle', d, v.copy(), n)); break
        else: raise SystemExit(f'{shape} missing')
    for prop, (nif, shapes) in EXTRA.items():
        have = {d['name']: (d, v, n) for _, d, v, n in Nif(N + nif + '.nif').shapes()}
        for name, tex, up in shapes:
            d, v, n = have[name]; k, o = SHRINK.get(prop, (1, 0)); v = (v - o) * k + o + STEP * up + MOVE.get(prop, 0)
            if prop == 'magsm' and name == 'magazine': v = v + STEP * .7 * (v[:, 2:] < -12)
            if prop == 'pgrip':
                inside = (v[:, 2] > -8.3) & (v[:, 2] < -.9) & (v[:, 1] < 15.6) & (abs(v[:, 0]) < 1.25)
                t = d['t'][inside[d['t']].all(1)]; use = np.unique(t); new = np.zeros(len(v), int); new[use] = np.arange(len(use))
                v, n = v[use] + .07 * n[use] / np.linalg.norm(n[use], axis=1, keepdims=True), n[use]; d = {**d, 't': new[t], 'uv': d['uv'][use]}
            raw.append((nif, prop, tex, d, v, n))
    mag_off = np.array(Nif(N + 'KrissReceiver.nif').world(9)[:3, 3])
    return raw, mag_off, dif, nrm
def sand(d):
    d = d.copy(); d[..., :3] = np.clip(d[..., :3] * np.array((1.5, 1.25, .9)) + np.array((62, 48, 28)), 0, 255); return d
def lighter_tan(d):
    """The mod's tan is brown in daylight: lift it to the sand colour of its preview picture. Black parts and red marks stay."""
    a = d[..., :3].astype('f4'); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.clip((r - b - 8) / 14, 0, 1) * np.clip((g / np.maximum(r, 1) - .55) / .15, 0, 1)
    d = d.copy(); d[..., :3] = np.clip(a * (1 + m[..., None] * (np.array(TAN) - 1)), 0, 255); return d
TAN = (1.5, 1.52, 1.4)   # factor per channel
GRIP = np.array([0.0, 14.0, -4.0])   # FO4 units: the pistol grip, becomes the origin
def export(raw, mag_off):
    y = np.concatenate([v[:, 1] + (mag_off[1] if p == 'mag' else 0) for _, p, _, _, v, _ in raw if p not in EXTRA])
    k = REAL_LENGTH / (y.max() - y.min()); props = {}
    for nif, prop, tex, d, v, n in raw:
        v = (v + (mag_off if prop.startswith('mag') else 0) - GRIP) * k
        _, cx, cy, cw, ch = CELL[tex]; uv = d['uv']; uv = uv - np.floor(uv.min(0) + 1e-3)
        assert uv.min() > -0.01 and uv.max() < 1.01, (d['name'], uv.min(0), uv.max(0))
        if tex == 'brass': uv = uv * 0 + 0.5
        props.setdefault(prop, []).append((v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), (np.array([cx, cy]) + uv * np.array([cw, ch])) / S, d['t']))
    info = {}
    for prop, parts in props.items():
        with open(f'{OUT}/kv_{prop}.obj', 'w') as f:
            base = 1; f.write('mtllib kv.mtl\nusemtl kv\n')
            for v, n, uv, t in parts:
                f.writelines('v %.6f %.6f %.6f\n' % tuple(q) for q in v); f.writelines('vt %.6f %.6f\n' % (a, 1 - b) for a, b in uv)
                f.writelines('vn %.4f %.4f %.4f\n' % tuple(q) for q in n)
                f.writelines('f ' + ' '.join(f'{i}/{i}/{i}' for i in q) + '\n' for q in t + base); base += len(v)
        a = np.concatenate([q[0] for q in parts]); info[prop] = (a.min(0), a.max(0), sum(len(q[3]) for q in parts))
    open(OUT + '/kv.mtl', 'w').write('newmtl kv\nmap_Kd body_d.png\nmap_Bump body_n.png\n')
    return info, k
if __name__ == '__main__':
    raw, mag, dif, nrm = main()
    for k in SHEETS: dif[k].save(f'{OUT}/{k}_d.png'); nrm[k].save(f'{OUT}/{k}_n.png')
    info, k = export(raw, mag); print('metres per unit', k)
    for p, (lo, hi, t) in info.items(): print(p, lo.round(4), hi.round(4), t, 'tris')
