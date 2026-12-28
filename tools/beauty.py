"""blender -b -P tools/beauty.py -- <absolute build dir> att : presentation pictures of the gun in build/renders."""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py'), encoding='utf8').read().split('\nif ATT:')[0]; exec(src)
OUT = os.path.join(B, 'renders'); os.makedirs(OUT, exist_ok=True)
sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .055, .065, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = size; l.data.color = col; l.location = loc
    l.rotation_euler = (Vector((0, .02, 0)) - l.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l); return l
cam.data.type = 'PERSP'; cam.data.lens = 85; cam.data.clip_start = .01
BASE = {'body', 'handle', 'bolt', 'barrel', 'trigger', 'mag', 'stock', 'sight'}
def paint(sheet, colour):
    n = next(n for n in mats[sheet].node_tree.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].links and n.outputs[0].links[0].to_socket.name == 'Base Color')
    n.image = bpy.data.images.load(os.path.join(B, 'colours', f'{sheet}_{colour}.png') if colour else os.path.join(B, sheet + '_d.png'), check_existing=True)
def pic(name, on, frm, dist, target=(0, .02, -.02), colour=None):
    for k, o in obs.items(): o.hide_render = k not in on
    for s in ('body', 'stock', 'att3'): paint(s, colour)
    t = Vector(target); v = Vector(frm).normalized(); cam.location = t + v * dist; cam.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
    s = 1 if frm[0] > 0 else -1; ls = [light((s * 1.1, .7, 1.1), 26, .9), light((s * 1.3, -.9, .3), 9, 1.2, (.8, .9, 1)), light((-s * .8, -.2, 1.2), 30, .5, (1, .93, .82)), light((s * .3, 1.4, .2), 8, .6)]
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.film_transparent = False; sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    for l in ls: bpy.data.objects.remove(l)
A = lambda *add, drop=(): (BASE - set(drop)) | set(add)
pic('01_left', BASE, (-1, .08, .06), 1.85); pic('02_right', BASE, (1, .08, .06), 1.85)
pic('03_front_left', BASE, (-1, .85, .38), 1.65, (0, .03, -.03)); pic('04_back_right', BASE, (1, -.7, .4), 1.65, (0, .0, -.03))
pic('05_closeup', BASE, (-1, .45, .2), .62, (0, .19, .03))
full = A('fold', 'eo', 'supp', 'rail', 'gript', drop=('sight',)); pic('06_suppressor_holo', full, (-1, .6, .3), 2.0, (0, .09, -.02))
pic('07_scope_laser_heavy_stock', A('fold', 'acog', 'suppl', 'rail', 'grip', 'laser', 'stocku', 'magmed', drop=('sight', 'stock', 'mag')), (1, .55, .28), 2.15, (0, .09, -.05))
pic('08_compact', A('fold', 'rmr', 'magsm', 'stockl', 'gripa', drop=('sight', 'mag', 'stock')), (-1, .5, .3), 1.7, (0, .03, 0))
for i, c in enumerate(('teal_blue', 'brick_red', 'military_green', 'stealth_black')): pic(f'{9 + i:02d}_{c}', BASE, (-1, .6, .3), 1.75, (0, .02, -.03), c)
