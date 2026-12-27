"""Render the design sheets. Usage: python design_sheet.py <shot> <out.png> [samples] [scale %]
Shots: duo, noe, maman, visages
Runs with the `bpy` Python module, or `blender -b --python design_sheet.py -- <args>`."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import characters as C

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
shot, out = args[0], os.path.abspath(args[1])
samples = int(args[2]) if len(args) > 2 else 48
scale = int(args[3]) if len(args) > 3 else 100

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_percentage = scale
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True


def bg(color, strength):
    n = world.node_tree.nodes["Background"]
    n.inputs[0].default_value = C.rgb(color)
    n.inputs[1].default_value = strength


def area(loc, target, size, power, color):
    l = bpy.data.lights.new("area", "AREA")
    l.size, l.energy, l.color = size, power, C.rgb(color)[:3]
    o = bpy.data.objects.new("area", l)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=None, ortho=None):
    cam = bpy.data.cameras.new("cam")
    if ortho:
        cam.type, cam.ortho_scale = "ORTHO", ortho
    else:
        cam.lens = lens
    o = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o


def studio(color, width=16):
    m = C.mat("studio", color, 0.9)
    C.box("floor", (60, 60, 0.2), (0, 0, -0.1), m, bevel=0.001)
    C.box("wall", (60, 0.2, 40), (0, 5, 10), m, bevel=0.001)
    bg("#BFD0EA", 0.55)
    area((-4, -6, 6), (0, 0, 1.2), 4, 520, "#FFE6C8")
    area((6, -4, 3), (0, 0, 1.2), 4, 160, "#BBD2FF")
    area((3, 4, 5), (0, 0, 1.4), 2, 260, "#FFC58A")


if shot == "duo":
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1350
    m = C.mat("night", "#22335C", 0.95)
    C.box("floor", (60, 60, 0.2), (0, 0, -0.1), m, bevel=0.001)
    C.box("wall", (60, 0.2, 40), (0, 6, 10), m, bevel=0.001)
    bg("#5877B8", 0.6)
    area((-3.5, -5, 5), (0, 0, 1.4), 2.5, 760, "#FFD2A0")
    area((5, -3, 3), (0, 0, 1.4), 4, 260, "#86A8FF")
    area((2.5, 3.5, 4.5), (0, 0, 1.6), 1.5, 330, "#FF9A4A")
    n = C.noe((0.66, -0.1, 0), -0.3, "curieux", 9)
    n["head"].rotation_euler = (-0.1, 0.05, -0.2)
    n["arm_l"].rotation_euler = (-0.35, -0.15, 0)
    k = C.maman((-0.56, 0, 0), 0.28, "tendre", 3)
    k["head"].rotation_euler = (0.1, 0.05, 0.22)
    k["arm_r"].rotation_euler = (-0.25, 0.12, 0)
    # her lost memories float away
    g = C.mat("memory_on", "#FF7A12", 0.3, 2.2)
    for x, y, z, s in ((-1.15, 0.2, 2.75, 0.12), (-1.35, 0.5, 3.2, 0.1), (-0.95, 0.6, 3.45, 0.08), (-1.5, 0.9, 3.75, 0.06), (0.35, 0.9, 3.4, 0.07)):
        C.box("lost", (s, s, s), (x, y, z), g, bevel=0.02, rot=(x, y, z))
    camera((0, -9.2, 2.0), (0, 0, 1.68), lens=72)
elif shot in ("noe", "maman"):
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    studio("#DCD3C4" if shot == "noe" else "#CFD3D8")
    build = getattr(C, shot)
    for x, r in ((-2.3, 0), (-0.75, math.radians(38)), (0.8, math.radians(90)), (2.35, math.radians(180))):
        build((x, 0, 0), r)
    camera((0, -12, 3.4), (0, 0, 1.22 if shot == "noe" else 1.42), ortho=6.3)
elif shot == "visages":
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    studio("#DCD3C4")
    # heads only: bodies hang below each row's frame
    rows = (("noe", ("curieux", "colere", "surpris", "triste"), (9, 9, 9, 8), 1.24),
            ("maman", ("tendre", "fatigue", "triste", "absent"), (7, 5, 2, 0), 1.74))
    for j, (who, exprs, mems, neck) in enumerate(rows):
        for i, (e, q) in enumerate(zip(exprs, mems)):
            c = getattr(C, who)((0, 0, 0), 0, e, q)
            h = c["head"]
            h.parent = None
            h.location = (-2.4 + i * 1.6, 0, 2.15 - j * 1.75)
            h.rotation_euler = (0, 0, math.radians(26))
            for o in [c["root"], *c["root"].children_recursive]:
                bpy.data.objects.remove(o)
    for o in list(bpy.data.objects):
        if o.name.startswith("floor"):
            o.location.z = -3
    camera((0, -12, 1.9), (0, 0, 1.85), ortho=6.6)

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("OK", out)
