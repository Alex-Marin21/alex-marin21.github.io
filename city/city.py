# Builds and renders the project city:  blender -b --factory-startup -P city/city.py -- <out.png> [scale%] [samples]
import bpy, json, math, random, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
out, scale, samples = args[0], int(args[1]) if len(args) > 1 else 100, int(args[2]) if len(args) > 2 else 128
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

GRASS, LAWN, SAND, SEA, SHALLOW, ROAD, PAVE = '#dcebbd', '#b7dc86', '#f3d9a8', '#8fc8de', '#b4dcea', '#fbf6ea', '#eadfcb'
PLUM, PINK, MAGENTA, BLUSH, WHITE = '#34103a', '#ff6fae', '#c40f63', '#ffc0d8', '#ffffff'
ORANGE, YELLOW, BLUE, TEAL, GREEN, BROWN, VIOLET = '#f28a1e', '#ffc93c', '#2f6fd0', '#1f9d8a', '#17935a', '#7a4a26', '#6d3fd6'

mats = {}
def mat(c):
    if c not in mats:
        m = mats[c] = bpy.data.materials.new(c)
        m.use_nodes = True
        rgb = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb] + [1]
        b.inputs['Roughness'].default_value = .85
    return mats[c]

group = None
groups = {}
def own(o, c):
    o.data.materials.clear(); o.data.materials.append(mat(c))
    if group: groups.setdefault(group, []).append(o)
    return o

def box(x, y, z, w, d, h, c, bevel=.04, rot=0):
    """x, y: centre. z: bottom."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + h / 2), rotation=(0, 0, rot))
    o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False)
    if bevel:
        m = o.modifiers.new('b', 'BEVEL'); m.width = min(bevel, w / 3, d / 3, h / 3); m.segments = 2
    return own(o, c)

def cyl(x, y, z, r, h, c, n=24, r2=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(x, y, z + h / 2), rotation=rot)
    return own(bpy.context.object, c)

def ball(x, y, z, r, c, sub=2, s=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(x, y, z)); o = bpy.context.object; o.scale = s
    return own(o, c)

def poly(points, z, c):
    m = bpy.data.meshes.new('p'); m.from_pydata([(x, y, z) for x, y in points], [], [range(len(points))])
    o = bpy.data.objects.new('p', m); scene.collection.objects.link(o); return own(o, c)

font = bpy.data.fonts.load('C:/Windows/Fonts/ariblk.ttf')
def text(s, x, y, z, size, c):
    bpy.ops.object.text_add(location=(x, y, z), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object
    o.data.body, o.data.size, o.data.extrude, o.data.font = s, size, .08, font
    o.data.align_x = o.data.align_y = 'CENTER'
    return own(o, c)

def stripes(x, y, z, w, d, n, a, b, drop=.5):
    """Sloped striped awning; y is the wall it hangs on."""
    for i in range(n):
        o = box(x - w / 2 + w / n * (i + .5), y - d / 2, z - drop / 2, w / n, math.hypot(d, drop), .12, (a, b)[i % 2], 0)
        o.rotation_euler.x = math.atan2(drop, d)

def tree(x, y, s=1):
    cyl(x, y, 0, .16 * s, .9 * s, BROWN, 6)
    o = ball(x, y, 1.75 * s, 1.05 * s, random.choice(['#6fae45', '#7fbd52', '#5f9f3d']), 1, (1, 1, 1.15)); o.rotation_euler.z = random.random() * 6

def car(x, y, c, rot=0, z=0):
    parts = [box(0, 0, .18, 1.0, 2.1, .42, c, .12), box(0, -.1, .58, .86, 1.05, .36, '#2b3350', .12)]
    parts += [cyl(sx * .5, sy * .65, .02, .22, .14, '#222222', 12, rot=(0, math.pi / 2, 0)) for sx in (-1, 1) for sy in (-1, 1)]
    for o in parts:
        p = Vector(o.location); p.rotate(__import__('mathutils').Euler((0, 0, rot)))
        o.location = p + Vector((x, y, z + (.1 if o in parts[2:] else 0))); o.rotation_euler.z += rot

def lamp(x, y):
    cyl(x, y, 0, .05, 2.3, PLUM, 8); ball(x, y, 2.4, .17, PINK, 2)

def umbrella(x, y, a=PINK):
    cyl(x, y, 0, .05, 1.7, WHITE, 8); cyl(x, y, 0.65, .5, .08, WHITE, 16)
    for i in range(8):
        t, u = i * math.pi / 4, (i + 1) * math.pi / 4
        m = bpy.data.meshes.new('u'); m.from_pydata([(0, 0, 2.05), (math.cos(t), math.sin(t), 1.55), (math.cos(u), math.sin(u), 1.55)], [], [(0, 1, 2)])
        o = bpy.data.objects.new('u', m); o.location = (x, y, 0); scene.collection.objects.link(o); own(o, (a, WHITE)[i % 2])

# ---------- land
box(0, 0, -1, 260, 260, 1, GRASS, 0)
poly([(-29, -80), (-25, 80), (-130, 80), (-130, -80)], .02, SAND)
poly([(-32, -80), (-28, 80), (-130, 80), (-130, -80)], .04, SHALLOW)
poly([(-41, -80), (-37, 80), (-130, 80), (-130, -80)], .06, SEA)
X, Y = (-13, 0, 13), (6.6, -6.2)
for y in (0.2, 13.6, -13): box(39.5, y, 0, 121, 2.6, .05, ROAD, 0)
for x in (-19.7, -6.5, 6.5, 19.7): box(x, .3, 0, 2.6, 29.2, .06, ROAD, 0)
for x in X:
    for y in Y: box(x, y, 0, 10.2, 9.6, .16, PAVE, .05)

# ---------- cinema (Netflix Clone)
group = 'netflix'
x, y = X[0], Y[0] + 1
box(x, y, .1, 8, 5.6, 5.6, PLUM, .1); box(x, y, 5.7, 8.4, 6, .35, MAGENTA)
box(x, y - 3.2, 2.5, 7, 1.4, 1.5, PINK, .08); text('CINEMA', x, y - 3.95, 3.25, 1.25, WHITE)
for i in range(13): ball(x - 3.3 + i * .55, y - 3.93, 2.62, .1, YELLOW, 1); ball(x - 3.3 + i * .55, y - 3.93, 3.9, .1, YELLOW, 1)
for i in (-1, 0, 1): box(x + i * 1.2, y - 2.82, .1, 1, .1, 1.9, BLUSH, 0)
for s in (-1, 1): box(x + s * 3, y - 2.85, .6, 1.1, .1, 1.5, (ORANGE, TEAL)[s > 0], 0)
# clapperboard on the roof
box(x, y, 6.05, 3.4, .3, 1.9, WHITE, .05)
for i in range(5): box(x - 1.36 + i * .68, y - .02, 8.0, .68, .34, .5, (PLUM, YELLOW)[i % 2], 0)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.6, radius2=.6, depth=.2, location=(x, y - .2, 6.95), rotation=(math.pi / 2, math.pi / 2, 0)); own(bpy.context.object, MAGENTA)

# ---------- office (AssetMgr)
group = 'assetmgr'
x, y = X[1], Y[0] + 1
box(x, y, .1, 5.6, 5, 8.2, '#dff1f7', .1); box(x, y, 8.3, 5.9, 5.3, .3, WHITE)
for f in range(4):
    for i in range(4):
        z = 2.5 + f * 1.4; c = random.choice([BLUE, '#4b8be0', '#4b8be0', '#78b4ee', YELLOW])
        box(x - 2.0 + i * 1.33, y - 2.5, z, .95, .12, .95, c, 0); box(x + 2.8, y - 1.8 + i * 1.2, z, .12, .85, .95, c, 0); box(x - 2.8, y - 1.8 + i * 1.2, z, .12, .85, .95, c, 0)
box(x, y - 2.6, .1, 2.4, .3, 1.8, PLUM, 0); box(x, y - 3, 1.95, 3.2, 1.2, .18, MAGENTA)
# laptop on the roof
box(x, y - .6, 8.6, 3.6, 2.2, .22, '#c9cfdb', .06); box(x, y - .7, 8.8, 3.0, 1.3, .06, PLUM, 0)
o = box(x, y + .55, 8.7, 3.6, .2, 2.3, '#c9cfdb', .06); o.rotation_euler.x = -.2
o = box(x, y + .4, 8.95, 3.2, .1, 1.85, BLUE, 0); o.rotation_euler.x = -.2

# ---------- stage and crowd (CrowdWise)
group = 'crowdwise'
x, y = X[2], Y[1] + .5
box(x, Y[1], .16, 10.2, 9.6, .03, LAWN, 0)
box(x, y, .1, 8.2, 3.8, 1, PLUM, .06); box(x, y + 1.6, 1.1, 7.4, .3, 2.8, '#4a1a52', 0)
box(x, y + 1.4, 1.4, 5, .15, 2.4, PINK, 0)
for i, h in enumerate((.8, 1.4, 1, 1.9, 1.2, .7)): box(x - 1.9 + i * .76, y + 1.3, 1.55, .48, .12, h, (WHITE, YELLOW)[i % 2], 0)
for sx in (-1, 1):
    for sy in (-.6, 1.6): box(x + sx * 3.9, y + sy, .1, .22, .22, 3.9, '#b9bccb', 0)
    box(x + sx * 3.1, y - 1.1, 1.1, .9, .8, 1.9, '#1d0a22', .05)
for i in range(8): box(x - 3.85 + i * 1.1, y + .6, 4.0, 1.1, 2.8, .3, (MAGENTA, BLUSH)[i % 2], 0)
for _ in range(75):
    px, py = x + random.uniform(-4.6, 4.6), random.uniform(Y[1] - 4.5, Y[1] - 1.8)
    c = random.choice([MAGENTA, ORANGE, YELLOW, BLUE, TEAL, VIOLET, WHITE, PINK])
    cyl(px, py, .18, .17, .55, c, 8, .12); ball(px, py, .88, .15, random.choice(['#f2c9a5', '#c98f62', '#8a5a3a']), 1)

# ---------- pharmacy (FarmaciePro)
group = 'farmacie'
x, y = X[0], Y[1] + .8
box(x, y, .1, 7.4, 5.2, 3.6, WHITE, .1); box(x, y, 3.7, 7.8, 5.6, .35, '#d3efe0')
stripes(x, y - 2.6, 2.9, 7, 1.3, 10, GREEN, WHITE)
box(x, y - 2.62, .1, 1.5, .1, 2, '#bfe6d2', 0)
for s in (-1, 1): box(x + s * 2.3, y - 2.62, .7, 2, .1, 1.3, '#8fd3b2', 0)
box(x, y - 1, 5.2, 3.4, .6, 1.1, GREEN, .05); box(x, y - 1, 4.05, 1.1, .62, 3.4, GREEN, .05)
for px, c in ((-2.6, MAGENTA), (2.6, ORANGE)):  # pills
    cyl(x + px, y - .5, 4.5, .42, .8, WHITE, 20); cyl(x + px, y - .5, 5.1, .42, .6, c, 20); ball(x + px, y - .5, 5.7, .42, c, 3); ball(x + px, y - .5, 4.5, .42, WHITE, 3)

# ---------- restaurant (Daily Calories)
group = 'calories'
x, y = X[1], Y[1] + 1.4
box(x, y, .1, 7, 4.4, 3.2, '#ffb36b', .1); box(x, y, 3.3, 7.4, 4.8, .35, '#c9512f')
stripes(x, y - 2.2, 2.8, 6.6, 1.3, 10, '#c9512f', WHITE)
box(x, y - 2.22, .1, 1.4, .1, 1.9, PLUM, 0)
for s in (-1, 1): box(x + s * 2.1, y - 2.22, .7, 1.8, .1, 1.2, '#fff0c9', 0)
tilt = (math.pi / 2 - .25, 0, 0)  # a plate with a fried egg
cyl(x, y - .4, 4.9, 1.75, .18, WHITE, 40, rot=tilt); cyl(x, y - .5, 4.93, 1.3, .18, '#dfe6ee', 40, rot=tilt)
ball(x - .1, y - .62, 5.0, .95, WHITE, 3, (1, .16, .85)); ball(x + .1, y - .75, 5.0, .42, ORANGE, 3, (1, .5, 1))
for s in (-1, 1): box(x + s * 2.3, y - .4, 3.65, .16, .14, 2.5, '#9aa3b5', .03)
for i in (-1, 0, 1): box(x - 2.3 + i * .2, y - .4, 6.0, .09, .12, .75, '#9aa3b5', 0)
ball(x + 2.3, y - .4, 6.3, .36, '#9aa3b5', 3, (.8, .3, 1.2))
for i in (-1, 0, 1): umbrella(x + i * 3, Y[1] - 3.4, '#c9512f')

# ---------- smart parking: the cardboard tower with a servo lift (Arduino)
group = 'parking'
CARD, EDGE, DARK, SERVO = '#cf9f69', '#a97a48', '#23202b', '#2456c8'
def line(p, q, r=.045, c=DARK):
    p, q = Vector(p), Vector(q); d = q - p
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=d.length, location=(p + q) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler())
    own(bpy.context.object, c)
x, y = X[2], Y[0]
box(x, y, .16, 9.6, 9, .08, CARD, .03)
tx, ty, W, D, H = x - .4, y + 2.5, 3.4, 3.4, 6.6
box(tx, ty + D / 2, .2, W, .16, H, EDGE, 0)
for sx in (-1, 1): box(tx + sx * W / 2, ty, .2, .18, D, H, CARD, 0)
box(tx, ty, H + .2, W + .3, D + .2, .18, CARD, 0)
for z in (.25, 2.35, 4.45): box(tx, ty, z, W - .2, D - .1, .12, DARK, 0)
for z, c in ((.35, TEAL), (4.55, MAGENTA)): car(tx, ty - .55, c, 0, z)
for sx in (-1, 1):  # the two open doors
    a = .45; cx = tx + sx * (W / 2 + 1.1 * math.cos(a)); cy = ty - D / 2 - 1.1 * math.sin(a)
    box(cx, cy, .2, 2.2, .16, H - .3, CARD, 0, -sx * a)
cyl(tx, ty, H + .38, 1.35, .06, '#1b9be0', 32)
# pulley wheel, servo and the panel that holds them
a, wx, wy, wz, R = .8, tx + 1.05, ty - .75, H + 2.25, 1.6
n = Vector((math.sin(a), -math.cos(a), 0))
for off, rad, c in ((-.22, R, '#b9dcc3'), (0, R - .22, DARK), (.22, R, '#f1eee8')):
    p = Vector((wx, wy, wz)) + n * off; cyl(p.x, p.y, p.z - .1, rad, .2, c, 48, rot=(math.pi / 2, 0, a))
p = Vector((wx, wy, wz)) + n * .34; box(p.x, p.y, p.z - .18, .36, .06, .36, '#a9a6a2', 0, a)
p = Vector((wx, wy, wz)) - n * .75; box(p.x, p.y, p.z - .3, .5, .8, .6, SERVO, .04, a)
p = Vector((wx, wy, wz)) - n * 1.2; box(p.x, p.y, H + .38, 1.1, .12, 2.9, '#d9d5cf', 0, a)
# lift: the string runs from the wheel to a platform with a car on it
lx, ly, lz = wx - (R - .1) * math.cos(a), wy - (R - .1) * math.sin(a) - .9, 2.4
line((lx, ly + .3, wz), (lx, ly, lz + 2.1))
for sx in (-1, 1):
    for sy in (-1, 1): line((lx, ly, lz + 2.1), (lx + sx * .95, ly + sy * 1.1, lz + .1))
box(lx, ly, lz, 2.1, 2.5, .14, EDGE, 0); car(lx, ly, ORANGE, 0, lz + .1)
# disc, barrier and buttons
cyl(x - .6, y - 2.7, .24, 1.45, .08, DARK, 48)
box(x - 3.4, y - 3.1, .24, .8, .6, .8, SERVO, .04); o = box(x - 2.2, y - 3.1, 1.5, 2.8, .16, .34, EDGE, 0); o.rotation_euler.y = -.35
o = box(x + 3.1, y - 2.4, .24, 1.7, 3.4, .2, WHITE, .04)
for i in range(3): cyl(x + 3.1, y - 3.4 + i, .44, .34, .16, YELLOW, 24)
for i, c in enumerate(('#e3342f', ORANGE, YELLOW, BROWN)): line((x + 2.5 + i * .3, y - .8, .4), (tx + 1.2 + i * .2, ty - 1.75, .4), .05, c)
group = None

# ---------- streets, trees, sea
for px, py, c, r in ((-9, .7, YELLOW, 1), (3, -.3, MAGENTA, 1), (9.5, .7, WHITE, 1), (-16, -.3, VIOLET, 1), (-6.0, 8, TEAL, 0), (6.9, -6, ORANGE, 0), (6.0, 9, BLUE, 0), (-6.9, -9, WHITE, 0), (16, -.3, TEAL, 1)):
    car(px, py, c, r * math.pi / 2)
for px in (-17, -9, -4, 4, 9, 17):
    for py in (1.75, -1.4): lamp(px, py)
for px in X:
    for sx in (-4.6, 4.6):
        if px != X[2]: tree(px + sx, Y[0] - 3.9, .8)
        if px == X[0]: tree(px + sx, Y[1] - 3.9, .8)
EAST = [(27, 7), (34, 7), (41, 7), (27, -6.3), (34, -6.3), (41, -6.3), (48, 7), (48, -6.3)]
for _ in range(230):
    px, py = random.uniform(-25, 62), random.uniform(-38, 62)
    if -22 < px < 22.5 and -16.5 < py < 16.5 or px > 20 and min(abs(py - q) for q in (.2, 13.6, -13)) < 2.6 or any(abs(px - a) < 3 and abs(py - b) < 3 for a, b in EAST) or py < -16 and abs(px) < 30 and random.random() < .6: continue
    tree(px, py, random.uniform(.8, 1.5))
def house(px, py, c):
    box(px, py, 0, 3.6, 3, 2, '#f4e9d8', .04)
    o = cyl(px, py, 2, 3, 1.5, c, 4, .0, (0, 0, math.pi / 4)); o.scale = (1, .85, 1)
for i in range(7):
    for j in range(2): house(-17 + i * 6.6, 20 + j * 7.5, ('#e59a76', '#d9825f', '#efb08c')[(i + j) % 3])
for i, (px, py) in enumerate(EAST): house(px, py, ('#e59a76', '#d9825f', '#efb08c')[i % 3])
for px, py in ((-36, 4), (-47, 18), (-40, -9)):
    box(px, py, .05, 3.4, 1.3, .7, BROWN, .3, .35); box(px, py, .7, 2.6, .8, .12, '#f3d9a8', 0, .35)
    cyl(px, py, .3, .07, 4.2, PLUM, 8)
    m = bpy.data.meshes.new('s'); m.from_pydata([(0, 0, .9), (0, 0, 4.2), (1.9, .9, .9)], [], [(0, 1, 2)]); o = bpy.data.objects.new('s', m); o.location = (px + .1, py, .1); scene.collection.objects.link(o); own(o, WHITE)

# ---------- light, camera, render
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 2.25; sun.data.angle = .05; sun.rotation_euler = (.75, .12, .75); sun.data.color = (1, .96, .88); scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.82, .92, 1, 1); bg.inputs[1].default_value = .58
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
cam.location = (10, -65, 51); cam.data.lens = 40; cam.data.clip_end = 500
cam.rotation_euler = (Vector((0, .2, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
r = scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, scale
r.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.use_denoising = True
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == kind
        scene.cycles.device = 'GPU'; break
    except TypeError: pass
scene.view_settings.view_transform = 'Standard'
r.filepath = out; r.image_settings.file_format = 'PNG'
bpy.context.view_layer.update()
spots = {}
for name, objs in groups.items():
    pts = [world_to_camera_view(scene, cam, o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box]
    xs, ys = [p.x * 100 for p in pts], [100 - p.y * 100 for p in pts]
    spots[name] = [round(v, 1) for v in (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))]
print('SPOTS', json.dumps(spots))
bpy.ops.render.render(write_still=True)
