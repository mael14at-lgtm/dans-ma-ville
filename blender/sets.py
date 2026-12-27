"""Sets for « Dans ma ville », episode 1: rue(), cuisine(), chambre().

Rooms are open towards -Y (camera side). Movable props are returned by name so
a shot can animate or hide them. `fade` (0 to 1) drains the colours of the flat
as the mother forgets.
"""
import bpy
import math
import random

import characters as C

FADE = 0.0


def tint(h):
    """Mix a colour towards a cold grey by FADE."""
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    g = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    grey = (g * 0.9, g * 0.95, g * 1.05)
    return "#" + "".join("%02X" % max(0, min(255, round(a + (b - a) * FADE))) for a, b in zip(c, grey))


def B(size, loc, color, name="set", **kw):
    """Block standing on loc (x, y, bottom z)."""
    glow, rough = kw.pop("glow", 0), kw.pop("rough", 0.85)
    m = C.mat("set", color if glow else tint(color), rough, glow)
    return C.box(name, size, (loc[0], loc[1], loc[2] + size[2] / 2), m, kw.pop("parent", None), **kw)


def lamp(loc, power, color="#FFB266", radius=0.12):
    l = bpy.data.lights.new("lamp", "POINT")
    l.energy, l.color, l.shadow_soft_size = power, C.rgb(color)[:3], radius
    o = bpy.data.objects.new("lamp", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def souvenir(loc, size=0.12, seed=0):
    """A memory leaving someone's head."""
    r = random.Random(seed)
    return C.box("souvenir", (size,) * 3, loc, C.mat("memory_on", "#FF6200", 0.3, 1.25), bevel=size * 0.16,
                 rot=[r.uniform(0, 1.5) for _ in range(3)])


def room(w, h, y0, y1, wall, floor_a, floor_b, skirting):
    d, cy = y1 - y0, (y0 + y1) / 2
    n = 9
    B((w, d, 0.1), (0, cy, -0.3), "#2A1B1A", bevel=0.005)
    for i in range(n):
        pw = w / n
        B((pw - 0.015, d, 0.2), (-w / 2 + pw * (i + 0.5), cy, -0.2), floor_a if i % 2 else floor_b, bevel=0.015, rough=0.6)
    B((w + 0.4, 0.2, h), (0, y1 + 0.1, 0), wall, bevel=0.005)
    for s in (-1, 1):
        B((0.2, d, h), (s * (w / 2 + 0.1), cy, 0), wall, bevel=0.005)
        B((0.06, d, 0.2), (s * (w / 2 - 0.03), cy, 0), skirting, bevel=0.02)
    B((w, 0.06, 0.2), (0, y1 - 0.03, 0), skirting, bevel=0.02)
    B((w + 0.4, d, 0.2), (0, cy, h), wall, bevel=0.005)
    for i in range(4):
        B((w, 0.22, 0.2), (0, y1 - 1 - i * 2, h - 0.2), skirting, bevel=0.04)


def night_window(x, y, z, w, h, frame, seed=1):
    """Window on a back wall: night sky, small lit buildings, rising memories."""
    r = random.Random(seed)
    B((w, 0.03, h), (x, y - 0.02, z), "#1E3A78", glow=0.55, bevel=0.005)
    n = max(3, int(w / 0.26))
    for i in range(n):
        bw = w / n
        bh = r.uniform(0.25, 0.6) * h
        bx = x - w / 2 + bw * (i + 0.5)
        B((bw * 0.94, 0.03, bh), (bx, y - 0.04, z), "#101C3C", bevel=0.01)
        for j in range(int(bh / 0.16)):
            if r.random() < 0.55:
                B((0.05, 0.02, 0.06), (bx + r.choice((-0.05, 0.05)), y - 0.06, z + 0.06 + j * 0.16), "#FFB050", glow=2, bevel=0.005)
    for i in range(3):
        souvenir((x + r.uniform(-0.4, 0.4) * w, y - 0.07, z + r.uniform(0.65, 0.92) * h), 0.045, i)
    t = 0.09
    for sx in (-1, 0, 1):
        B((t if sx else t * 0.6, 0.12, h + t), (x + sx * w / 2, y - 0.07, z - t / 2), frame, bevel=0.02)
    for zz in (z - t / 2, z + h / 2 - t / 4, z + h - t / 2):
        B((w + t, 0.12, t), (x, y - 0.07, zz), frame, bevel=0.02)
    B((w + 0.3, 0.26, 0.08), (x, y - 0.12, z - 0.12), frame, bevel=0.03)


def chair(x, y, rot, color):
    p = C.empty("chair", (x, y, 0))
    p.rotation_euler = (0, 0, rot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B((0.09, 0.09, 0.6), (sx * 0.24, sy * 0.24, 0), color, parent=p, bevel=0.02)
        B((0.09, 0.09, 0.85), (sx * 0.24, 0.24, 0.6), color, parent=p, bevel=0.02)
    B((0.62, 0.62, 0.1), (0, 0, 0.58), color, parent=p, bevel=0.04)
    for z in (0.92, 1.2):
        B((0.5, 0.06, 0.16), (0, 0.24, z), color, parent=p, bevel=0.03)
    return p


def plate(x, y, z, food=True):
    p = C.empty("plate", (x, y, z))
    B((0.42, 0.42, 0.04), (0, 0, 0), "#EFE8DA", parent=p, bevel=0.02, rough=0.3)
    B((0.3, 0.3, 0.015), (0, 0, 0.04), "#D9CFBD", parent=p, bevel=0.007, rough=0.3)
    if food:
        for i, (a, b, c) in enumerate(((-0.07, 0.03, "#D9892B"), (0.06, 0.06, "#6E9A3C"), (0.02, -0.07, "#C9502F"), (0.09, -0.04, "#D9892B"))):
            B((0.09, 0.09, 0.08), (a, b, 0.05), c, parent=p, bevel=0.02, rot=(0, 0, i))
    return p


def cuisine(fade=0.0):
    global FADE
    FADE = fade
    w, h, back = 5.0, 4.6, 2.4
    wood, cream, green = "#8A5A3A", "#F0E2C4", "#4F8073"
    room(w, h, -8, back, "#A9C2B8", "#B08A66", "#A37D5A", cream)
    props = {}
    # tiled splashback
    for i in range(12):
        for j in range(3):
            B((0.27, 0.04, 0.27), (-2.32 + i * 0.29, back - 0.02, 1.2 + j * 0.29), ("#E9DDC6", "#7FB0A2")[(i + j) % 2], bevel=0.02, rough=0.35)
    # counter, sink, stove
    B((3.5, 0.85, 1.08), (-0.72, back - 0.43, 0), green, bevel=0.03)
    B((3.6, 0.95, 0.1), (-0.7, back - 0.46, 1.08), wood, bevel=0.03, rough=0.5)
    for i in range(4):
        x = -2.02 + i * 0.86
        if i == 0:
            continue
        B((0.76, 0.05, 0.66), (x, back - 0.87, 0.12), "#5F9485", bevel=0.03)
        B((0.76, 0.05, 0.2), (x, back - 0.87, 0.83), "#5F9485", bevel=0.03)
        B((0.2, 0.06, 0.04), (x, back - 0.91, 0.91), cream, bevel=0.015)
        B((0.05, 0.06, 0.16), (x + 0.28, back - 0.91, 0.5), cream, bevel=0.015)
    B((0.86, 0.9, 1.2), (-2.04, back - 0.47, 0), "#EDE6DA", bevel=0.05, rough=0.35)
    B((0.62, 0.04, 0.5), (-2.04, back - 0.93, 0.25), "#2A2528", bevel=0.04, rough=0.2)
    B((0.62, 0.06, 0.05), (-2.04, back - 0.96, 0.82), "#8D8D92", bevel=0.02, rough=0.3)
    for i in range(3):
        B((0.09, 0.05, 0.09), (-2.26 + i * 0.22, back - 0.94, 0.98), "#C9502F", bevel=0.03)
    B((0.46, 0.46, 0.34), (-2.04, back - 0.5, 1.22), "#C9502F", bevel=0.07, rough=0.35)
    B((0.5, 0.5, 0.05), (-2.04, back - 0.5, 1.56), "#A83E22", bevel=0.02, rough=0.35)
    B((0.1, 0.1, 0.08), (-2.04, back - 0.5, 1.61), "#2A2528", bevel=0.03)
    B((0.6, 0.45, 0.03), (0.3, back - 0.48, 1.175), "#9AA3A8", bevel=0.012, rough=0.25)
    B((0.06, 0.06, 0.34), (0.3, back - 0.2, 1.18), "#B8C0C4", bevel=0.02, rough=0.2)
    B((0.06, 0.26, 0.06), (0.3, back - 0.3, 1.48), "#B8C0C4", bevel=0.02, rough=0.2)
    night_window(0.3, back, 2.15, 1.35, 1.35, cream)
    # radio that used to play Noé's song
    p = props["radio"] = C.empty("radio", (-1.15, back - 0.5, 1.18))
    B((0.55, 0.24, 0.34), (0, 0, 0), "#B8402F", parent=p, bevel=0.06, rough=0.45)
    B((0.22, 0.03, 0.22), (-0.12, -0.12, 0.06), "#F0E2C4", parent=p, bevel=0.03)
    B((0.14, 0.03, 0.07), (0.14, -0.12, 0.2), "#FFC36B", parent=p, bevel=0.015, glow=1.2)
    B((0.07, 0.04, 0.07), (0.14, -0.13, 0.08), "#2A2528", parent=p, bevel=0.02)
    B((0.02, 0.02, 0.4), (0.22, 0.05, 0.32), "#B8C0C4", parent=p, bevel=0.006, rot=(0, 0.35, 0))
    # shelf
    B((1.55, 0.34, 0.07), (-1.55, back - 0.17, 2.55), wood, bevel=0.02)
    for i, (c, z) in enumerate((("#E9A820", 0.3), ("#7FB0A2", 0.24), ("#C9502F", 0.34), ("#EFE8DA", 0.22), ("#3C5468", 0.28))):
        B((0.2, 0.2, z), (-2.15 + i * 0.29, back - 0.17, 2.62), c, bevel=0.04, rough=0.4)
        B((0.16, 0.16, 0.05), (-2.15 + i * 0.29, back - 0.17, 2.62 + z), wood, bevel=0.02)
    # fridge with Noé's drawing and the unpaid bills
    B((0.98, 0.85, 2.75), (1.95, back - 0.45, 0), "#EFE3C8", bevel=0.12, rough=0.35)
    B((0.99, 0.02, 0.03), (1.95, back - 0.88, 1.75), "#B9AB8E", bevel=0.005)
    for z in (1.3, 1.9):
        B((0.06, 0.08, 0.32), (1.57, back - 0.92, z), "#B8C0C4", bevel=0.02, rough=0.2)
    B((0.36, 0.02, 0.3), (2.05, back - 0.89, 2.1), "#FFFFFF", bevel=0.005, rot=(0, 0.06, 0))
    for x, z, sx, sz, c in ((1.97, 2.17, 0.07, 0.14, "#A9566A"), (2.09, 2.16, 0.07, 0.09, "#E9A820"), (2.16, 2.32, 0.05, 0.05, "#FF9A2E")):
        B((sx, 0.02, sz), (x, back - 0.905, z), c, bevel=0.008)
    for i in range(3):
        B((0.24, 0.02, 0.32), (1.85 + i * 0.13, back - 0.89 - i * 0.012, 1.18 + i * 0.05), "#F6F1E4", bevel=0.004, rot=(0, -0.12 + i * 0.1, 0))
        B((0.15, 0.02, 0.04), (1.85 + i * 0.13, back - 0.903 - i * 0.012, 1.4 + i * 0.05), "#C43325", bevel=0.004, rot=(0, -0.12 + i * 0.1, 0))
    # father's coat and the keys, left wall
    B((0.06, 1.3, 0.14), (-2.46, 0.45, 2.75), wood, bevel=0.03)
    p = props["manteau"] = C.empty("manteau", (-2.32, 0.7, 1.35))
    B((0.26, 0.62, 1.32), (0, 0, 0), "#46506A", parent=p, bevel=0.09, top=0.78)
    B((0.22, 0.17, 0.95), (0.05, -0.36, 0.25), "#3B4459", parent=p, bevel=0.07, rot=(-0.08, 0, 0))
    B((0.24, 0.36, 0.13), (0.05, 0, 1.25), "#3B4459", parent=p, bevel=0.05)
    for i in range(3):
        B((0.03, 0.06, 0.06), (0.135, -0.02, 0.35 + i * 0.28), "#D8C08A", parent=p, bevel=0.01)
    p = props["cles"] = C.empty("cles", (-2.38, 0.05, 2.45))
    B((0.03, 0.12, 0.12), (0, 0, 0.12), "#E9B84A", parent=p, bevel=0.03, rough=0.3)
    for k, a in ((-0.03, 0.12), (0.04, -0.1)):
        B((0.03, 0.05, 0.22), (0.01, k, -0.08), "#D8A63A", parent=p, bevel=0.012, rough=0.3, rot=(a, 0, 0))
    # table, chairs, plates; hers is empty
    B((2.0, 1.15, 0.1), (0, 0.1, 0.95), "#A9713F", bevel=0.04, rough=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B((0.13, 0.13, 0.95), (sx * 0.85, 0.1 + sy * 0.43, 0), wood, bevel=0.03)
    props["chaise_noe"] = chair(1.35, 0.1, -math.pi / 2, "#E9A820")
    props["chaise_maman"] = chair(-1.35, 0.1, math.pi / 2, "#A9566A")
    props["assiette_noe"] = plate(0.55, 0.0, 1.05)
    props["assiette_maman"] = plate(-0.55, 0.0, 1.05, food=False)
    for i in range(2):
        B((0.12, 0.12, 0.18), (-0.18 + i * 0.36, 0.38, 1.05), "#7FB0A2", bevel=0.035, rough=0.3)
    # birthday cake without candles, hidden by default
    p = props["gateau"] = C.empty("gateau", (0, 0.1, 1.05))
    B((0.56, 0.56, 0.24), (0, 0, 0), "#F3D9C0", parent=p, bevel=0.06)
    B((0.58, 0.58, 0.08), (0, 0, 0.2), "#D9798A", parent=p, bevel=0.035)
    for o in p.children:
        o.hide_render = True
    # the lamp Noé pretends to repair
    p = props["lampe"] = C.empty("lampe", (0, 0.1, 3.05))
    B((0.025, 0.025, 1.4), (0, 0, 0.3), "#2A2528", parent=p, bevel=0.005)
    B((0.8, 0.8, 0.36), (0, 0, 0), "#E07B2C", parent=p, bevel=0.06, top=0.45)
    B((0.18, 0.18, 0.14), (0, 0, -0.1), "#FFD9A0", parent=p, bevel=0.06, glow=6)
    props["lumiere"] = lamp((0, 0.1, 2.85), 150, "#FFD3A3")
    B((2.7, 2.1, 0.03), (0, 0.1, 0), "#B5533C", bevel=0.012)
    B((2.4, 1.8, 0.035), (0, 0.1, 0), "#D9A35F", bevel=0.012)
    FADE = 0.0
    return props


def chambre(fade=0.0):
    global FADE
    FADE = fade
    w, h, back = 5.0, 4.4, 2.4
    wood, cream = "#6E4630", "#EADFC9"
    room(w, h, -8, back, "#5C6E93", "#7A5240", "#6C4737", "#8C9ABA")
    props = {}
    night_window(-1.35, back, 1.75, 1.3, 1.6, cream, 5)
    for s in (-1, 1):
        for i in range(3):
            B((0.15, 0.12, 2.1), (-1.35 + s * (0.72 + i * 0.13), back - 0.18, 1.5), ("#A9566A", "#964A5D")[i % 2], bevel=0.05)
    B((2.3, 0.07, 0.07), (-1.35, back - 0.18, 3.58), wood, bevel=0.03)
    # moonlight from the window
    l = bpy.data.lights.new("moon", "AREA")
    l.size, l.energy, l.color = 1.2, 160, C.rgb("#8FB4FF")[:3]
    o = props["lune"] = bpy.data.objects.new("moon", l)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = (-1.35, back - 0.35, 2.7), (math.radians(-60), 0, 0)
    # bed, head against the back wall
    bx = 1.3
    B((1.9, 0.16, 1.75), (bx, back - 0.1, 0), wood, bevel=0.06)
    B((1.55, 0.05, 0.8), (bx, back - 0.2, 0.8), "#82563C", bevel=0.04)
    B((1.85, 3.1, 0.35), (bx, back - 1.7, 0.18), wood, bevel=0.05)
    B((1.75, 3.0, 0.3), (bx, back - 1.68, 0.5), cream, bevel=0.12)
    for s in (-1, 1):
        B((0.75, 0.5, 0.22), (bx + s * 0.42, back - 0.55, 0.78), "#FFF8EA", bevel=0.1, rot=(0.25, 0, 0))
    # patchwork quilt: scraps of the family's clothes
    cs = ("#E9A820", "#3C5468", "#A9566A", "#EADFC9", "#4F8073", "#46506A")
    r = random.Random(3)
    for i in range(5):
        for j in range(6):
            B((0.385, 0.385, 0.1), (bx - 0.76 + i * 0.38, back - 1.15 - j * 0.38, 0.77), r.choice(cs), bevel=0.045)
    for j in range(6):
        for s in (-1, 1):
            B((0.08, 0.385, 0.4), (bx + s * 0.95, back - 1.15 - j * 0.38, 0.44), r.choice(cs), bevel=0.035)
    # bedside table, drawer open on the notebook
    nx, ny = -0.2, back - 0.5
    B((0.78, 0.7, 0.95), (nx, ny, 0), "#82563C", bevel=0.05)
    B((0.86, 0.78, 0.07), (nx, ny, 0.95), wood, bevel=0.03)
    B((0.62, 0.05, 0.3), (nx, ny - 0.35, 0.12), wood, bevel=0.02)
    p = props["tiroir"] = C.empty("tiroir", (nx, ny - 0.62, 0.56))
    B((0.62, 0.05, 0.3), (0, -0.05, 0), "#9A6A48", parent=p, bevel=0.02)
    B((0.14, 0.06, 0.05), (0, -0.1, 0.13), "#D8A63A", parent=p, bevel=0.02, rough=0.3)
    B((0.56, 0.42, 0.04), (0, 0.18, 0.02), "#4A2F22", parent=p, bevel=0.01)
    for s in (-1, 1):
        B((0.04, 0.42, 0.22), (s * 0.27, 0.18, 0.03), "#9A6A48", parent=p, bevel=0.01)
    c = props["carnet"] = C.empty("carnet", (0, 0.14, 0.2), p)
    B((0.36, 0.28, 0.06), (0, 0, 0), "#F6F1E4", parent=c, bevel=0.01)
    B((0.38, 0.3, 0.025), (0, 0, 0.06), "#2E7D6B", parent=c, bevel=0.01)
    B((0.2, 0.09, 0.01), (0, 0.03, 0.085), cream, parent=c, bevel=0.003)
    B((0.18, 0.18, 0.05), (nx + 0.1, ny + 0.05, 1.02), "#D8A63A", bevel=0.02, rough=0.3)
    B((0.05, 0.05, 0.3), (nx + 0.1, ny + 0.05, 1.05), "#D8A63A", bevel=0.015, rough=0.3)
    B((0.36, 0.36, 0.28), (nx + 0.1, ny + 0.05, 1.32), "#FFC57A", bevel=0.05, top=0.65, glow=1.6)
    # family photos: the faces are vanishing
    for i, (x, z, sx, sz) in enumerate(((0.65, 2.25, 0.5, 0.62), (1.3, 2.5, 0.56, 0.44), (1.95, 2.2, 0.46, 0.56), (1.3, 3.1, 0.42, 0.42))):
        B((sx, 0.07, sz), (x, back - 0.04, z), "#B98A4A", bevel=0.03, rough=0.4)
        B((sx - 0.13, 0.03, sz - 0.13), (x, back - 0.08, z + 0.065), ("#7C93B8", "#C7B79C", "#8FA58E", "#D8D3CA")[i], bevel=0.01)
        if i < 2:
            B((0.17, 0.03, 0.15), (x, back - 0.1, z + sz * 0.42), "#C98A5E", bevel=0.03)
            B((0.19, 0.035, 0.05), (x, back - 0.1, z + sz * 0.42 + 0.13), "#33211C", bevel=0.015)
            B((0.2, 0.03, sz * 0.42 - 0.07), (x, back - 0.1, z + 0.07), ("#E9A820", "#A9566A")[i], bevel=0.02)
        elif i == 2:
            B((0.17, 0.02, 0.15), (x, back - 0.095, z + sz * 0.42), "#B9C4B4", bevel=0.03)
            B((0.2, 0.02, sz * 0.42 - 0.07), (x, back - 0.095, z + 0.07), "#B9C4B4", bevel=0.02)
    # wardrobe, left wall
    B((0.8, 1.6, 3.0), (-2.08, 0.2, 0), "#82563C", bevel=0.06)
    for s in (-1, 1):
        B((0.05, 0.7, 2.6), (-1.67, 0.2 + s * 0.37, 0.2), wood, bevel=0.03)
        B((0.06, 0.05, 0.22), (-1.63, 0.2 + s * 0.08, 1.4), "#D8A63A", bevel=0.02, rough=0.3)
    B((0.6, 0.7, 0.4), (-2.08, 0.0, 3.0), "#A9713F", bevel=0.05)
    # rug and slippers
    B((1.9, 2.0, 0.04), (-0.6, -0.6, 0), "#834054", bevel=0.015)
    B((1.6, 1.7, 0.045), (-0.6, -0.6, 0), "#A9566A", bevel=0.015)
    for s in (-1, 1):
        B((0.17, 0.32, 0.12), (0.05 + s * 0.12, 0.45, 0.045), cream, bevel=0.05)
    FADE = 0.0
    return props


def building(side, y, depth, height, color, r):
    """Terraced house along the street; its front faces the road."""
    x = side * 2.5
    w = 3.0
    B((w, depth - 0.06, height), (x + side * w / 2, y, 0), color, bevel=0.06)
    B((w + 0.3, depth + 0.06, 0.2), (x + side * w / 2, y, height), "#2C3C66", bevel=0.05)
    if r.random() < 0.7:
        B((0.45, 0.45, 0.7), (x + side * 0.9, y + r.uniform(-0.4, 0.4), height + 0.15), "#4A3D55", bevel=0.05)
    cols = max(2, int(depth / 0.95))
    for j in range(int((height - 2.2) / 1.3)):
        for i in range(cols):
            wy = y - depth / 2 + depth / cols * (i + 0.5)
            z = 2.5 + j * 1.3
            on = r.random() < 0.5
            B((0.08, 0.6, 0.84), (x, wy, z - 0.07), "#C9C2CF", bevel=0.02)
            B((0.1, 0.46, 0.7), (x - side * 0.01, wy, z), "#FFA845" if on else "#1B2A52", bevel=0.02, glow=1.6 if on else 0, rough=0.25)
            B((0.12, 0.04, 0.7), (x - side * 0.015, wy, z), "#C9C2CF", bevel=0.01)
            B((0.2, 0.7, 0.07), (x - side * 0.06, wy, z - 0.14), "#C9C2CF", bevel=0.02)
            if on and r.random() < 0.4:
                B((0.18, 0.5, 0.13), (x - side * 0.1, wy, z - 0.07), "#4F8073", bevel=0.05)
    B((0.12, 0.8, 1.75), (x - side * 0.02, y - depth * 0.2, 0.1), r.choice(("#A9566A", "#4F8073", "#C98A2E")), bevel=0.04)
    B((0.14, 0.4, 0.35), (x - side * 0.03, y - depth * 0.2, 1.3), "#FFA845", bevel=0.03, glow=1.4)
    B((0.35, 1.0, 0.12), (x - side * 0.1, y - depth * 0.2, 0), "#8C93A8", bevel=0.03)


def lamppost(x, y):
    s = 1 if x > 0 else -1
    B((0.26, 0.26, 0.25), (x, y, 0.1), "#1C2744", bevel=0.05)
    B((0.1, 0.1, 3.1), (x, y, 0.2), "#1C2744", bevel=0.03)
    B((0.6, 0.09, 0.09), (x - s * 0.22, y, 3.25), "#1C2744", bevel=0.03)
    B((0.32, 0.32, 0.08), (x - s * 0.45, y, 3.2), "#1C2744", bevel=0.03)
    B((0.24, 0.24, 0.24), (x - s * 0.45, y, 2.95), "#FFC57A", bevel=0.05, glow=5)
    lamp((x - s * 0.45, y, 2.8), 130)


def rue():
    r = random.Random(11)
    # road, pavements, zebra stones
    B((3.4, 34, 0.2), (0, 6, -0.2), "#2F3D63", bevel=0.01, rough=0.45)
    for s in (-1, 1):
        for i in range(17):
            B((0.88, 1.94, 0.14), (s * 2.1, -9 + i * 2, -0.03), "#5D6A90", bevel=0.04, rough=0.6)
    for i in range(7):
        B((0.3, 1.0, 0.02), (-1.35 + i * 0.45, -1.4, -0.005), "#8E9AC0", bevel=0.008)
    cs = ("#5B5F96", "#6B5486", "#3F6386", "#7A5A7C", "#4B7088", "#54609A")
    for s in (-1, 1):
        y, k = -9.0, 0
        while y < 19:
            d = r.uniform(2.6, 3.6)
            building(s, y + d / 2, d, r.uniform(5.2, 8.4), cs[(k * 2 + (s > 0)) % 6], r)
            y, k = y + d, k + 1
    # town hall tower closing the street, its clock is a memory grid
    B((3.8, 2, 13.2), (0, 21, 0), "#5361A6", bevel=0.1)
    B((3.2, 1.6, 1.6), (0, 21, 13.2), "#2C3C66", bevel=0.1, top=0.4)
    B((3.0, 0.1, 3.0), (0, 19.97, 9.6), "#1B2A52", bevel=0.1)
    for i in range(9):
        on = i in (0, 1, 2, 3, 4, 6)
        B((0.76, 0.1, 0.76), ((i % 3 - 1) * 0.92, 19.9, 11.64 - (i // 3) * 0.92), "#FF6A08" if on else "#39446E", bevel=0.05, glow=1.5 if on else 0)
    B((90, 0.2, 80), (0, 30, 0), "#27488F", bevel=0.01, glow=0.55)
    B((2.0, 0.2, 2.0), (-4.2, 29.5, 21.5), "#FFE9C4", bevel=0.3, glow=2)
    for x, y in ((-1.8, -2.6), (1.8, 2.2), (-1.8, 7.0), (1.8, 12.0)):
        lamppost(x, y)
    # washing lines across the street
    for y, z in ((1.0, 4.9),):
        B((5.0, 0.025, 0.025), (0, y, z), "#C9C2CF", bevel=0.005)
        for i in range(6):
            sx, sz = r.uniform(0.3, 0.45), r.uniform(0.4, 0.65)
            B((sx, 0.04, sz), (-1.75 + i * 0.68, y, z - sz + 0.03), r.choice(("#E9A820", "#A9566A", "#EADFC9", "#7FB0A2")), bevel=0.015, rot=(0, r.uniform(-0.1, 0.1), 0))
    B((0.5, 0.5, 0.62), (2.0, -3.4, 0.1), "#4F8073", bevel=0.08)
    B((0.56, 0.56, 0.09), (2.0, -3.4, 0.7), "#3B6257", bevel=0.03)
    cubes = [souvenir((r.choice((-1, 1)) * r.uniform(0.9, 2.6), r.uniform(3, 15), r.uniform(6, 13)), r.uniform(0.12, 0.28), i) for i in range(26)]
    return dict(souvenirs=cubes)


def passant(loc=(0, 0, 0), rot=0.0, expr="neutre", memories=6):
    """The man who lies in the opening shot."""
    skin, coat = C.mat("skin_p", "#E2B08C", 0.55), C.mat("coat", "#4F8073", 0.85)
    coat2, hat = C.mat("coat_dark", "#3B6257", 0.85), C.mat("hat", "#3A2F45", 0.8)
    beard, trousers = C.mat("beard", "#8A4B2A", 0.8), C.mat("trousers", "#39415F", 0.85)
    root = C.empty("passant", loc)
    root.rotation_euler = (0, 0, rot)
    out = dict(root=root)
    for s, n in ((-1, "leg_r"), (1, "leg_l")):
        p = out[n] = C.empty("passant_" + n, (s * 0.18, 0, 0.8), root)
        C.box("trouser", (0.27, 0.3, 0.72), (0, 0, -0.34), trousers, p, 0.05)
        C.box("shoe", (0.28, 0.42, 0.15), (0, -0.06, -0.72), hat, p, 0.06, top=0.9)
    C.box("coat", (0.86, 0.6, 1.25), (0, 0, 1.2), coat, root, 0.12, top=0.86)
    C.box("lapel", (0.05, 0.03, 1.0), (0, -0.29, 1.15), coat2, root, 0.012, rot=(-0.03, 0, 0))
    for i in range(3):
        C.box("button", (0.06, 0.04, 0.06), (0.13, -0.29, 0.95 + i * 0.27), C.mat("brass", "#D8A63A", 0.3), root, 0.02)
    C.box("collar", (0.6, 0.5, 0.16), (0, 0, 1.82), coat2, root, 0.06)
    for s, n in ((-1, "arm_r"), (1, "arm_l")):
        out[n] = C.arm("passant_" + n, root, s, 0.5, 1.72, 0.78, coat, skin, 0.24, coat2)
    head = out["head"] = C.empty("passant_head", (0, 0, 1.86), root)
    w, d, h = 0.95, 0.85, 0.92
    C.box("head", (w, d, h), (0, 0, h / 2), skin, head, 0.17, top=0.97)
    C.face(head, w, d, h, skin, "#5A6B3A", beard, expr, memories)
    C.box("beard", (w * 1.02, d * 0.75, 0.2), (0, -0.05, 0.03), beard, head, 0.08)
    C.box("moustache", (0.36, 0.08, 0.07), (0, -d / 2 - 0.02, h * 0.27), beard, head, 0.03)
    C.box("brim", (1.2, 1.12, 0.08), (0, 0, h - 0.01), hat, head, 0.035)
    C.box("hat", (0.86, 0.78, 0.42), (0, 0, h + 0.2), hat, head, 0.1, top=0.9)
    C.box("band", (0.89, 0.81, 0.1), (0, 0, h + 0.08), C.mat("band", "#A9566A", 0.8), head, 0.03)
    return out
