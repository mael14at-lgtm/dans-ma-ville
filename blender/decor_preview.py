"""Preview the sets with characters. Usage: python decor_preview.py <rue|cuisine|cuisine_fade|chambre> <out.png> [samples] [scale %]"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import characters as C
import sets as S

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
shot, out = args[0], os.path.abspath(args[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(args[2]) if len(args) > 2 else 48
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5
sc.cycles.sample_clamp_indirect = 4
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(args[3]) if len(args) > 3 else 100
world = sc.world = bpy.data.worlds.new("w")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]


def ambient(color, strength):
    bg.inputs[0].default_value, bg.inputs[1].default_value = C.rgb(color), strength


def aim(o, loc, target):
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def fill(loc, target, size, power, color):
    l = bpy.data.lights.new("fill", "AREA")
    l.size, l.energy, l.color = size, power, C.rgb(color)[:3]
    aim(bpy.data.objects.new("fill", l), loc, target)


def camera(loc, target, lens):
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    sc.camera = aim(bpy.data.objects.new("cam", c), loc, target)


if shot == "rue":
    S.rue()
    ambient("#6C8CD0", 0.9)
    p = S.passant((-0.55, -2.6, 0), 0.25, "neutre", 6)
    p["head"].rotation_euler = (0, 0, 0.15)
    p["arm_l"].rotation_euler = (-1.1, -0.2, 0)
    S.souvenir((0.15, -2.7, 3.4), 0.2, 40)
    S.souvenir((0.45, -2.5, 4.0), 0.13, 41)
    fill((-2, -8, 4), (-0.3, -3, 1.8), 2, 170, "#FFD2A0")
    camera((0.35, -11.5, 2.0), (0, 0, 3.35), 38)
elif shot.startswith("cuisine"):
    faded = shot.endswith("fade")
    S.cuisine(0.75 if faded else 0)
    ambient("#8FA6CF" if faded else "#E9E4E6", 0.5)
    k = C.maman((-0.75, -0.95, 0), 0.75, "absent" if faded else "tendre", 0 if faded else 6)
    k["head"].rotation_euler = (0.12, 0, 0.25)
    n = C.noe((0.8, -1.35, 0), -0.75, "triste" if faded else "curieux", 9)
    n["head"].rotation_euler = (-0.12, 0, -0.2)
    fill((0.5, -6, 3.6), (0, 0, 1.4), 2.5, 90, "#C8D6F0" if faded else "#FFF0DC")
    camera((0, -8.6, 2.35), (0, 0, 2.05), 42)
elif shot == "chambre":
    S.chambre()
    ambient("#7E9AD8", 0.95)
    n = C.noe((-0.85, 0.55, 0), 2.35, "surpris", 9)
    n["root"].rotation_euler = (0, 0, 1.0)
    n["head"].rotation_euler = (0.18, 0, 0.1)
    n["arm_l"].rotation_euler = (-1.0, 0, 0)
    S.lamp((-0.1, 1.55, 1.8), 75, "#FFD08A")
    fill((-0.5, -6, 3.6), (0, 0, 1.4), 2.5, 210, "#B4C6F2")
    camera((0, -8.6, 2.4), (0, 0, 1.95), 42)

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("OK", out)
