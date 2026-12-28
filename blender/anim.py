"""Render episode 1.
python anim.py --out DIR [--chunk i --chunks n] [--step 2] [--samples 24] [--scale 100] [--stills] [--dry]
--stills renders three frames per shot, --dry builds and poses without rendering."""
import argparse
import math
import os
import random
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import characters as C
import sets as S
import timing as T

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="out")
ap.add_argument("--chunk", type=int, default=0)
ap.add_argument("--chunks", type=int, default=1)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--stills", action="store_true")
ap.add_argument("--dry", action="store_true")
ap.add_argument("--only", default="")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
sc = None


# ---------- helpers ----------
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return ease((t - t0) / (t1 - t0))


def mix(p, q, k):
    return tuple(u + (v - u) * k for u, v in zip(p, q))


def aim(o, loc, target):
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def add(name, data):
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    return o


def reset():
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C._mats.clear()
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, a.scale
    r.fps = T.FPS
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces = a.samples, True, 4
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
    c.sample_clamp_indirect = 4
    c.caustics_reflective = c.caustics_refractive = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True


def ambient(color, strength):
    n = sc.world.node_tree.nodes["Background"]
    n.inputs[0].default_value, n.inputs[1].default_value = C.rgb(color), strength


def fill(loc, target, size, power, color):
    l = bpy.data.lights.new("fill", "AREA")
    l.size, l.energy, l.color = size, power, C.rgb(color)[:3]
    aim(add("fill", l), loc, target)


class Cam:
    """Camera moving from one framing to another, with a light handheld sway."""

    def __init__(self, a0, t0, a1=None, t1=None, lens=42, fstop=2.0):
        c = bpy.data.cameras.new("cam")
        c.lens = lens
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        self.o = sc.camera = add("cam", c)
        self.k = (a0, t0, a1 or a0, t1 or t0)

    def at(self, t, k):
        p, q = mix(self.k[0], self.k[2], k), mix(self.k[1], self.k[3], k)
        p = (p[0] + 0.012 * math.sin(t * 1.3), p[1], p[2] + 0.010 * math.sin(t * 1.7 + 1))
        aim(self.o, p, q)
        self.o.data.dof.focus_distance = (Vector(q) - Vector(p)).length


def rest(ch, t, seed=0.0):
    """Breathing: keeps a character alive while nothing else moves."""
    ch["root"].scale = (1, 1, 1 + 0.008 * math.sin(t * 2.4 + seed))
    ch["head"].rotation_euler.y = 0.02 * math.sin(t * 1.1 + seed)


def blinking(t, seed=0.0):
    return (t + seed) % 2.7 < 0.13


def talking(t, spans):
    """Mouth open? spans are clip ids; the mouth beats while they play."""
    for n in spans:
        s, e = T.AT[n]
        if s <= t <= e - 0.08:
            return math.sin((t - s) * 21) > -0.15
    return False


def face(ch, expr, t, seed=0.0, speak=()):
    C.show_face(ch["head"], "surpris" if talking(t, speak) else expr, blinking(t, seed))


def walk(ch, t, amount, speed=11):
    s = math.sin(t * speed) * amount
    ch["leg_l"].rotation_euler.x, ch["leg_r"].rotation_euler.x = s, -s
    ch["arm_l"].rotation_euler.x, ch["arm_r"].rotation_euler.x = -s * 0.9, s * 0.9
    ch["root"].location.z = abs(math.cos(t * speed)) * 0.07 * amount


def leave(cube, t, t0, start, drift=(0.25, 0, 1.3), life=2.2):
    """A memory cube pops out at t0, floats away and goes out."""
    u = t - t0
    cube.hide_render = u < 0 or u > life
    if 0 <= u <= life:
        k = u / life
        g = ramp(u, 0, 0.25) * (1 - ramp(k, 0.75, 1))
        cube.scale = (max(g, 0.01),) * 3
        cube.location = (start[0] + drift[0] * k + 0.05 * math.sin(u * 4), start[1] + drift[1] * k, start[2] + drift[2] * (k ** 0.8))
        cube.rotation_euler = (u * 1.5, u * 1.1, u * 0.8)


def cuisine_light(fade=0.0):
    ambient("#8FA6CF" if fade > 0.5 else "#E9E4E6", 0.5)
    fill((0.5, -6, 3.6), (0, 0, 1.4), 2.5, 110, "#C8D6F0" if fade > 0.5 else "#FFF0DC")


def chambre_light():
    ambient("#7E9AD8", 0.85)
    S.lamp((-0.1, 1.55, 1.8), 75, "#FFD08A")
    fill((-0.5, -6, 3.6), (0, 0, 1.4), 2.5, 190, "#B4C6F2")


HAPPY = ("tendre", "surpris")


# ---------- shots: each returns update(t, k), t = film time, k = 0..1 in the shot ----------
def menteur():
    S.rue()
    ambient("#6C8CD0", 0.9)
    p = S.passant((0, -2.6, 0), 0.35, ("neutre", "surpris", "triste"), 6)
    fill((-2, -7, 4), (0, -2.6, 2.3), 2, 190, "#FFD2A0")
    c = S.souvenir((0, 0, 0), 0.2, 3)
    cam = Cam((0.5, -7.2, 2.5), (0.1, -2.6, 2.45), (0.35, -6.2, 2.6), (0.05, -2.6, 2.65))
    pop = T.AT["c1"][0] + 1.35

    def up(t, k):
        rest(p, t)
        face(p, "neutre" if t < pop + 0.5 else "triste", t, 1, ("c1",) if t < pop else ())
        p["arm_l"].rotation_euler.x = -0.9 + 0.25 * math.sin(t * 6) * (t < pop)
        p["head"].rotation_euler.z = -0.7 * ramp(t, pop - 0.35, pop)
        C.set_memories(p["head"], 6 if t < pop else 5)
        leave(c, t, pop, (0.62, -2.95, 2.55), (0.2, -0.3, 1.0), 1.9)
        cam.at(t, ease(k))
    return up


def ciel():
    d = S.rue()
    ambient("#6C8CD0", 0.9)
    big = S.souvenir((0, 0, 0), 1.5, 9)
    cam = Cam((0, -9, 2.2), (0, 6, 4.2), (0, -7.5, 3.6), (0, 8, 8.4), 34, 8)
    base = [(o, o.location.copy()) for o in d["souvenirs"]]
    t0 = T.AT["c3"][0] + 0.2

    def up(t, k):
        for i, (o, p) in enumerate(base):
            o.location = (p.x + 0.2 * math.sin(t + i), p.y, p.z - 2 + (t - 3) * (0.45 + 0.05 * (i % 5)))
            o.rotation_euler = (t * 0.6 + i, t * 0.4, i)
        u = max(0, t - t0)
        big.hide_render = u <= 0
        big.location = (0.3, 11, 3.5 + u * 2.3)
        big.rotation_euler = (0.4 + u * 0.5, 0.3 + u * 0.35, 0.2)
        cam.at(t, ease(k))
    return up


def mere():
    S.cuisine(0)
    cuisine_light()
    m = C.maman((0, -0.95, 0), 0.1, HAPPY, 7)
    cam = Cam((0.2, -7.6, 2.3), (0, 0, 2.0), (0.05, -4.6, 2.45), (0, -0.9, 2.2))

    def up(t, k):
        rest(m, t)
        m["head"].rotation_euler.z = 0.25 - 0.25 * ramp(t, T.AT["c4"][0] + 1.6, T.AT["c4"][0] + 2.4)
        m["arm_l"].rotation_euler.x = m["arm_r"].rotation_euler.x = -0.55
        face(m, "tendre", t, 0.5)
        cam.at(t, ease(k))
    return up


def cles():
    p = S.cuisine(0.1)
    cuisine_light()
    m = C.maman((-1.0, -0.3, 0), 0.5, ("absent", "triste"), 6)
    S.lamp((-1.5, -1.2, 3.2), 50, "#FFE0B8")
    cam = Cam((1.0, -3.6, 2.6), (-1.6, 0, 2.35), (0.7, -3.3, 2.6), (-1.7, 0, 2.4))
    s = T.AT["c5"][0]

    def up(t, k):
        rest(m, t)
        m["head"].rotation_euler.z = 0.75 * math.sin((t - s) * 2.6)
        m["arm_r"].rotation_euler = (-0.5, 0.35, 0)
        m["arm_l"].rotation_euler = (-0.5, -0.35, 0)
        p["cles"].rotation_euler.x = 0.18 * math.sin(t * 7)
        C.set_memories(m["head"], 6 if t < s + 1.1 else 5)
        face(m, "absent", t, 1)
        cam.at(t, ease(k))
    return up


def radio():
    p = S.cuisine(0.2)
    cuisine_light()
    p["lampe"].hide_render = True
    p["radio"].rotation_euler.z = 0.15
    S.lamp((-0.6, 0.6, 2.9), 45, "#FFE0B8")
    notes = [S.souvenir((0, 0, 0), 0.1, i) for i in range(3)]
    cam = Cam((-0.6, -0.55, 1.95), (-1.1, 1.9, 1.5), (-0.75, -0.2, 1.8), (-1.12, 1.9, 1.45))
    s = T.AT["c6"][0]

    def up(t, k):
        p["radio"].scale = (1, 1, 1 + 0.05 * abs(math.sin(t * 8)) * (1 - ramp(k, 0.55, 0.75)))
        for i, n in enumerate(notes):
            leave(n, t, s + 0.1 + i * 0.3, (-1.25 + i * 0.12, 1.75, 1.6), (0.15 * (i - 1), -0.1, 0.65), 1.1)
        cam.at(t, ease(k))
    return up


def gateau():
    p = S.cuisine(0.3)
    cuisine_light()
    for o in p["gateau"].children:
        o.hide_render = False
    for n in ("assiette_noe", "assiette_maman", "chaise_noe", "chaise_maman"):
        for o in p[n].children:
            o.hide_render = True
    b = C.noe((0, 1.0, 0.1), 0, ("triste", "curieux"), 9)
    S.lamp((0.4, -1.2, 2.4), 40, "#FFE0B8")
    cam = Cam((0.1, -3.6, 2.3), (0, 0.6, 1.6), (0.05, -3.0, 2.2), (0, 0.6, 1.6))

    def up(t, k):
        rest(b, t)
        b["head"].rotation_euler.x = 0.12 + 0.12 * ramp(k, 0.3, 0.8)
        face(b, "triste", t, 2)
        cam.at(t, ease(k))
    return up


def colere():
    S.cuisine(0.3)
    cuisine_light()
    b = C.noe((0.35, -0.95, 0), -0.35, ("colere", "surpris"), 9)
    cam = Cam((-0.5, -5.2, 1.75), (0.3, -0.95, 1.6), (-0.3, -3.6, 1.7), (0.3, -0.95, 1.75))
    s = T.AT["c8"][0] + 2.45

    def up(t, k):
        rest(b, t)
        n = ramp(t, s - 0.25, s)
        b["arm_l"].rotation_euler.x = b["arm_r"].rotation_euler.x = -0.15 - 0.5 * n
        b["root"].rotation_euler.x = 0.09 * n
        b["head"].rotation_euler.x = -0.12 * n + 0.05 * math.sin(t * 17) * n
        C.show_face(b["head"], "surpris" if s < t < s + 1.1 and math.sin((t - s) * 21) > -0.15 else "colere")
        cam.at(t, ease(k))
    return up


def yeux():
    S.cuisine(0.35)
    cuisine_light()
    m = C.maman((-0.1, -0.9, 0), 0.35, ("tendre", "surpris", "absent"), 5)
    blue = C.box("souvenir_bleu", (0.17,) * 3, (0, 0, 0), C.mat("memory_blue", "#1E86FF", 0.3, 1.6), bevel=0.03)
    cam = Cam((0.6, -4.1, 2.5), (0, -0.9, 2.2), (0.75, -3.3, 2.6), (0.05, -0.9, 2.35))
    s, u = T.AT["c9"][0] + 0.9, T.AT["c10"][0] + 0.35

    def up(t, k):
        rest(m, t)
        lip = s < t < s + 1.1 and math.sin((t - s) * 21) > -0.15
        C.show_face(m["head"], "surpris" if lip else "tendre" if t < u else "absent", blinking(t, 1.2))
        m["head"].rotation_euler.z = -0.95 * ramp(t, u - 0.5, u)
        C.set_memories(m["head"], 5 if t < u else 4)
        leave(blue, t, u, (0.42, -1.25, 2.4), (0.12, -0.2, 0.42), 2.4)
        cam.at(t, ease(k))
    return up


def fouille():
    p = S.chambre()
    chambre_light()
    b = C.noe((-0.95, -0.6, 0), 2.6, ("curieux", "surpris"), 9)
    home = p["tiroir"].location.copy()
    cam = Cam((0.2, -7.2, 2.5), (-0.2, 0, 1.8), (0.9, -3.6, 2.3), (-0.4, 0.9, 1.3))
    s = T.AT["c11"][0]

    def up(t, k):
        w = ramp(t, s, s + 1.2)
        b["root"].location = (-0.95 + 0.12 * w, -1.5 + 2.0 * w, 0)
        walk(b, t, 0.5 * (1 - ramp(t, s + 1.0, s + 1.3)))
        o = ramp(t, s + 1.7, s + 2.2)
        p["tiroir"].location.y = home.y + 0.42 * (1 - o)
        b["root"].rotation_euler.z = 2.6 - 1.3 * ramp(t, s + 0.9, s + 1.4)
        b["arm_r"].rotation_euler.x = -1.15 * ramp(t, s + 1.3, s + 1.7)
        b["head"].rotation_euler.x = 0.2 * o
        face(b, "curieux" if t < s + 2.3 else "surpris", t, 0)
        cam.at(t, ease(k))
    return up


def carnet():
    p = S.chambre()
    chambre_light()
    cu = bpy.data.curves.new("titre", "FONT")
    cu.body = "Mes\nmensonges"
    cu.size, cu.align_x, cu.align_y, cu.extrude = 0.035, "CENTER", "CENTER", 0.001
    cu.materials.append(C.mat("encre", "#2A1B1A", 0.8))
    tx = add("titre", cu)
    tx.parent = p["carnet"]
    tx.location = (0, 0.035, 0.099)
    S.lamp((-0.7, 0.4, 2.1), 14, "#FFD98A")
    g = [S.souvenir((0, 0, 0), 0.05, i) for i in range(4)]
    cam = Cam((-0.2, 0.35, 2.15), (-0.2, 1.42, 0.8), (-0.2, 0.75, 1.55), (-0.2, 1.42, 0.8), 42, 4)
    s = T.AT["c12"][0]

    def up(t, k):
        p["carnet"].rotation_euler.z = 0.12 - 0.1 * ease(k)
        for i, o in enumerate(g):
            leave(o, t, s + 0.3 + i * 0.55, (-0.35 + i * 0.1, 1.4, 0.88), (0.05, -0.05, 0.4), 1.6)
        cam.at(t, ease(k))
    return up


def assiette():
    p = S.cuisine(0)
    cuisine_light()
    for n in ("chaise_noe", "chaise_maman"):
        for o in p[n].children:
            o.hide_render = True
    m = C.maman((-0.72, 1.0, 0), 0.3, HAPPY, 9)
    b = C.noe((0.72, 0.98, 0.12), -0.35, ("curieux",), 9)
    full = p["assiette_noe"]
    cam = Cam((0, -4.4, 2.6), (0, 0.6, 1.65), (0, -3.9, 2.6), (0, 0.6, 1.6))
    s = T.AT["c13"][0]

    def up(t, k):
        rest(m, t)
        rest(b, t, 2)
        g = ramp(t, s + 0.5, s + 1.4)
        full.location = (-0.5 + 1.05 * g, 0.05, 1.05)
        p["assiette_maman"].location = (-0.55, 0.35, 1.05)
        m["arm_l"].rotation_euler = (-1.25, -0.55 * g, 0)
        m["head"].rotation_euler.z = 0.35
        b["head"].rotation_euler.x = 0.18
        face(m, "tendre", t, 0.4, ("c13",))
        face(b, "curieux", t, 1.6)
        cam.at(t, ease(k))
    return up


def fatigue():
    S.cuisine(0.1)
    cuisine_light()
    m = C.maman((0, -0.7, 0), 0.15, ("fatigue", "surpris"), 8)
    cam = Cam((0.2, -4.4, 2.4), (0, -0.7, 2.0), (0.1, -4.0, 2.4), (0, -0.7, 2.0))
    s = T.AT["c14"][0]

    def up(t, k):
        d = ramp(t, s + 0.25, s + 1.15)
        w = ramp(t, s + 1.2, s + 1.35)
        n = d * (1 - w)
        m["root"].rotation_euler = (0.05 * n, 0.13 * n, 0.15)
        m["head"].rotation_euler = (0.42 * n, 0.22 * n, 0)
        C.show_face(m["head"], "fatigue" if w < 0.5 else "surpris", 0.35 < n)
        cam.at(t, ease(k))
    return up


def lit():
    S.chambre()
    chambre_light()
    b = C.noe((0.70, 0.12, 1.36), 0, ("tendre", "curieux"), 9)
    m = C.maman((1.88, -0.36, 1.36), 0, ("tendre", "surpris"), 8)
    for ch, z in ((b, -0.03), (m, 0.03)):
        ch["root"].rotation_euler = (math.radians(-90), 0, z)
        ch["arm_l"].rotation_euler.x = ch["arm_r"].rotation_euler.x = 0
    r = random.Random(8)
    cs = ("#E9A820", "#3C5468", "#A9566A", "#EADFC9", "#4F8073", "#46506A")
    q = C.empty("couette", (0, 0, 0))
    for i in range(5):
        for j in range(6):
            S.B((0.41, 0.41, 1.07), (1.3 - 0.8 + i * 0.4, 0.95 - j * 0.4, 0.8), r.choice(cs), parent=q, bevel=0.09)
    fill((0.4, -1.5, 4.0), (1.3, 1.4, 1.3), 1.5, 70, "#FFDDB0")
    cam = Cam((1.29, 0.45, 4.25), (1.29, 1.3, 1.2), (1.29, 0.65, 4.1), (1.29, 1.4, 1.2), 25)

    def up(t, k):
        q.scale = (1, 1, 1 + 0.012 * math.sin(t * 2.2))
        m["head"].rotation_euler.z = 0.2 * ease(k)
        b["head"].rotation_euler.z = -0.15 * ease(k)
        C.show_face(b["head"], "tendre", True)
        face(m, "tendre", t, 0.6, ("c15",))
        cam.at(t, ease(k))
    return up


def manteau():
    p = S.cuisine(0.45)
    ambient("#A9B6D6", 0.4)
    S.lamp((-0.9, -0.6, 3.1), 70, "#FFE0B8")
    # his suitcase never left either
    S.B((0.4, 0.85, 0.6), (-2.2, 0.55, 0), "#7A4A2C", bevel=0.07)
    S.B((0.42, 0.07, 0.62), (-2.19, 0.35, 0), "#4B2C1A", bevel=0.02)
    S.B((0.42, 0.07, 0.62), (-2.19, 0.78, 0), "#4B2C1A", bevel=0.02)
    for o in p["chaise_maman"].children:
        o.hide_render = True
    cam = Cam((0.9, -1.4, 2.2), (-2.3, 0.5, 1.7), (0.3, -0.9, 2.2), (-2.3, 0.52, 1.75), 40)

    def up(t, k):
        p["manteau"].rotation_euler.x = 0.015 * math.sin(t * 1.5)
        cam.at(t, ease(k))
    return up


def compris():
    S.chambre()
    chambre_light()
    b = C.noe((-0.35, -0.5, 0), 0.12, ("triste", "surpris"), 9)
    n = C.empty("carnet_main", (0, -0.5, 1.02), b["root"])
    n.rotation_euler = (0.9, 0, 0)
    C.box("page", (0.4, 0.3, 0.05), (0, 0, 0), C.mat("page", "#F6F1E4", 0.9), n, 0.01)
    C.box("cover", (0.44, 0.34, 0.03), (0, 0, -0.035), C.mat("notebook", "#2E7D6B", 0.6), n, 0.012)
    fill((-1.6, -4, 2.8), (-0.35, -0.5, 1.8), 1.5, 70, "#FFD9A8")
    cam = Cam((-0.3, -4.6, 1.9), (-0.35, -0.5, 1.55), (-0.33, -3.1, 1.85), (-0.35, -0.5, 1.75))
    s = T.AT["c17"][1]

    def up(t, k):
        rest(b, t)
        for q, sg in (("arm_l", 1), ("arm_r", -1)):
            b[q].rotation_euler = (-1.0, sg * 0.42, 0)
        b["head"].rotation_euler.x = 0.22 * (1 - ramp(t, s + 0.1, s + 0.7))
        face(b, "triste", t, 0.3)
        cam.at(t, ease(k))
    return up


def course():
    S.cuisine(0.75)
    cuisine_light(1)
    b = C.noe((2.0, -4.0, 0), 2.7, ("surpris", "triste"), 9)
    m = C.maman((-0.75, 0.0 - 0.9, 0), 3.0, ("absent",), 1)
    cam = Cam((-0.4, -8.2, 2.4), (0, 0, 1.9), (-0.2, -6.9, 2.4), (0, -0.4, 1.9))
    s = T.AT["c18"][0]

    def up(t, k):
        w = ramp(t, s, s + 1.35)
        x, y = 1.9 - 1.25 * w, -4.2 + 3.1 * w
        walk(b, t, 0.85 * (1 - ramp(t, s + 1.15, s + 1.4)), 15)
        b["root"].location.x, b["root"].location.y = x, y
        b["root"].rotation_euler.z = 3.5 + 1.2 * ramp(t, s + 1.0, s + 1.5)
        b["head"].rotation_euler.x = -0.15 * w
        rest(m, t)
        m["root"].rotation_euler.z = 3.0 - 1.9 * ramp(t, s + 1.5, s + 2.3)
        face(b, "surpris", t)
        face(m, "absent", t, 1)
        cam.at(t, ease(k))
    return up


def inconnu():
    S.cuisine(0.75)
    cuisine_light(1)
    m = C.maman((0, -0.9, 0), 0.25, ("absent", "surpris"), 1)
    c = S.souvenir((0, 0, 0), 0.13, 5)
    cam = Cam((0.5, -4.6, 2.35), (0, -0.9, 2.2), (0.35, -3.2, 2.45), (0, -0.9, 2.3))
    u = T.AT["c19"][1] + 0.15

    def up(t, k):
        rest(m, t)
        m["head"].rotation_euler.z = -0.75 + 0.65 * ramp(t, u + 0.35, u + 0.8)
        m["head"].rotation_euler.x = 0.1
        C.set_memories(m["head"], 1 if t < u else 0)
        leave(c, t, u, (0.4, -1.25, 2.4), (0.12, -0.2, 0.42), 1.7)
        face(m, "absent", t, 0.9, ("c20",))
        cam.at(t, ease(k))
    return up


def verite():
    S.cuisine(0.75)
    cuisine_light(1)
    b = C.noe((0.3, -0.9, 0), -0.3, ("triste",), 9)
    fill((-1.8, -4, 3), (0.3, -0.9, 1.7), 1.5, 45, "#FFE6C8")
    cam = Cam((-0.3, -5.0, 1.8), (0.3, -0.9, 1.65), (0.0, -3.7, 1.75), (0.3, -0.9, 1.72))

    def up(t, k):
        rest(b, t)
        b["head"].rotation_euler.x = -0.14 + 0.34 * ramp(k, 0.35, 0.7)
        face(b, "triste", t, 0.2)
        cam.at(t, ease(k))
    return up


def mensonge():
    S.cuisine(0.75)
    cuisine_light(1)
    b = C.noe((0.1, -0.9, 0), 0.45, ("triste", "surpris", "tendre"), 9)
    fill((1.8, -4, 3), (0.1, -0.9, 1.7), 1.5, 45, "#FFE6C8")
    c = S.souvenir((0, 0, 0), 0.17, 6)
    cam = Cam((-0.5, -4.2, 1.95), (0.1, -0.9, 1.7), (-0.75, -3.2, 2.05), (0.05, -0.9, 1.95))
    s, u = T.AT["c23"][0], T.AT["c23"][1] + 0.05

    def up(t, k):
        rest(b, t)
        b["head"].rotation_euler.x = 0.2 - 0.32 * ramp(t, s - 0.5, s)
        b["arm_l"].rotation_euler.x = -1.3 * ramp(t, s + 0.6, s + 1.1)
        C.set_memories(b["head"], 9 if t < u else 8)
        leave(c, t, u, (-0.42, -1.25, 1.95), (-0.1, -0.2, 0.45), 1.5)
        face(b, "triste" if t < s else "tendre", t, 0.5, ("c23",))
        cam.at(t, ease(k))
    return up


def table():
    p = S.cuisine(0.45)
    ambient("#A9B6D6", 0.4)
    fill((0.5, -6, 3.6), (0, 0, 1.4), 2.5, 80, "#FFE9CC")
    for n in ("chaise_noe", "chaise_maman"):
        for o in p[n].children:
            o.hide_render = True
    m = C.maman((-0.72, 1.0, 0), 0.3, ("absent", "tendre"), 0)
    b = C.noe((0.72, 0.98, 0.12), -0.3, ("triste", "tendre"), 7)
    p2 = S.plate(-0.55, 0.0, 1.05)
    cam = Cam((0, -3.9, 2.5), (0, 0.6, 1.8), (0, -6.8, 2.6), (0, 0.3, 2.1))
    s = T.AT["c25"][0]
    p["assiette_maman"].location.z = -5

    def up(t, k):
        rest(m, t)
        rest(b, t, 2)
        g = ramp(t, s, s + 0.9)
        p["assiette_noe"].location = (-0.1 + 0.65 * g, 0.12, 1.05)
        p2.location = (-0.62, 0.02, 1.05)
        m["arm_l"].rotation_euler = (-1.25, -0.45 * g, 0)
        m["head"].rotation_euler.z = 0.35 * ramp(t, s - 0.6, s)
        b["head"].rotation_euler.z = -0.3 * ramp(t, s + 0.3, s + 0.9)
        p["lampe"].rotation_euler.y = 0.05 * math.sin(t * 1.6)
        face(m, "absent" if t < s else "tendre", t, 0.4)
        face(b, "triste" if t < s + 0.7 else "tendre", t, 1.6)
        cam.at(t, ease(k))
    return up


def fin():
    d = S.rue()
    ambient("#6C8CD0", 0.9)
    b = C.noe((0, -3.4, 0), math.pi, ("triste",), 7)
    c = S.souvenir((0, 0, 0), 0.16, 12)
    cam = Cam((0, -8.2, 1.9), (0, 0, 2.3), (0, -10.6, 2.3), (0, 0, 3.75), 38, 8)
    fill((2, -8, 3.5), (0, -3.4, 1.4), 2, 90, "#FFC890")
    base = [(o, o.location.copy()) for o in d["souvenirs"]]
    s, e = T.AT["c26"]

    def up(t, k):
        w = t - s
        walk(b, w, 0.35, 6)
        b["root"].location.y = -3.9 + 0.55 * w
        b["head"].rotation_euler.x = 0.12 - 0.35 * ramp(t, e - 0.8, e)
        C.set_memories(b["head"], 7 if t < e else 6)
        y = b["root"].location.y
        leave(c, t, e, (0.45, y, 2.0), (0.1, 0.2, 2.6), 2.4)
        for i, (o, p) in enumerate(base):
            o.location = (p.x, p.y, p.z - 1 + w * (0.4 + 0.05 * (i % 5)))
            o.rotation_euler = (t * 0.6 + i, t * 0.4, i)
        cam.at(t, ease(k))
    return up


# ---------- render ----------
os.makedirs(a.out, exist_ok=True)
frames = list(range(0, T.TOTAL, a.step))
if a.stills:
    frames = [s + round((e - s) * k) for _, s, e in T.SHOTS for k in (0.12, 0.55, 0.92)]
if a.only:
    keep = a.only.split(",")
    frames = [f for f in frames if next(n for n, s, e in T.SHOTS if s <= f < e) in keep]
n = len(frames)
frames = frames[n * a.chunk // a.chunks:n * (a.chunk + 1) // a.chunks]
current = None
for f in frames:
    name, s, e = next(x for x in T.SHOTS if x[1] <= f < x[2])
    if name != current:
        t0 = time.time()
        reset()
        update = globals()[name]()
        current = name
        print(f"SHOT {name} built in {time.time() - t0:.1f}s", flush=True)
    t0 = time.time()
    update(f / T.FPS, (f - s) / max(1, e - s - 1))
    if not a.dry:
        sc.render.filepath = os.path.abspath(os.path.join(a.out, f"{f:05d}.png"))
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} {name} {time.time() - t0:.1f}s", flush=True)
print("DONE", len(frames))
