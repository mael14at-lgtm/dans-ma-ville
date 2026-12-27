"""Original block characters for the series « Dans ma ville » (Briwald).

noe(...) and maman(...) build a character and return its pivots, so a scene can
animate them: root, head, arm_l, arm_r, leg_l, leg_r.
Front of a character faces -Y, Z is up.
Signature of the world: a 3x3 grid of memory lights on each temple. A light
turns off for every memory lost (parameter `memories`, 0 to 9).
"""
import bpy
import math
import random
from mathutils import Vector

_mats = {}


def rgb(h):
    """sRGB hex to linear RGBA."""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, color, rough=0.6, glow=0.0):
    key = (name, color, rough, glow)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(color)
    b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = rgb(color)
        b.inputs["Emission Strength"].default_value = glow
        if name.startswith("memory"):
            # pure emission keeps the orange saturated under bright light
            b.inputs["Base Color"].default_value = (0.02, 0.01, 0.0, 1)
    _mats[key] = m
    return m


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.parent = parent
    return o


def box(name, size, loc, material, parent=None, bevel=0.05, top=1.0, rot=(0, 0, 0)):
    """Rounded block centred on loc. top < 1 narrows the upper face."""
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x * top, -y * top, z), (x * top, -y * top, z), (x * top, y * top, z), (-x * top, y * top, z)]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    b = o.modifiers.new("bevel", "BEVEL")
    b.width = min(bevel, min(size) * 0.48)
    b.segments = 4
    b.harden_normals = True
    return o


def stroke(name, pts, width, material, parent):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = width
    cu.use_fill_caps = True
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_endpoint_u = True
    s.order_u = 3
    cu.materials.append(material)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


# brow: tilt (+ = worried), lift; lid: 0 open to 1 closed; mouth: + smile, - sad; open: mouth opening
FACES = {
    "neutre": dict(brow=0.0, lift=0.0, lid=0.0, mouth=0.15, open=0),
    "curieux": dict(brow=0.1, lift=0.05, lid=0.0, mouth=0.35, open=0),
    "colere": dict(brow=-0.42, lift=-0.04, lid=0.2, mouth=-0.7, open=0),
    "triste": dict(brow=0.42, lift=0.02, lid=0.25, mouth=-0.6, open=0),
    "surpris": dict(brow=0.15, lift=0.1, lid=0.0, mouth=0, open=1),
    "tendre": dict(brow=0.18, lift=0.02, lid=0.3, mouth=0.8, open=0),
    "fatigue": dict(brow=0.25, lift=0.0, lid=0.5, mouth=0.1, open=0),
    "absent": dict(brow=0.05, lift=0.05, lid=0.15, mouth=0.3, open=0),
}


def face(head, w, d, h, skin, iris, brow_mat, expr, memories, lashes=False, tired=False):
    """Build one face, or several to switch between when expr is a tuple."""
    if isinstance(expr, tuple):
        for i, x in enumerate(expr):
            g = empty("face", (0, 0, 0), head)
            g["expr"] = x
            face(g, w, d, h, skin, iris, brow_mat, x, memories, lashes, tired)
        show_face(head, expr[0])
        return
    e = FACES[expr]
    dark = mat("dark", "#2A1B1A", 0.4)
    y = -d / 2
    ez = h * 0.47
    for s in (-1, 1):
        ex = s * w * 0.23
        box("eye", (0.23, 0.05, 0.25), (ex, y - 0.005, ez), mat("eye", "#FBF6EC", 0.25), head, 0.07)
        box("iris", (0.135, 0.03, 0.155), (ex - s * 0.015, y - 0.03, ez - 0.008), mat("iris", iris, 0.2), head, 0.05)
        box("pupil", (0.07, 0.02, 0.085), (ex - s * 0.015, y - 0.045, ez - 0.008), dark, head, 0.03)
        box("glint", (0.035, 0.012, 0.035), (ex - s * 0.015 + 0.028, y - 0.057, ez + 0.034), mat("glint", "#FFFFFF", 0.2, 1.5), head, 0.012)
        if e["lid"]:
            lh = 0.27 * e["lid"]
            box("lid", (0.25, 0.085, lh), (ex, y - 0.022, ez + 0.137 - lh / 2), skin, head, 0.03)
        blink = box("blink", (0.25, 0.09, 0.27), (ex, y - 0.024, ez + 0.002), skin, head, 0.05)
        blink.hide_render = True
        bl = box("blink", (0.22, 0.02, 0.022), (ex, y - 0.07, ez - 0.05), dark, head, 0.008)
        bl.hide_render = True
        if lashes:
            lz = ez + 0.137 - 0.27 * e["lid"]
            box("lash", (0.25, 0.05, 0.025), (ex, y - 0.055, lz), dark, head, 0.01)
        if tired:
            box("ring", (0.2, 0.012, 0.022), (ex, y - 0.004, ez - 0.17), mat("ring", "#A8705F", 0.8), head, 0.008)
        box("brow", (0.23, 0.05, 0.05), (ex, y - 0.03, ez + 0.225 + e["lift"]), brow_mat, head, 0.02,
            rot=(0, s * e["brow"], 0))
        box("cheek", (0.13, 0.012, 0.07), (s * w * 0.31, y - 0.003, h * 0.26), mat("cheek", "#DE8064", 0.8), head, 0.03)
        box("ear", (0.09, 0.17, 0.2), (s * (w / 2 + 0.025), 0.02, h * 0.42), skin, head, 0.04)
        # memory lights, on the temple just in front of the ear
        x = s * (w / 2 + 0.002)
        box("plate", (0.03, 0.27, 0.27), (x, -d * 0.27, h * 0.66), dark, head, 0.03)
        for i in range(9):
            on = i < memories
            m = mat("memory_on", "#FF6200", 0.3, 1.25) if on else mat("memory_off", "#4A4550", 0.5)
            o = box("memory", (0.035, 0.06, 0.06), (x + s * 0.012, -d * 0.27 + (i % 3 - 1) * 0.08, h * 0.66 + (1 - i // 3) * 0.08),
                    m, head, 0.012)
            o["i"] = i
    box("nose", (0.09, 0.07, 0.08), (0, y - 0.025, h * 0.335), skin, head, 0.03)
    mz = h * 0.19
    if e["open"]:
        box("mouth", (0.12, 0.03, 0.13), (0, y - 0.005, mz), dark, head, 0.05)
    else:
        c = e["mouth"] * 0.055
        stroke("mouth", [(-0.12, y - 0.01, mz + c * 0.6), (-0.05, y - 0.014, mz - c * 0.6),
                         (0.05, y - 0.014, mz - c * 0.6), (0.12, y - 0.01, mz + c * 0.6)], 0.014, dark, head)


def show_face(head, expr, blink=False):
    """Show one of the prepared faces, eyes closed if blink."""
    for g in head.children:
        if "expr" in g:
            for o in g.children:
                o.hide_render = g["expr"] != expr or (o.name.startswith("blink") and not blink)


def set_memories(head, n):
    on, off = mat("memory_on", "#FF6200", 0.3, 1.25), mat("memory_off", "#4A4550", 0.5)
    for o in head.children_recursive:
        if "i" in o:
            o.data.materials[0] = on if o["i"] < n else off


def arm(name, root, side, x, z, length, sleeve, skin, thick, cuff=None):
    p = empty(name, (side * x, 0, z), root)
    box("sleeve", (thick, thick * 1.05, length), (0, 0, -length / 2 + 0.05), sleeve, p, 0.07, top=0.88)
    if cuff:
        box("cuff", (thick * 1.1, thick * 1.15, 0.07), (0, 0, -length + 0.08), cuff, p, 0.03)
    box("hand", (thick * 0.85, thick * 0.95, 0.16), (0, 0, -length - 0.02), skin, p, 0.06)
    box("thumb", (0.06, 0.07, 0.09), (-side * thick * 0.25, -thick * 0.48, -length + 0.01), skin, p, 0.025)
    p.rotation_euler = (0, -side * 0.1, 0)
    return p


def noe(loc=(0, 0, 0), rot=0.0, expr="curieux", memories=9):
    skin = mat("skin", "#C98A5E", 0.55)
    hair = mat("noe_hair", "#33211C", 0.75)
    hood = mat("noe_hood", "#E9A820", 0.8)
    hood2 = mat("noe_hood_dark", "#BF7F12", 0.85)
    short = mat("noe_short", "#27405E", 0.85)
    sock = mat("sock", "#F1E6D2", 0.9)
    shoe = mat("shoe", "#B8402F", 0.6)
    sole = mat("sole", "#F4EEE2", 0.7)
    root = empty("noe", loc)
    root.rotation_euler = (0, 0, rot)

    legs = {}
    for s, n in ((-1, "leg_r"), (1, "leg_l")):
        p = legs[n] = empty("noe_" + n, (s * 0.165, 0, 0.62), root)
        box("short", (0.3, 0.38, 0.27), (0, 0, -0.1), short, p, 0.05, top=0.94)
        box("shin", (0.19, 0.2, 0.3), (0, 0, -0.33), skin, p, 0.05)
        # one sock up, one sock down
        sh = 0.2 if s > 0 else 0.09
        box("sock", (0.215, 0.225, sh), (0, 0, -0.47 + sh / 2), sock, p, 0.03)
        box("shoe", (0.25, 0.38, 0.17), (0, -0.05, -0.51), shoe, p, 0.07, top=0.9)
        box("sole", (0.27, 0.4, 0.05), (0, -0.05, -0.595), sole, p, 0.02)

    box("hoodie", (0.7, 0.48, 0.66), (0, 0, 0.93), hood, root, 0.1, top=0.8)
    box("hem", (0.72, 0.5, 0.09), (0, 0, 0.63), hood2, root, 0.04)
    box("pocket", (0.4, 0.06, 0.2), (0, -0.235, 0.77), hood2, root, 0.04, top=0.8)
    box("hood", (0.66, 0.3, 0.24), (0, 0.2, 1.25), hood2, root, 0.1)
    for s in (-1, 1):
        box("cord", (0.03, 0.03, 0.17), (s * 0.08, -0.225, 1.08), sole, root, 0.012, rot=(-0.12, 0, 0))
    # small torch hanging from the pocket: he repairs lamps
    box("torch", (0.075, 0.075, 0.2), (0.3, -0.26, 0.7), mat("torch", "#8A97A6", 0.3), root, 0.025)
    box("torch_head", (0.11, 0.11, 0.07), (0.3, -0.26, 0.585), mat("torch_glow", "#FFD98A", 0.3, 2.5), root, 0.025)

    arms = {n: arm("noe_" + n, root, s, 0.39, 1.17, 0.5, hood, skin, 0.21, hood2)
            for s, n in ((-1, "arm_r"), (1, "arm_l"))}

    head = empty("noe_head", (0, 0, 1.24), root)
    w, d, h = 1.0, 0.88, 0.9
    box("head", (w, d, h), (0, 0, h / 2), skin, head, 0.17, top=0.97)
    face(head, w, d, h, skin, "#2F86C9", hair, expr, memories)
    # messy hair made of irregular blocks
    r = random.Random(4)
    box("hair_cap", (w * 1.03, d * 0.99, 0.24), (0, 0.04, h - 0.01), hair, head, 0.1)
    box("hair_back", (w * 1.0, 0.2, 0.55), (0, d / 2 - 0.03, h * 0.68), hair, head, 0.08)
    for ix in range(5):
        for iy in range(4):
            s = r.uniform(0.2, 0.29)
            box("curl", (s, s, s), (-0.41 + ix * 0.205, -0.34 + iy * 0.25, h + 0.14 + r.uniform(-0.03, 0.08)), hair, head, 0.07,
                rot=[r.uniform(-0.5, 0.5) for _ in range(3)])
    for i in range(8):
        box("curl_back", (0.27, 0.16, 0.25), (-0.36 + (i % 4) * 0.24, d / 2 + 0.05, h * (0.9 if i < 4 else 0.62)), hair, head, 0.07,
            rot=[r.uniform(-0.3, 0.3) for _ in range(3)])
    for i, x in enumerate((-0.36, -0.15, 0.07, 0.29)):
        s = (0.2, 0.25, 0.21, 0.24)[i]
        box("fringe", (s, 0.16, s), (x, -d / 2 - 0.01, h * 1.02 - (i % 2) * 0.03), hair, head, 0.06, rot=(0.1, (-0.25, 0.2, -0.15, 0.3)[i], 0))
    return dict(root=root, head=head, **arms, **legs)


def maman(loc=(0, 0, 0), rot=0.0, expr="tendre", memories=3):
    skin = mat("skin", "#C98A5E", 0.55)
    hair = mat("mum_hair", "#4A2B22", 0.7)
    grey = mat("mum_grey", "#A79A92", 0.7)
    knit = mat("mum_knit", "#A9566A", 0.9)
    knit2 = mat("mum_knit_dark", "#834054", 0.9)
    dress = mat("mum_dress", "#3C5468", 0.85)
    apron = mat("mum_apron", "#EADFC9", 0.9)
    patch = mat("noe_hood", "#E9A820", 0.8)
    thread = mat("thread", "#FFF3D6", 0.8)
    shoe = mat("mum_shoe", "#4B3A3A", 0.7)
    root = empty("maman", loc)
    root.rotation_euler = (0, 0, rot)

    legs = {}
    for s, n in ((-1, "leg_r"), (1, "leg_l")):
        p = legs[n] = empty("maman_" + n, (s * 0.14, 0, 0.6), root)
        box("shin", (0.16, 0.17, 0.5), (0, 0, -0.3), skin, p, 0.05)
        box("shoe", (0.22, 0.36, 0.13), (0, -0.06, -0.535), shoe, p, 0.05, top=0.9)

    box("skirt", (0.8, 0.6, 0.78), (0, 0, 0.75), dress, root, 0.09, top=0.72)
    box("apron", (0.5, 0.05, 0.6), (0, -0.275, 0.78), apron, root, 0.03, top=0.8, rot=(-0.105, 0, 0))
    box("apron_pocket", (0.3, 0.05, 0.19), (0, -0.315, 0.76), mat("apron_dark", "#D3C3A4", 0.9), root, 0.03, rot=(-0.105, 0, 0))
    # the notebook of lies sticks out of the pocket
    box("notebook", (0.17, 0.035, 0.2), (0.04, -0.295, 0.88), mat("notebook", "#2E7D6B", 0.6), root, 0.015, rot=(-0.105, 0.12, 0))
    box("torso", (0.62, 0.44, 0.66), (0, 0, 1.4), knit, root, 0.1, top=0.88)
    box("blouse", (0.22, 0.05, 0.6), (0, -0.2, 1.41), apron, root, 0.03, rot=(-0.04, 0, 0))
    box("belt", (0.6, 0.46, 0.07), (0, 0, 1.11), apron, root, 0.03)
    for i in range(3):
        box("button", (0.045, 0.03, 0.045), (0.145, -0.222, 1.27 + i * 0.14), thread, root, 0.015)

    arms = {n: arm("maman_" + n, root, s, 0.37, 1.65, 0.66, knit, skin, 0.19, knit2)
            for s, n in ((-1, "arm_r"), (1, "arm_l"))}
    # elbow patch cut from the same cloth as Noé's hoodie
    a = arms["arm_l"]
    box("patch", (0.15, 0.03, 0.16), (0, -0.095, -0.3), patch, a, 0.02, rot=(0, 0.12, 0))
    for sx in (-1, 1):
        for sz in (-1, 0, 1):
            box("stitch", (0.035, 0.012, 0.012), (sx * 0.075, -0.112, -0.3 + sz * 0.05), thread, a, 0.004)

    head = empty("maman_head", (0, 0, 1.74), root)
    w, d, h = 0.9, 0.82, 0.88
    box("neck", (0.22, 0.22, 0.14), (0, 0, -0.01), skin, head, 0.05)
    box("head", (w, d, h), (0, 0, h / 2 + 0.02), skin, head, 0.17, top=0.97)
    face(head, w, d, h, skin, "#6B4326", hair, expr, memories, lashes=True, tired=True)
    box("hair_cap", (w * 1.05, d * 1.0, 0.26), (0, 0.05, h + 0.01), hair, head, 0.12)
    box("hair_back", (w * 1.03, 0.24, 0.74), (0, d / 2 - 0.02, h * 0.6), hair, head, 0.1)
    # side-swept fringe, one grey lock, loose strands
    for x, z, sx, sz, a in ((-0.32, 0.9, 0.24, 0.27, 0.3), (-0.12, 0.96, 0.24, 0.2, 0.22), (0.31, 0.93, 0.26, 0.24, -0.3)):
        box("fringe", (sx, 0.12, sz), (x, -d / 2 + 0.01, h * z), hair, head, 0.05, rot=(0.08, a, 0))
    box("lock", (0.15, 0.11, 0.2), (0.09, -d / 2 + 0.005, h * 0.97), grey, head, 0.045, rot=(0.08, 0.1, 0))
    box("strand", (0.07, 0.08, 0.34), (w / 2 + 0.015, 0.14, h * 0.32), hair, head, 0.03, rot=(0, 0.08, 0))
    box("strand", (0.07, 0.08, 0.26), (-w / 2 - 0.015, 0.14, h * 0.34), hair, head, 0.03, rot=(0, -0.08, 0))
    # block bun held by a pencil: she writes everything down
    box("bun", (0.42, 0.38, 0.34), (0, 0.16, h + 0.27), hair, head, 0.12, rot=(0.1, 0.15, 0.3))
    box("bun_small", (0.24, 0.24, 0.2), (0.07, 0.12, h + 0.45), hair, head, 0.08, rot=(0.2, 0.3, 0.6))
    box("pencil", (0.62, 0.045, 0.045), (0.02, 0.1, h + 0.29), patch, head, 0.012, rot=(0, -0.35, 0.2))
    return dict(root=root, head=head, **arms, **legs)
