"""(with "-- <build dir> att" only the pictures att_*.png of the attachments)  blender -b -P render.py -- <build dir> : side, three-quarter and exploded pictures, plus a transparent icon."""
import bpy, sys, os, math
from mathutils import Vector
ARG = sys.argv[sys.argv.index('--') + 1:]; B = ARG[0]; ATT = 'att' in ARG[1:]; 
ATT_SHEET = {'supp': 'att', 'suppl': 'att5', 'grip': 'att', 'magmed': 'att', 'magsm': 'small', 'triggerc': 'small', 'gripf': 'att2', 'gript': 'att2', 'gripa': 'att2', 'laser': 'att2',
             'stockl': 'att3', 'stocku': 'att3', 'laserf': 'att3', 'aim': 'att3', 'eo': 'att4', 'eof': 'att4', 'acog': 'att4', 'rmr': 'att4', 'barska': 'att5', 'aimf': 'att5', 'rmrf': 'att5', 'fold': 'sight', 'rail': 'att6', 'pgrip': 'att6'}
EXTRA = tuple(ATT_SHEET)
import glob, shutil
for f in glob.glob(os.path.join(B, '..', 'paint', '*.png')): shutil.copy(f, B)   # sheets touched up by hand
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; obs = {}
SHEET = {'body': 'body', 'trigger': 'body', 'stock': 'stock', 'sight': 'sight', **ATT_SHEET}   # the rest: small
def material(sheet):
    m = bpy.data.materials.new(sheet); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for f, out in ((sheet + '_d.png', 'Base Color'), (sheet + '_n.png', None)):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(B, f))
        if out: nt.links.new(t.outputs[0], b.inputs[out])
        else:
            t.image.colorspace_settings.name = 'Non-Color'
            s = nt.nodes.new('ShaderNodeSeparateColor'); c = nt.nodes.new('ShaderNodeCombineColor'); i = nt.nodes.new('ShaderNodeInvert')
            nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[0], c.inputs[0]); nt.links.new(s.outputs[1], i.inputs[1]); nt.links.new(i.outputs[0], c.inputs[1]); nt.links.new(s.outputs[2], c.inputs[2])
            n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(c.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.5
    return m
mats = {k: material(k) for k in ('body', 'stock', 'sight', 'small', 'att', 'att2', 'att3', 'att4', 'att5', 'att6')}
for f in sorted(os.listdir(B)):
    if f.startswith('kv_') and f.endswith('.obj') and not f.startswith('kv_shop_') and (ATT or f[3:-4] not in EXTRA):
        bpy.ops.wm.obj_import(filepath=os.path.join(B, f), forward_axis='Y', up_axis='Z'); o = bpy.context.selected_objects[0]
        o.data.materials.clear(); o.data.materials.append(mats[SHEET.get(f[3:-4], 'small')]); obs[f[3:-4]] = o
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .68, 1)
for loc, e in (((-2, -1, 2), 60), ((-1.5, 2, 1), 40), ((2, 0, 2), 30)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.5; l.location = loc
    l.rotation_euler = (Vector((0, .05, 0)) - l.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items} else 'BLENDER_EEVEE_NEXT'
def shot(name, frm, scale, res, target=(0, .02, -.02), alpha=False):
    cam.location = Vector(target) + Vector(frm).normalized() * 2; cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.film_transparent = alpha
    sc.render.filepath = os.path.join(B, name); bpy.ops.render.render(write_still=True)
if ATT:
    BASE = {'mag': 'mag', 'stock': 'stock', 'sight': 'sight', 'trigger': 'trigger'}
    LOOKS = [('supp', 'rail', 'pgrip', 'gripa', 'magsm', 'aim', 'stockl'), ('suppl', 'rail', 'gript', 'aimf', 'stocku', 'laser'), ('rail', 'grip', 'magmed', 'rmr', 'laserf'), ('rail', 'pgrip', 'rmrf', 'triggerc'),
             ('gripa', 'barska', 'laser'), ('suppl', 'acog', 'gript'), ('eo', 'magsm', 'stocku'), ('eof', 'laserf', 'stockl')]
    KIND = lambda k: 'mag' if k.startswith('mag') else 'stock' if k.startswith('stock') else 'trigger' if k.startswith('trigger') else 'sight' if k in ('aim', 'aimf', 'rmr', 'rmrf', 'barska', 'acog', 'eo', 'eof') else k
    for i, look in enumerate(LOOKS):
        base = {**BASE, **{KIND(k): k for k in look if KIND(k) in BASE}}
        on = {'body', 'handle', 'bolt', 'barrel', *look, *base.values()} | ({'fold'} if base['sight'] != 'sight' else set())
        for k, o in obs.items(): o.hide_render = k not in on
        shot(f'look_{i}.png', (1 if i % 2 else -1, .35, .25), .95, (900, 600), (0, .07, -.05))
    sys.exit()
shot('side.png', (-1, 0, 0), .72, (1400, 700)); shot('three.png', (-1, .7, .45), .66, (1400, 800)); shot('icon.png', (1, 0, 0), .76, (1024, 512), (0, .028, -.035), alpha=True)
obs['mag'].location = (0, .0, -.12); obs['handle'].location = (-.06, 0, 0); obs['bolt'].location = (0, .16, .0); obs['trigger'].location = (-.05, 0, -.0)
shot('exploded.png', (-1, .5, .3), .8, (1400, 800), (0, .06, -.05))
shot('close.png', (-1, .35, .3), .3, (1600, 1000), (0, .1, .02))
