"""Moteur de scène paramétrique — Le Bordel Français.

Exécuté DANS Blender :  blender -b --factory-startup -P blender/engine.py -- <job.json>

Sécurité : ce script n'exécute jamais de code fourni par un modèle ou une page. Il lit un JSON validé
et ne peut appeler que les constructeurs listés dans PROPS / EVENTS. Les seuls fichiers lus sont les
fontes (assets/fonts), les visages (assets/faces) et les drapeaux dessinés (assets/drapeaux) ; les seules
écritures vont dans le dossier de sortie du job. Style « briques » et villes des candidats : blender/monde.py.
"""
import json
import math
import os
import sys
import time

import types

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monde  # noqa: E402  (villes des candidats, style briques)
import objets  # noqa: E402  (inserts du format histoire : boussole, éolienne, urne…)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "assets", "fonts")
FPS = 30

# --------------------------------------------------------------------------- utilitaires

_MATS = {}
_FONTS = {}
STYLE = {"brique": False}   # style jouet en plastique (mood.style == "brique")
OBJ = {}          # id -> objet racine
SUB = {}          # id.partie -> objet (lumières, textes changeants…)
POS = {}          # id -> (x, y) après les déplacements déjà posés (marches enchaînées)
ROT = {}          # id -> orientation (radians) après les demi-tours déjà posés


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


HOLO = False         # pendant la construction d'un personnage en hologramme (bleu, translucide, à lignes)


def _mat_holo(color):
    """Hologramme : la couleur d'origine vire au cyan, elle éclaire, et des lignes horizontales la découpent."""
    key = ("holo", color)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"m_{len(_MATS)}")
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    r, g, b = rgb(color)
    lum = 0.25 + 0.75 * (0.3 * r + 0.6 * g + 0.1 * b) ** 0.6
    c = (0.03 * lum, 0.55 * lum, 1.0 * lum)
    bsdf.inputs["Base Color"].default_value = (*c, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*c, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.4
    geo, sep = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    onde, alpha = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
    ech = nt.nodes.new("ShaderNodeMath")
    ech.operation, ech.inputs[1].default_value = "MULTIPLY", 62.0      # une ligne tous les 10 cm
    onde.operation = "SINE"
    alpha.inputs["From Min"].default_value, alpha.inputs["From Max"].default_value = -0.5, 0.5
    alpha.inputs["To Min"].default_value, alpha.inputs["To Max"].default_value = 0.42, 0.86
    for a_, b_ in ((geo.outputs["Position"], sep.inputs[0]), (sep.outputs["Z"], ech.inputs[0]),
                   (ech.outputs[0], onde.inputs[0]), (onde.outputs[0], alpha.inputs["Value"]),
                   (alpha.outputs[0], bsdf.inputs["Alpha"])):
        nt.links.new(a_, b_)
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    m.diffuse_color = (*c, 1.0)
    _MATS[key] = m
    return m


def mat(color="#cccccc", rough=0.55, emit=0.0, metal=0.0, alpha=1.0, emit_color=None):
    if HOLO:
        return _mat_holo(color)
    if STYLE["brique"] and emit < 1.0 and alpha >= 1.0 and metal < 0.5:
        rough = min(rough, 0.32)        # plastique brillant
    key = (color, round(rough, 2), round(emit, 2), metal, alpha, emit_color)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"m_{len(_MATS)}")
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    c = rgb(color)
    bsdf.inputs["Base Color"].default_value = (*c, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0:
        ec = rgb(emit_color) if emit_color else c
        bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    if STYLE["brique"] and emit < 1.0 and metal < 0.5 and "nocoat" not in os.environ.get("LBF_MONDE_TEST", ""):
        for k, v in (("Coat Weight", 0.25), ("Coat Roughness", 0.08)):
            try:
                bsdf.inputs[k].default_value = v
            except Exception:
                pass
    m.diffuse_color = (*c, 1.0)
    _MATS[key] = m
    return m


def font(name="ArchivoBlack-Regular.ttf"):
    if name not in _FONTS:
        _FONTS[name] = bpy.data.fonts.load(os.path.join(FONT_DIR, name))
    return _FONTS[name]


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), rot_z=0.0, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.5
    e.location = loc
    e.rotation_euler = (0, 0, math.radians(rot_z))
    return link(e, parent)


def _finish(name, bm, material, loc, rot, parent, smooth):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return link(o, parent)


def box(name, size, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    o = _finish(name, bm, material or mat(), loc, rot, parent, False)
    if bevel > 0:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
    return o


def cyl(name, r, h, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), r2=None, seg=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    return _finish(name, bm, material or mat(), loc, rot, parent, True)


def sphere(name, r, loc=(0, 0, 0), material=None, parent=None, scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    return _finish(name, bm, material or mat(), loc, rot, parent, True)


def torus(name, R, r, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), seg=64, ring=16):
    bm = bmesh.new()
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % ring],
                          rows[i][(j + 1) % ring]))
    return _finish(name, bm, material or mat(), loc, rot, parent, True)


def prism(name, w, h, depth, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0)):
    """Fronton triangulaire (base w, hauteur h, profondeur depth selon Y)."""
    bm = bmesh.new()
    d = depth / 2
    pts = [(-w / 2, 0), (w / 2, 0), (0, h)]
    front = [bm.verts.new((x, -d, z)) for x, z in pts]
    back = [bm.verts.new((x, d, z)) for x, z in pts]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, material or mat(), loc, rot, parent, False)


def text(name, body, size=1.0, loc=(0, 0, 0), material=None, parent=None, rot=(90, 0, 0),
         align="CENTER", extrude=0.02, fontname="ArchivoBlack-Regular.ttf", max_width=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font(fontname)
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.resolution_u = 4        # courbes des lettres : 4 suffit en 1080p (12 par défaut = 3× plus de triangles)
    cu.space_line = 0.85
    if max_width > 0:
        cu.text_boxes[0].width = max_width
    o = bpy.data.objects.new(name, cu)
    o.data.materials.append(material or mat("#FFFDF7"))
    o.location = loc
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return link(o, parent)


def area_light(name, energy, size, loc, target, color="#ffffff", parent=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = rgb(color)
    o = bpy.data.objects.new(name, ld)
    link(o, parent)
    o.location = loc
    look_at(o, Vector(target))
    return o


def point_light(name, energy, loc, color="#ffffff", radius=0.5, parent=None, shadow=True):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    try:
        ld.use_shadow = shadow
    except Exception:
        pass
    ld.color = rgb(color)
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    return link(o, parent)


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def root(p, prefix):
    pid = p.get("id") or f"{prefix}_{len(OBJ)}"
    at = p.get("at", [0, 0, 0])
    if len(at) == 2:
        at = [at[0], at[1], 0]
    r = empty(pid, tuple(at), p.get("rot", 0))
    s = p.get("scale")
    if s:
        r.scale = (s, s, s)
    OBJ[pid] = r
    return pid, r


# --------------------------------------------------------------------------- palette ville

PAL = {
    "ground": "#9DB08A", "asphalt": "#3B3F46", "curb": "#D9D4C7", "marking": "#F4F1E8",
    "sidewalk": "#CFC8BA", "window": "#26313F", "trunk": "#6B4F3A", "leaf": "#5E8C4A",
    "blue": "#1649FF", "white": "#FFFDF7", "red": "#EF233C", "ink": "#111827", "wood": "#B98A5A",
}


# --------------------------------------------------------------------------- constructeurs (catalogue)

def p_ground(p):
    s = p.get("size", 200)
    box("ground", (s, s, 0.2), (0, 0, -0.1), mat(p.get("color", PAL["ground"]), 0.95))


def p_road(p):
    pid, r = root(p, "road")
    a, b = Vector(p["start"] + [0]), Vector(p["end"] + [0])
    w = p.get("width", 6)
    L = (b - a).length
    ang = math.degrees(math.atan2((b - a).y, (b - a).x))
    mid = (a + b) / 2
    body = box(pid + "_asph", (L, w, 0.1), (mid.x, mid.y, 0.02), mat(PAL["asphalt"], 0.9), rot=(0, 0, ang))
    for side in (-1, 1):
        box(pid + f"_walk{side}", (L, 2.2, 0.22), (0, side * (w / 2 + 1.1), 0.0), mat(PAL["sidewalk"], 0.9),
            parent=body)
    dash = box(pid + "_dash", (1.4, 0.18, 0.02), (-L / 2 + 1.5, 0, 0.06), mat(PAL["marking"], 0.6), parent=body)
    arr = dash.modifiers.new("arr", "ARRAY")
    arr.count = max(1, int(L / 3.2))
    arr.relative_offset_displace = (3.2 / 1.4, 0, 0)


def p_roundabout(p):
    pid, r = root(p, "roundabout")
    ro, ri = p.get("radius", 12), p.get("island", 6.5)
    cyl(pid + "_asph", ro, 0.1, (0, 0, 0.03), mat(PAL["asphalt"], 0.9), parent=r, seg=96)
    cyl(pid + "_island", ri, 0.35, (0, 0, 0.15), mat(p.get("island_color", "#7FA36A"), 0.95), parent=r, seg=96)
    torus(pid + "_curb", ri, 0.22, (0, 0, 0.3), mat(PAL["curb"], 0.7), parent=r, seg=96, ring=8)
    torus(pid + "_outer", ro, 0.2, (0, 0, 0.12), mat(PAL["curb"], 0.7), parent=r, seg=128, ring=8)


def p_ring_light(p):
    pid, r = root(p, "ringlight")
    R, h = p.get("radius", 4.0), p.get("height", 6.0)
    emit = p.get("emit", 18.0)
    ring = torus(pid + "_ring", R, 0.42, (0, 0, h + R), mat("#FFFDF7", 0.3, emit, emit_color="#FFF1DC"),
                 parent=r, rot=(90, 0, 0))
    torus(pid + "_housing", R, 0.5, (0, 0.12, h + R), mat("#1A1D24", 0.4), parent=r, rot=(90, 0, 0))
    cyl(pid + "_pole", 0.22, h + 0.4, (0, 0.2, (h + 0.4) / 2), mat("#22252C", 0.4, metal=0.6), parent=r)
    cyl(pid + "_hub", 0.5, 0.6, (0, 0.25, h + R), mat("#22252C", 0.4), parent=r, rot=(90, 0, 0))
    for a in (0, 120, 240):
        leg = box(pid + f"_leg{a}", (3.2, 0.18, 0.18), (0, 0, 0.6), mat("#22252C", 0.4, metal=0.6), parent=r,
                  rot=(0, 15, a))
        leg.location = (math.cos(math.radians(a)) * 1.4, math.sin(math.radians(a)) * 1.4 + 0.2, 0.55)
    # « cellphone » sur le support : le gag du studio
    box(pid + "_phone", (1.1, 0.12, 2.0), (0, -0.25, h + R), mat("#111827", 0.3), parent=r, bevel=0.08)
    box(pid + "_phone_scr", (0.95, 0.02, 1.8), (0, -0.32, h + R), mat("#1649FF", 0.3, 2.0), parent=r)
    SUB[pid + ".ring"] = ring
    lt = point_light(pid + "_lamp", p.get("light_power", 9000), (0, -1.5, h + R), "#FFF1DC", 2.5, parent=r)
    SUB[pid + ".lamp"] = lt


def _windows(prefix, parent, w, h, y, z0, color, cols, rows, win=(1.0, 1.4), side_x=None):
    """Grille de fenêtres via modificateurs Array (peu coûteux)."""
    gx = w / cols
    gz = (h - z0) / rows
    m = mat(color, 0.25, 0.0, 0.2)
    wobj = box(prefix + "_win", (win[0], 0.12, win[1]), (-w / 2 + gx / 2, y, z0 + gz / 2), m, parent=parent)
    a1 = wobj.modifiers.new("cols", "ARRAY")
    a1.count = cols
    a1.relative_offset_displace = (gx / win[0], 0, 0)
    a2 = wobj.modifiers.new("rows", "ARRAY")
    a2.count = rows
    a2.relative_offset_displace = (0, 0, gz / win[1])
    return wobj


def p_building(p):
    pid, r = root(p, "bld")
    w, d, h = p.get("size", [8, 8, 12])
    col = p.get("color", "#E8DCC6")
    box(pid + "_body", (w, d, h), (0, 0, h / 2), mat(col, 0.85), parent=r, bevel=0.06)
    box(pid + "_roof", (w + 0.4, d + 0.4, 0.5), (0, 0, h + 0.25), mat(p.get("roof", "#6E5B52"), 0.8), parent=r)
    cols = max(2, int(w / 2.4))
    rows = max(1, int(h / 3.2))
    _windows(pid, r, w, h - 0.6, -d / 2 - 0.02, 1.0, p.get("window", PAL["window"]), cols, rows)
    if p.get("sign"):
        s = p["sign"]
        box(pid + "_signbg", (min(w * 0.8, len(s) * 0.75 + 1), 0.2, 1.3), (0, -d / 2 - 0.15, 3.6),
            mat(p.get("sign_bg", PAL["blue"]), 0.5), parent=r)
        text(pid + "_sign", s, 0.8, (0, -d / 2 - 0.3, 3.6), mat(PAL["white"], 0.4, 1.5), parent=r)


def _facade(prefix, parent, w, h, color, style, loc_y=0.0):
    f = empty(prefix, (0, loc_y, 0), 0, parent)
    m = mat(color, 0.8)
    box(prefix + "_slab", (w, 0.5, h), (0, 0, h / 2), m, parent=f)
    trim = mat(PAL["white"] if style != "modern" else "#9FB6C8", 0.6)
    if style in ("classic", "mairie"):
        n = max(4, int(w / 3))
        for i in range(n):
            x = -w / 2 + 1.5 + i * (w - 3) / (n - 1)
            cyl(prefix + f"_col{i}", 0.42, h * 0.62, (x, -0.9, h * 0.31 + 0.6), trim, parent=f)
        box(prefix + "_steps", (w * 0.8, 2.4, 0.6), (0, -1.2, 0.3), mat("#D8D2C4", 0.8), parent=f)
        box(prefix + "_entab", (w + 0.6, 2.0, 1.0), (0, -0.7, h * 0.62 + 1.1), trim, parent=f)
        prism(prefix + "_ped", w + 0.6, 2.6, 1.6, (0, -0.6, h * 0.62 + 1.6), trim, parent=f)
        box(prefix + "_door", (2.6, 0.2, 4.2), (0, -0.3, 2.7), mat("#5A3D2B", 0.6), parent=f)
    elif style == "modern":
        box(prefix + "_glass", (w * 0.9, 0.2, h * 0.9), (0, -0.3, h * 0.48), mat("#7FB3D9", 0.08, metal=0.3),
            parent=f)
    elif style == "castle":
        for i in range(int(w / 1.6)):
            box(prefix + f"_cren{i}", (0.8, 0.5, 0.9), (-w / 2 + 0.4 + i * 1.6, 0, h + 0.45), m, parent=f)
        box(prefix + "_gate", (3.0, 0.2, 4.0), (0, -0.3, 2.0), mat("#2E2620", 0.8), parent=f)
    elif style == "beach":
        box(prefix + "_sky", (w * 0.96, 0.2, h * 0.55), (0, -0.3, h * 0.6), mat("#7EC8F2", 0.5, 0.4), parent=f)
        sphere(prefix + "_sun", 1.6, (w * 0.25, -0.45, h * 0.75), mat("#FFD45C", 0.4, 3.0), parent=f,
               scale=(1, 0.2, 1))
    elif style == "factory":
        for i in range(3):
            cyl(prefix + f"_chim{i}", 0.6, 4, (-w / 3 + i * w / 3, 0, h + 2), mat("#7B6E66", 0.8), parent=f)
    else:
        _windows(prefix, f, w, h - 0.6, -0.27, 1.0, PAL["window"], max(2, int(w / 2.6)), max(1, int(h / 3.4)))
    return f


def p_facade_set(p):
    """Façade de cinéma : plate, tenue par des étais à l'arrière (révélée en orbite)."""
    pid, r = root(p, "facade")
    w, h = p.get("width", 18), p.get("height", 11)
    _facade(pid + "_main", r, w, h, p.get("color", "#F1E6D2"), p.get("style", "mairie"))
    if p.get("label"):
        text(pid + "_label", p["label"], 1.15, (0, -1.75, h * 0.62 + 1.1), mat(PAL["ink"], 0.5), parent=r)
    if p.get("struts", True):
        wood = mat(PAL["wood"], 0.85)
        for i, x in enumerate([-w / 2 + 1, -w / 4, 0, w / 4, w / 2 - 1]):
            L = h * 0.95
            box(pid + f"_strut{i}", (0.3, 0.3, L), (x, 0.3 + L * 0.35, L * 0.45), wood, parent=r, rot=(-38, 0, 0))
            box(pid + f"_sand{i}", (0.9, 0.7, 0.45), (x, 0.3 + L * 0.7, 0.22), mat("#C8B27A", 0.95), parent=r)
        box(pid + "_back", (w, 0.12, h), (0, 0.32, h / 2), mat("#B9A68A", 0.95), parent=r)


def p_facade_row(p):
    """Rangée de façades interchangeables derrière la première (« douze arrière-plans »)."""
    pid, r = root(p, "frow")
    styles = p.get("styles", ["classic", "modern", "castle", "beach", "factory", "plain"])
    colors = p.get("colors", ["#F4D6C6", "#D6E4F0", "#CFC6B4", "#FCE8B2", "#C9D9C1", "#E9C9D9"])
    n = p.get("count", 11)
    sp = p.get("spacing", 2.2)
    for i in range(n):
        f = _facade(pid + f"_{i}", r, p.get("width", 18) - (i % 3) * 0.6, p.get("height", 11) + (i % 4) * 0.8,
                    colors[i % len(colors)], styles[i % len(styles)], loc_y=i * sp)
        f.location.x = ((i % 2) * 2 - 1) * 0.35 * (i % 3)
        wood = mat(PAL["wood"], 0.85)
        for x in (-6, 6):
            box(pid + f"_{i}_st{x}", (0.25, 0.25, 7), (x, 1.6, 3.2), wood, parent=f, rot=(-34, 0, 0))


def p_studio_light(p):
    pid, r = root(p, "studio")
    h = p.get("height", 3.2)
    metal = mat("#22252C", 0.4, metal=0.6)
    for a in (0, 120, 240):
        leg = box(pid + f"_leg{a}", (0.08, 0.08, h * 0.75), (0, 0, h * 0.33), metal, parent=r, rot=(18, 0, a))
        leg.location = (math.sin(math.radians(a)) * 0.45, -math.cos(math.radians(a)) * 0.45, h * 0.33)
    cyl(pid + "_mast", 0.06, h, (0, 0, h / 2), metal, parent=r)
    head = empty(pid + "_head", (0, 0, h), 0, r)
    box(pid + "_box", (1.4, 0.9, 1.4), (0, 0, 0), mat("#15171C", 0.5), parent=head)
    box(pid + "_diff", (1.3, 0.05, 1.3), (0, -0.47, 0), mat("#FFFFFF", 0.3, 12.0), parent=head)
    if "target" in p:
        tgt = Vector(p["target"])
        wp = r.matrix_world @ Vector((0, 0, h)) if r.parent else Vector(r.location) + Vector((0, 0, h))
        d = tgt - wp
        head.rotation_euler = (0, 0, math.atan2(d.x, -d.y) - r.rotation_euler.z)
        area_light(pid + "_light", p.get("power", 600), 1.4, (wp.x, wp.y, wp.z), p["target"], "#FFF6EA")


def p_tripod_camera(p):
    pid, r = root(p, "tcam")
    metal = mat("#22252C", 0.4, metal=0.6)
    for a in (0, 120, 240):
        leg = box(pid + f"_leg{a}", (0.07, 0.07, 1.7), (0, 0, 0.75), metal, parent=r, rot=(15, 0, a))
        leg.location = (math.sin(math.radians(a)) * 0.3, -math.cos(math.radians(a)) * 0.3, 0.75)
    box(pid + "_body", (0.7, 1.0, 0.6), (0, 0, 1.75), mat("#1A1C22", 0.4), parent=r, bevel=0.05)
    cyl(pid + "_lens", 0.22, 0.6, (0, -0.75, 1.75), mat("#0D0F12", 0.2), parent=r, rot=(90, 0, 0))
    sphere(pid + "_rec", 0.07, (0.25, -0.5, 2.05), mat(PAL["red"], 0.3, 6.0), parent=r)


def p_sign(p):
    pid, r = root(p, "sign")
    w, h = p.get("w", 6), p.get("h", 3)
    z = p.get("z", 3.5)
    if p.get("posts", True):
        for x in (-w / 2 + 0.3, w / 2 - 0.3):
            cyl(pid + f"_post{x}", 0.1, z, (x, 0.05, z / 2), mat("#5B6068", 0.5, metal=0.5), parent=r)
    box(pid + "_panel", (w, 0.2, h), (0, 0, z + h / 2 - 0.4), mat(p.get("bg", PAL["blue"]), 0.5), parent=r)
    box(pid + "_frame", (w + 0.2, 0.15, h + 0.2), (0, 0.06, z + h / 2 - 0.4), mat(PAL["white"], 0.5), parent=r)
    lines = p.get("lines", [])
    n = len(lines)
    for i, ln in enumerate(lines):
        variants = ln.get("variants")
        zz = z + h / 2 - 0.4 + (n - 1) * 0.5 * ln.get("size", 0.6) * 1.4 - i * ln.get("size", 0.6) * 1.4
        m = mat(ln.get("color", PAL["white"]), 0.4, ln.get("emit", 1.2))
        if variants:
            for k, v in enumerate(variants):
                t = text(pid + f"_l{i}_v{k}", v, ln.get("size", 0.6), (0, -0.16, zz), m, parent=r,
                         align=ln.get("align", "CENTER"))
                if ln.get("align") == "LEFT":
                    t.location.x = -w / 2 + 0.4
                SUB[f"{pid}.l{i}.v{k}"] = t
                if k > 0:
                    t.hide_render = True
        else:
            t = text(pid + f"_l{i}", ln["text"], ln.get("size", 0.6), (0, -0.16, zz), m, parent=r)
            SUB[f"{pid}.l{i}"] = t


def p_car(p, parent=None):
    pid = p.get("id") or f"car_{len(OBJ)}"
    at = p.get("at", [0, 0, 0])
    r = empty(pid, (at[0], at[1], at[2] if len(at) > 2 else 0), p.get("rot", 0), parent)
    OBJ[pid] = r
    col = p.get("color", PAL["red"])
    box(pid + "_body", (3.8, 1.8, 0.9), (0, 0, 0.75), mat(col, 0.3, metal=0.2), parent=r, bevel=0.25)
    if p.get("open") or p.get("driver"):
        box(pid + "_wind", (0.1, 1.5, 0.32), (0.75, 0, 1.32), mat("#9ED0F5", 0.1, alpha=0.55), parent=r, rot=(0, -25, 0))
        box(pid + "_seat", (0.5, 1.2, 0.9), (-0.75, 0, 1.35), mat("#3B3F46", 0.7), parent=r)
        if p.get("driver"):
            d = dict(p["driver"])
            d.update(id=pid + "_drv", at=[-0.45, 0.35, 0.55], rot=90, seated=True, scale=d.get("scale", 0.62))
            p_char(d, parent=r)
    else:
        box(pid + "_cab", (2.0, 1.6, 0.8), (-0.2, 0, 1.45), mat(col, 0.3, metal=0.2), parent=r, bevel=0.25)
        box(pid + "_glass", (2.05, 1.62, 0.55), (-0.2, 0, 1.5), mat("#1D2733", 0.1, metal=0.4), parent=r, bevel=0.2)
    for x in (-1.25, 1.25):
        for y in (-0.9, 0.9):
            cyl(pid + f"_w{x}{y}", 0.42, 0.35, (x, y, 0.42), mat("#16181C", 0.8), parent=r, rot=(90, 0, 0))
    for y in (-0.55, 0.55):
        sphere(pid + f"_hl{y}", 0.15, (1.9, y, 0.85), mat("#FFF4D6", 0.3, 4.0), parent=r)
    if p.get("gps"):
        g = p["gps"]
        dev = empty(pid + "_gps", (0.4, 0, 2.05), 0, r)
        box(pid + "_gps_body", (0.14, 1.6, 1.0), (0, 0, 0.5), mat("#111827", 0.3), parent=dev, bevel=0.05)
        cyl(pid + "_gps_arm", 0.05, 0.4, (0.05, 0, -0.05), mat("#111827", 0.3), parent=dev)
        box(pid + "_gps_scr", (0.02, 1.45, 0.85), (-0.075, 0, 0.5), mat("#0E2A88", 0.3, 1.2), parent=dev)
        for k, v in enumerate(g.get("variants", [])):
            t = text(pid + f"_gps_t{k}", v, 0.2, (-0.09, 0, 0.5), mat(PAL["white"], 0.3, 2.5), parent=dev,
                     rot=(90, 0, -90), extrude=0.0, max_width=0.0)
            SUB[f"{pid}.gps.v{k}"] = t
            if k > 0:
                t.hide_render = True
        SUB[pid + ".gps"] = dev
    return r


def p_car_orbit(p):
    """Voitures qui tournent autour d'un centre (rond-point sans sortie)."""
    pid = p.get("id", "orbit")
    c = p.get("center", [0, 0])
    rad = p.get("radius", 9.5)
    n = p.get("count", 6)
    colors = p.get("colors", ["#EF233C", "#FFFDF7", "#1649FF", "#F2B134", "#2E8B57", "#8E9AAF"])
    period = p.get("period", 14.0)
    for i in range(n):
        pv = empty(f"{pid}_pv{i}", (c[0], c[1], 0.05), 360.0 * i / n)
        OBJ[f"{pid}_pv{i}"] = pv
        cp = {"id": f"{pid}_car{i}", "at": [rad, 0, 0], "rot": 90, "color": colors[i % len(colors)]}
        if i == p.get("hero_index", 0) and p.get("hero_gps"):
            cp["gps"] = p["hero_gps"]
        if i == p.get("hero_index", 0) and p.get("hero_driver"):
            cp["driver"] = p["hero_driver"]
        p_car(cp, parent=pv)
        pv["orbit_period"] = period
    OBJ[pid] = OBJ[f"{pid}_pv0"]


def p_tree(p):
    pid, r = root(p, "tree")
    h = p.get("height", 4)
    cyl(pid + "_trunk", 0.22, h * 0.45, (0, 0, h * 0.22), mat(PAL["trunk"], 0.9), parent=r)
    sphere(pid + "_crown", h * 0.32, (0, 0, h * 0.62), mat(p.get("color", PAL["leaf"]), 0.9), parent=r,
           scale=(1, 1, 1.15))


def p_lamp(p):
    pid, r = root(p, "lamp")
    cyl(pid + "_pole", 0.09, 4.5, (0, 0, 2.25), mat("#2B2F36", 0.5, metal=0.5), parent=r)
    sphere(pid + "_bulb", 0.3, (0, 0, 4.6), mat("#FFF1C9", 0.3, 5.0), parent=r)


def p_bench(p):
    pid, r = root(p, "bench")
    w = mat(PAL["wood"], 0.8)
    box(pid + "_seat", (2.2, 0.6, 0.12), (0, 0, 0.55), w, parent=r)
    box(pid + "_back", (2.2, 0.1, 0.5), (0, 0.28, 0.9), w, parent=r)
    for x in (-0.9, 0.9):
        box(pid + f"_leg{x}", (0.1, 0.5, 0.55), (x, 0, 0.27), mat("#2B2F36", 0.5), parent=r)


def p_bin(p):
    pid, r = root(p, "bin")
    cyl(pid + "_b", 0.35, 0.9, (0, 0, 0.45), mat(p.get("color", "#2E7D4F"), 0.6), parent=r)


def p_person(p):
    pid, r = root(p, "person")
    c = p.get("color", "#E0A458")
    cyl(pid + "_body", 0.33, 1.1, (0, 0, 0.75), mat(c, 0.7), parent=r, r2=0.26)
    sphere(pid + "_head", 0.3, (0, 0, 1.6), mat(p.get("skin", "#F1D3B3"), 0.7), parent=r)


def p_tshirt(p, parent=None):
    pid = p.get("id") or f"tee_{len(OBJ)}"
    at = p.get("at", [0, 0, 0])
    r = empty(pid, tuple(at if len(at) == 3 else at + [0]), p.get("rot", 0), parent)
    OBJ[pid] = r
    s = p.get("scale", 1.0)
    r.scale = (s, s, s)
    col = p.get("color", "#111827")
    m = mat(col, 0.9)
    box(pid + "_torso", (2.0, 0.25, 2.4), (0, 0, 0), m, parent=r, bevel=0.12)
    for side in (-1, 1):
        box(pid + f"_sl{side}", (0.9, 0.24, 0.8), (side * 1.25, 0, 0.75), m, parent=r, rot=(0, side * -28, 0),
            bevel=0.1)
    box(pid + "_collar", (0.7, 0.27, 0.12), (0, 0, 1.15), mat("#000000" if col != "#111827" else "#2A2F3A", 0.8),
        parent=r)
    lines = p.get("lines", ["LE PAYS BUGUE.", "MOI AUSSI."])
    tc = p.get("text_color", PAL["white"] if col in ("#111827", "#1649FF") else PAL["blue"])
    for i, ln in enumerate(lines):
        accent = (i == len(lines) - 1) and p.get("accent_last", True)
        text(pid + f"_t{i}", ln, 0.27, (0, -0.14, 0.45 - i * 0.38),
             mat(PAL["red"] if accent else tc, 0.6), parent=r, extrude=0.0, fontname="Anton-Regular.ttf")
    return r


def p_mascot(p):
    """Mascotte récurrente : coq blasé stylisé (blanc, crête et barbillon rouges)."""
    pid, r = root(p, "mascot")
    white = mat("#FFFDF7", 0.6)
    red = mat(PAL["red"], 0.5)
    sphere(pid + "_body", 1.0, (0, 0, 1.6), white, parent=r, scale=(0.9, 0.8, 1.1))
    sphere(pid + "_head", 0.62, (0, -0.25, 3.0), white, parent=r)
    for i, (x, z, s) in enumerate([(-0.25, 3.62, 0.24), (0.0, 3.72, 0.28), (0.25, 3.6, 0.22)]):
        sphere(pid + f"_comb{i}", s, (x * 0.6, -0.15 + x, z), red, parent=r, scale=(0.6, 1, 1.2))
    cyl(pid + "_beak", 0.2, 0.45, (0, -0.95, 2.95), mat("#F2B134", 0.5), parent=r, rot=(90, 0, 0), r2=0.0)
    sphere(pid + "_wattle", 0.16, (0, -0.8, 2.62), red, parent=r, scale=(0.7, 0.7, 1.3))
    for x in (-0.33, 0.33):
        sphere(pid + f"_eye{x}", 0.13, (x, -0.72, 3.12), mat("#FFFFFF", 0.3), parent=r)
        sphere(pid + f"_pupil{x}", 0.065, (x, -0.83, 3.1), mat(PAL["blue"], 0.3), parent=r)
        box(pid + f"_lid{x}", (0.3, 0.12, 0.1), (x, -0.78, 3.2), white, parent=r)  # paupière blasée
    for x in (-0.35, 0.35):
        cyl(pid + f"_leg{x}", 0.08, 0.8, (x, 0, 0.4), mat("#F2B134", 0.5), parent=r)
    for i, a in enumerate((-30, 0, 30)):
        box(pid + f"_tail{i}", (0.25, 1.2, 0.25), (math.sin(math.radians(a)) * 0.4, 0.9, 2.2), mat(PAL["blue"], 0.5),
            parent=r, rot=(-35, a, 0))
    if p.get("shirt"):
        sh = dict(p["shirt"])
        sh["id"] = pid + "_shirt"
        sh["at"] = [0, -0.86, 1.55]
        sh["scale"] = 0.62
        p_tshirt(sh, parent=r)


def p_shop(p):
    pid, r = root(p, "shop")
    w, d, h = p.get("size", [10, 7, 6])
    box(pid + "_body", (w, d, h), (0, 0, h / 2), mat(p.get("color", "#F3EBDD"), 0.8), parent=r, bevel=0.05)
    box(pid + "_win", (w * 0.8, 0.1, h * 0.55), (0, -d / 2 - 0.01, h * 0.42), mat("#26313F", 0.2), parent=r)
    # vitrine extérieure (estrade devant la baie) : les produits y sont visibles de la rue
    box(pid + "_floor", (w * 0.85, 3.0, 0.9), (0, -d / 2 - 1.6, 0.45), mat("#E9E1D3", 0.6), parent=r, bevel=0.05)
    # store tricolore
    for i, c in enumerate([PAL["blue"], PAL["white"], PAL["red"]] * 3):
        box(pid + f"_aw{i}", (w / 9, 1.6, 0.12), (-w / 2 + w / 18 + i * w / 9, -d / 2 - 0.8, h * 0.78),
            mat(c, 0.7), parent=r, rot=(-18, 0, 0))
    av = 1.75 if p.get("enseigne_avant") else 0.0     # accrochée devant le store : lisible vue de la rue
    ls = w * (0.56 if av else 0.7)
    zs = h - (1.35 if av else 0.7)          # vue de la rue : plus basse, sous le bandeau de contexte à l'écran
    box(pid + "_signbg", (ls, 0.2, 1.1), (0, -d / 2 - 0.12 - av, zs), mat("#101B3A" if av else PAL["blue"], 0.6), parent=r)
    nm = str(p.get("name", "BOUTIQUE"))
    text(pid + "_sign", nm, min(0.75, (ls - 0.4) / (0.72 * max(1, len(nm)))), (0, -d / 2 - 0.25 - av, zs),
         mat("#FFD23F" if av else PAL["white"], 0.4, 1.5), parent=r)
    area_light(pid + "_inner", 900, 4, (r.location.x, r.location.y - d / 2 - 3, h * 0.9),
               (r.location.x, r.location.y - d / 2 + 0.5, 1.5), "#FFF3E0")


def p_text3d(p):
    pid, r = root(p, "txt")
    t = text(pid + "_t", p["text"], p.get("size", 1.0), (0, 0, 0), mat(p.get("color", PAL["white"]), 0.4,
             p.get("emit", 0.0)), parent=r, rot=tuple(p.get("trot", [90, 0, 0])), extrude=p.get("extrude", 0.05))
    SUB[pid + ".t"] = t


def p_tribune(p):
    pid, r = root(p, "tribune")
    box(pid + "_desk", (1.6, 1.0, 1.3), (0, 0, 0.65), mat(p.get("color", "#7A1E2C"), 0.6), parent=r, bevel=0.05)
    box(pid + "_top", (1.8, 1.1, 0.1), (0, 0, 1.35), mat(PAL["wood"], 0.6), parent=r)
    cyl(pid + "_mic", 0.03, 0.6, (0.62, -0.2, 1.65), mat("#22252C", 0.4), parent=r, rot=(20, 0, 0))
    if p.get("label"):   # plaque « MAIRE » sur la face avant (format v6)
        box(pid + "_plq", (1.3, 0.04, 0.42), (0, -0.52, 0.9), mat("#FFFDF7", 0.5), parent=r)
        text(pid + "_lab", p["label"], 0.26, (0, -0.55, 0.9), mat("#111827", 0.5), parent=r)


def p_traffic_light(p):
    pid, r = root(p, "feu")
    cyl(pid + "_pole", 0.1, 3.6, (0, 0, 1.8), mat("#2B2F36", 0.5), parent=r)
    box(pid + "_box", (0.6, 0.5, 1.7), (0, 0, 4.2), mat("#1A1C22", 0.5), parent=r)
    for i, c in enumerate(p.get("lamps", ["#EF233C", "#F2B134", "#2ECC71"])):
        sphere(pid + f"_l{i}", 0.2, (0, -0.26, 4.75 - i * 0.55), mat(c, 0.3, p.get("emits", [6, 0, 6])[i]), parent=r)


def p_form_stack(p):
    pid, r = root(p, "forms")
    n = p.get("count", 30)
    for i in range(n):
        box(pid + f"_f{i}", (0.9, 1.2, 0.04), (math.sin(i) * 0.05, 0, 0.02 + i * 0.05), mat("#FBFAF5", 0.9),
            parent=r, rot=(0, 0, (i * 7) % 11 - 5))


def p_column(p):
    pid, r = root(p, "col")
    cyl(pid + "_c", p.get("r", 0.5), p.get("h", 5), (0, 0, p.get("h", 5) / 2), mat(PAL["white"], 0.6), parent=r)


def p_fountain(p):
    pid, r = root(p, "fountain")
    cyl(pid + "_basin", 2.2, 0.6, (0, 0, 0.3), mat("#CFC8BA", 0.7), parent=r)
    cyl(pid + "_water", 2.0, 0.1, (0, 0, 0.58), mat("#7FB3D9", 0.05, 0.3), parent=r)


def insecable(s):
    """« 40 000 », « 0 ? » et « 20 € » ne se coupent jamais en fin de ligne (25/12 : « MANIF : 40 / 000 OU 0 ? »)."""
    import re as _re
    s = " ".join(str(s).split())
    s = _re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", s)
    return _re.sub(r" (?=[:;?!»%€])", "\u00a0", s)


def _wrap(s, n=14):
    words, lines, cur = [w for w in insecable(s).split(" ") if w], [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:4]).replace("\u00a0", " ")


def p_screen(p):
    """Écran géant sur poteau ; texte émissif (variants possibles)."""
    pid, r = root(p, "screen")
    w, h, z = p.get("w", 7), p.get("h", 4), p.get("z", 4)
    cyl(pid + "_post", 0.18, z, (0, 0.3, z / 2), mat("#2B2F36", 0.5, metal=0.5), parent=r)
    box(pid + "_frame", (w + 0.4, 0.4, h + 0.4), (0, 0.1, z + h / 2), mat("#111827", 0.4), parent=r, bevel=0.08)
    box(pid + "_scr", (w, 0.05, h), (0, -0.12, z + h / 2), mat(p.get("bg", "#0E2A88"), 0.3, 1.0), parent=r)
    variants = p.get("variants") or [p.get("text", "")]
    size = p.get("size", min(0.9, w / 9.5))
    for k, v in enumerate(variants):
        t = text(pid + f"_t{k}", _wrap(v, p.get("wrap", 16)), size, (0, -0.2, z + h / 2),
                 mat(p.get("color", PAL["white"]), 0.3, 2.5), parent=r, extrude=0.0)
        SUB[f"{pid}.v{k}"] = t
        if k > 0:
            t.hide_render = True


def p_banner(p):
    """Ruban/banderole tendu entre deux poteaux, tricolore par défaut, texte optionnel."""
    pid, r = root(p, "banner")
    w, z = p.get("w", 6), p.get("z", 0.9)
    for x in (-w / 2, w / 2):
        cyl(pid + f"_p{x}", 0.07, z + 0.3, (x, 0, (z + 0.3) / 2), mat("#C9A227", 0.3, metal=0.8), parent=r)
    cols = p.get("colors", [PAL["blue"], PAL["white"], PAL["red"]])
    hh = p.get("h", 0.3)
    for i, c in enumerate(cols):
        box(pid + f"_s{i}", (w, 0.04, hh / len(cols)), (0, 0, z + hh / 2 - (i + 0.5) * hh / len(cols)),
            mat(c, 0.7), parent=r)
    if p.get("text"):
        text(pid + "_t", p["text"], hh * 0.6, (0, -0.06, z), mat(PAL["ink"], 0.5), parent=r, extrude=0.0)


def p_lift_tribune(p):
    """Cabine d'ascenseur devenue tribune : plateforme qui monte (événement « move » sur <id>_plat)."""
    pid, r = root(p, "lift")
    for x in (-1.6, 1.6):
        box(pid + f"_rail{x}", (0.25, 0.25, 9), (x, 0.8, 4.5), mat("#8E9AAF", 0.4, metal=0.6), parent=r)
    plat = empty(pid + "_plat", (0, 0, 0), 0, r)
    OBJ[pid + "_plat"] = plat
    box(pid + "_floor", (3.0, 2.4, 0.3), (0, 0, 0.15), mat("#3B3F46", 0.6), parent=plat)
    for x in (-1.45, 1.45):
        box(pid + f"_wall{x}", (0.1, 2.4, 2.6), (x, 0, 1.6), mat("#C9CED6", 0.3, metal=0.5), parent=plat)
    box(pid + "_desk", (1.6, 0.8, 1.2), (0, -0.6, 0.9), mat(p.get("color", "#7A1E2C"), 0.6), parent=plat)
    cyl(pid + "_mic", 0.03, 0.6, (0, -0.8, 1.75), mat("#22252C", 0.4), parent=plat, rot=(20, 0, 0))
    box(pid + "_drape", (3.0, 0.1, 1.0), (0, -1.25, 0.6), mat(PAL["red"], 0.8), parent=plat)


def p_bus(p):
    pid, r = root(p, "bus")
    col = p.get("color", PAL["blue"])
    box(pid + "_body", (10, 2.6, 2.8), (0, 0, 1.9), mat(col, 0.35, metal=0.1), parent=r, bevel=0.3)
    box(pid + "_glass", (9.4, 2.62, 1.0), (0, 0, 2.4), mat("#1D2733", 0.1, metal=0.4), parent=r, bevel=0.2)
    for x in (-3.3, 3.3):
        for y in (-1.3, 1.3):
            cyl(pid + f"_w{x}{y}", 0.55, 0.4, (x, y, 0.55), mat("#16181C", 0.8), parent=r, rot=(90, 0, 0))
    if p.get("text"):
        box(pid + "_dbg", (0.1, 2.0, 0.5), (5.02, 0, 3.0), mat("#111827", 0.4), parent=r)
        text(pid + "_dest", p["text"], 0.3, (5.1, 0, 3.0), mat("#F2B134", 0.3, 3.0), parent=r, rot=(90, 0, 90),
             extrude=0.0)


def p_router_lectern(p):
    pid, r = root(p, "router")
    w = mat("#6B4F3A", 0.7)
    box(pid + "_foot", (0.9, 0.9, 0.12), (0, 0, 0.06), w, parent=r)
    cyl(pid + "_col", 0.12, 1.1, (0, 0, 0.65), w, parent=r)
    box(pid + "_top", (1.3, 0.9, 0.1), (0, 0, 1.25), w, parent=r, rot=(-20, 0, 0))
    box(pid + "_router", (0.8, 0.5, 0.18), (0, 0.05, 1.42), mat("#F4F1E8", 0.4), parent=r, rot=(-20, 0, 0))
    for x in (-0.3, 0.3):
        cyl(pid + f"_ant{x}", 0.03, 0.6, (x, 0.2, 1.8), mat("#22252C", 0.4), parent=r)
    sphere(pid + "_led", 0.04, (0.25, -0.2, 1.5), mat("#2ECC71", 0.3, 6), parent=r)


def p_gps(p):
    """GPS géant sur pied (texte variable)."""
    pp = dict(p)
    pp.setdefault("w", 3.2)
    pp.setdefault("h", 2.0)
    pp.setdefault("z", 1.6)
    pp.setdefault("bg", "#0E2A88")
    p_screen(pp)


def p_table(p):
    pid, r = root(p, "table")
    w, d = p.get("w", 4), p.get("d", 1.6)
    box(pid + "_top", (w, d, 0.12), (0, 0, 0.9), mat(p.get("color", PAL["wood"]), 0.6), parent=r)
    for x in (-w / 2 + 0.2, w / 2 - 0.2):
        for y in (-d / 2 + 0.2, d / 2 - 0.2):
            box(pid + f"_l{x}{y}", (0.1, 0.1, 0.9), (x, y, 0.45), mat("#2B2F36", 0.5), parent=r)


def p_scroll(p):
    pid, r = root(p, "scroll")
    L = p.get("length", 3)
    box(pid + "_paper", (1.4, 0.03, L), (0, 0, L / 2 + 0.3), mat("#EAD9B0", 0.9), parent=r)
    for z in (0.3, L + 0.3):
        cyl(pid + f"_rod{z}", 0.09, 1.7, (0, 0, z), mat("#6B4F3A", 0.6), parent=r, rot=(0, 90, 0))
    if p.get("text"):
        text(pid + "_t", _wrap(p["text"], 12), 0.16, (0, -0.03, L / 2 + 0.3), mat("#3A2A1A", 0.8), parent=r,
             extrude=0.0, fontname="Anton-Regular.ttf")


def p_arch(p):
    """Arche gonflable d'inauguration."""
    pid, r = root(p, "arch")
    R = p.get("radius", 4)
    # moitié basse enterrée sous le sol : seule l'arche est visible
    torus(pid + "_a", R, 0.5, (0, 0, 0), mat(p.get("color", PAL["blue"]), 0.5), parent=r, rot=(90, 0, 0))
    if p.get("text"):
        text(pid + "_t", p["text"], 0.55, (0, -0.6, R + 0.2), mat(PAL["white"], 0.4, 1.0), parent=r)


# --------------------------------------------------------------------------- personnages cubiques (v2)

FACE_DIR = os.path.join(ROOT, "assets", "faces")
_FACE_MATS = {}


def face_mat(expr, iris="brun"):
    key = (expr, iris)
    if key in _FACE_MATS:
        return _FACE_MATS[key]
    path = os.path.join(FACE_DIR, f"{expr}_{iris}.png")
    if not os.path.exists(path):
        raise ValueError(f"Visage inconnu : {expr}")
    m = bpy.data.materials.new(f"face_{expr}_{iris}")
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.8
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    _FACE_MATS[key] = m
    return m


def quad(name, w, h, loc, material, parent, rot=(90, 0, 0)):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")  # sans couche UV, la texture du visage n'est pas plaquée
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= h
    return _finish(name, bm, material, loc, rot, parent, False)


HAIR = {
    "court": [((1.0, 1.0, 0.28), (0, 0.02, 0.62))],
    "plaque": [((1.04, 1.04, 0.22), (0, 0.04, 0.6)), ((1.04, 0.12, 0.42), (0, 0.5, 0.36))],
    "meche": [((1.0, 1.0, 0.26), (0, 0.02, 0.62)), ((0.55, 0.3, 0.2), (-0.18, -0.42, 0.62))],
    "herisse": [((1.0, 1.0, 0.2), (0, 0.02, 0.6))] + [((0.24, 0.24, 0.34), (x, y, 0.82))
                                                       for x in (-0.3, 0.05, 0.32) for y in (-0.25, 0.2)],
    "long": [((1.06, 1.06, 0.26), (0, 0.03, 0.6)), ((1.06, 0.3, 1.05), (0, 0.42, 0.1)),
             ((0.16, 0.9, 0.9), (-0.52, 0.05, 0.16)), ((0.16, 0.9, 0.9), (0.52, 0.05, 0.16))],
    "chignon": [((1.0, 1.0, 0.24), (0, 0.03, 0.6))],
    "chauve_cotes": [((0.12, 0.7, 0.4), (-0.52, 0.1, 0.1)), ((0.12, 0.7, 0.4), (0.52, 0.1, 0.1))],
    "casquette": [((1.04, 1.04, 0.3), (0, 0.02, 0.64)), ((0.9, 0.5, 0.08), (0, -0.7, 0.52))],
    "beret": [((1.15, 1.15, 0.2), (0.08, 0.02, 0.66))],
}
HELD = {}


def held_prop(kind, pid, r, sign_text=None):
    """Objets tenus, placés dans le repère du personnage (face vers -Y), bras droit tendu vers l'avant."""
    if kind == "ring_light":
        torus(pid + "_rl", 0.34, 0.06, (1.05, -1.35, 2.95), mat("#FFFDF7", 0.3, 16.0, emit_color="#FFF1DC"), r,
              rot=(90, 0, 0), seg=40, ring=8)
        box(pid + "_rlphone", (0.18, 0.04, 0.32), (1.05, -1.35, 2.95), mat("#111827", 0.3), r)
        cyl(pid + "_rlstick", 0.03, 0.85, (0.85, -1.15, 2.45), mat("#22252C", 0.4), r, rot=(-25, 20, 0))
        point_light(pid + "_rlp", 45, (0.8, -1.1, 2.85), "#FFF1DC", 0.3, parent=r, shadow=False)
    elif kind == "phone":
        box(pid + "_ph", (0.32, 0.06, 0.58), (0.55, -1.15, 2.2), mat("#111827", 0.3), r, rot=(15, 0, 0))
        box(pid + "_phs", (0.28, 0.02, 0.52), (0.55, -1.12, 2.2), mat("#3B82F6", 0.3, 2.0), r, rot=(15, 0, 0))
    elif kind == "baguette":
        cyl(pid + "_bg", 0.1, 1.5, (0.55, -1.0, 1.95), mat("#D9A55B", 0.8), r, rot=(0, 90, 20))
    elif kind == "verre":
        cyl(pid + "_gl", 0.16, 0.42, (0.62, -1.0, 2.05), mat("#BFE3B4", 0.1, alpha=0.7), r)
    elif kind == "micro":
        cyl(pid + "_mic", 0.05, 0.45, (0.55, -0.95, 2.15), mat("#22252C", 0.4), r, rot=(-30, 0, 0))
        sphere(pid + "_mich", 0.11, (0.55, -1.08, 2.37), mat("#5B6068", 0.5), r)
    elif kind == "matcha":      # gobelet vert, couvercle, paille
        cyl(pid + "_mt", 0.15, 0.45, (0.62, -1.0, 2.05), mat("#9BC46B", 0.5), r, r2=0.12)
        cyl(pid + "_mtl", 0.16, 0.05, (0.62, -1.0, 2.3), mat("#FFFDF7", 0.4), r)
        cyl(pid + "_mtp", 0.02, 0.35, (0.66, -1.0, 2.45), mat("#2E8B57", 0.4), r, rot=(0, 12, 0))
    elif kind == "brosse_a_dents":
        box(pid + "_bd", (0.07, 0.07, 0.8), (0.55, -1.05, 2.25), mat(PAL["blue"], 0.4), r, rot=(20, 0, 0))
        box(pid + "_bdp", (0.08, 0.12, 0.16), (0.55, -1.2, 2.62), mat("#FFFDF7", 0.6), r, rot=(20, 0, 0))
    elif kind == "billets":
        for i in range(3):
            box(pid + f"_bl{i}", (0.6, 0.02, 0.3), (0.6, -1.0 - i * 0.03, 2.1 + i * 0.04), mat("#7BC47F", 0.7), r,
                rot=(15, 0, 8 * i))
    elif kind == "pancarte":
        cyl(pid + "_pst", 0.05, 1.32, (0.7, -0.2, 3.06), mat(PAL["wood"], 0.8), r)      # s'arrête sous le texte
        box(pid + "_pbd", (1.4, 0.06, 0.8), (0.7, -0.2, 4.1), mat(PAL["white"], 0.7), r)
        if sign_text:
            import textwrap           # plus de 14 signes : deux lignes, jamais un mot coupé (« CETTE ANNÉE, S »)
            t = sign_text.upper()
            ls = [t] if len(t) <= 14 else textwrap.wrap(t, 14, break_long_words=False)[:2]
            tail = min(0.42 if len(ls) == 1 else 0.3, 1.3 / (0.72 * max(1, max(map(len, ls)))))
            for i, ln in enumerate(ls):
                text(pid + f"_pbt{i or ''}", ln, tail, (0.7, -0.25, 4.1 + (len(ls) - 1) * 0.17 - i * 0.34), mat("#C8102E", 0.5), r)


# --------------------------------------------------------------------------- tenue de l'épisode (objet du gag)
# « tenue » (champ de l'épisode, lbf/planner_v2.py) : tout le monde la porte, pour que l'image montre ce que dit
# la voix. Dessins originaux (aucune marque, aucun logo). Repère de la tête : cube de 0,9 centré en (0, 0, 0),
# visage vers -Y (yeux vers z = +0,04, x = ±0,15 ; sourcils vers z = +0,28).
TENUES = ("couronne", "couronne_carton", "cravate", "haut_de_forme", "lunettes_soleil", "casque_vr", "baskets",
          "gants_boxe")
COIFFES = ("couronne", "couronne_carton", "haut_de_forme")       # portées sur la tête (coiffure adaptée)
CRAVATES = ["#D7263D", "#1649FF", "#F2B134", "#2EC4B6", "#B983FF", "#FF6FB5"]


def _sombre(hexc, f=0.62):
    h = hexc.lstrip("#")
    return "#%02X%02X%02X" % tuple(int(int(h[i:i + 2], 16) * f) for i in (0, 2, 4))


def _ecart(a, b):
    return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (1, 3, 5))


def _contraste(fond, couleurs, graine):
    """Une couleur bien visible sur `fond` (cravate sur la veste) : parmi les plus éloignées, choix stable."""
    loin = sorted(couleurs, key=lambda c: -_ecart(c, fond))[:3]
    return loin[graine % len(loin)]


def _haut_coiffure(style, k):
    """Hauteur du dessus de la calotte de cheveux (sans épis ni chignon), dans le repère de la tête."""
    tops = [loc[2] + sz[2] / 2 for sz, loc in HAIR.get(style, []) if sz[0] >= 0.8 and sz[1] >= 0.8]
    return max(tops) * k if tops else 0.45


def _bande_dentelee(name, a, hb, hp, n, pic, ep, evase, material, loc, parent):
    """Bandeau carré (demi-côté a) à bord supérieur en dents : n colonnes par côté, une colonne sur deux est une
    pointe (pic = parité des pointes ; 0 : pointes aux coins et au milieu). Une seule maille, épaisseur ep."""
    bm = bmesh.new()
    pts = []
    for s in range(4):
        for j in range(n):
            t = -a + 2 * a * j / n
            pts.append(((t, -a), (a, t), (-t, a), (-a, -t))[s])
    rows = []
    for i, (x, y) in enumerate(pts):
        z = hb + (hp if i % 2 == pic else 0.0)
        ki = (a - ep) / a
        rows.append([bm.verts.new((x, y, 0.0)), bm.verts.new((x * evase, y * evase, z)),
                     bm.verts.new((x * ki * evase, y * ki * evase, z)), bm.verts.new((x * ki, y * ki, 0.0))])
    m = len(rows)
    for i in range(m):
        a_, b_ = rows[i], rows[(i + 1) % m]
        for q in range(4):
            bm.faces.new((a_[q], b_[q], b_[(q + 1) % 4], a_[(q + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, material, loc, (0, 0, 0), parent, False), pts


def _billes(name, centres, rayon, material, parent):
    """Plusieurs petites sphères en une seule maille (perles, pierres, gommettes)."""
    from mathutils import Matrix
    bm = bmesh.new()
    for c in centres:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rayon, matrix=Matrix.Translation(c))
    return _finish(name, bm, material, (0, 0, 0), (0, 0, 0), parent, True)


def tenue_tete(pid, head, kind, style, k):
    """Couvre-chef ou accessoire du visage, attaché à la tête (suit les gestes, la marche, les chutes)."""
    if kind == "couronne":                # couronne d'or : 8 pointes perlées, velours rouge, pierre au front
        top = _haut_coiffure(style, k)
        z0, a = top - 0.13, 0.53
        hb, hp = 0.2, 0.3
        _, pts = _bande_dentelee(f"{pid}_cour", a, hb, hp, 4, 0, 0.05, 1.06, mat("#F6C445", 0.3, 0.12, metal=0.85),
                                 (0, 0, z0), head)
        box(f"{pid}_courvel", (2 * a - 0.1, 2 * a - 0.1, hb + 0.14), (0, 0, z0 + (hb + 0.14) / 2),
            mat("#B3122E", 0.5), head, bevel=0.05)
        pics = [(x * 1.06, y * 1.06, z0 + hb + hp + 0.03) for i, (x, y) in enumerate(pts) if i % 2 == 0]
        _billes(f"{pid}_courper", pics, 0.055, mat("#FFF4D6", 0.2, 0.3), head)
        _billes(f"{pid}_courgem", [(0, -a * 1.03 - 0.01, z0 + hb * 0.5), (a * 1.03 + 0.01, 0, z0 + hb * 0.5),
                                   (-a * 1.03 - 0.01, 0, z0 + hb * 0.5)], 0.06, mat("#D7263D", 0.15, 0.4), head)
    elif kind == "couronne_carton":       # couronne en carton jaune, dents en zigzag, gommettes de couleur
        top = _haut_coiffure(style, k)
        z0, a = top - 0.12, 0.52
        hb, hp = 0.17, 0.24
        _, pts = _bande_dentelee(f"{pid}_carton", a, hb, hp, 6, 1, 0.018, 1.1, mat("#FFD23F", 0.75, 0.1),
                                 (0, 0, z0), head)
        dots = [(x * 1.05, y * 1.05, z0 + hb * 0.5) for i, (x, y) in enumerate(pts) if i % 2 == 1]
        _billes(f"{pid}_cartong", dots[0::2], 0.045, mat("#E63946", 0.5), head)
        _billes(f"{pid}_cartonb", dots[1::2], 0.045, mat("#1D7CF2", 0.5), head)
    elif kind == "haut_de_forme":         # haut-de-forme noir, ruban rouge (remplace le dessus des cheveux)
        noir = mat("#17171C", 0.35)
        cyl(f"{pid}_hdfb", 0.6, 0.05, (0, 0, 0.47), noir, head, seg=28)
        cyl(f"{pid}_hdf", 0.38, 0.6, (0, 0, 0.79), noir, head, r2=0.41, seg=28)
        cyl(f"{pid}_hdfr", 0.39, 0.12, (0, 0, 0.56), mat("#D7263D", 0.45), head, r2=0.395, seg=28)
    elif kind == "lunettes_soleil":       # grosses lunettes noires, reflet blanc (lisibles en tout petit)
        noir = mat("#0F1117", 0.12)
        for sx in (-1, 1):
            box(f"{pid}_ls{sx}", (0.32, 0.05, 0.21), (sx * 0.175, -0.485, 0.05), noir, head, bevel=0.03)
            box(f"{pid}_lsr{sx}", (0.05, 0.012, 0.13), (sx * 0.175 - 0.07, -0.512, 0.07), mat("#FFFFFF", 0.3, 1.2),
                head, rot=(0, -35, 0))
            box(f"{pid}_lsb{sx}", (0.035, 0.86, 0.045), (sx * 0.468, -0.04, 0.12), noir, head)
        box(f"{pid}_lsp", (0.72, 0.05, 0.05), (0, -0.485, 0.15), noir, head)
    elif kind == "casque_vr":             # casque de réalité virtuelle : coque blanche, écran noir, liseré lumineux
        box(f"{pid}_vr", (0.88, 0.3, 0.36), (0, -0.6, 0.06), mat("#F2F4F7", 0.3), head, bevel=0.06)
        box(f"{pid}_vrv", (0.78, 0.03, 0.27), (0, -0.752, 0.06), mat("#0B0D12", 0.1), head, bevel=0.02)
        box(f"{pid}_vrl", (0.56, 0.02, 0.035), (0, -0.77, 0.06), mat("#38E1FF", 0.3, 5.0), head)
        sangle = mat("#2B2F36", 0.5)
        for sx in (-1, 1):
            box(f"{pid}_vrs{sx}", (0.04, 0.94, 0.13), (sx * 0.475, 0.0, 0.06), sangle, head)
        box(f"{pid}_vrsd", (0.99, 0.04, 0.13), (0, 0.475, 0.06), sangle, head)


def tenue_baskets(pid, hip, side):
    """Baskets blanches géantes : semelle épaisse rose, bout arrondi, bande latérale et talon bleus."""
    box(f"{pid}_bsem{side}", (0.68, 1.02, 0.13), (0, -0.2, -0.935), mat("#FF4F79", 0.4), hip, bevel=0.04)
    box(f"{pid}_bdes{side}", (0.64, 0.94, 0.32), (0, -0.18, -0.73), mat("#FFFFFF", 0.35), hip, bevel=0.1)
    bleu = mat("#1D7CF2", 0.4)
    for sx in (-1, 1):
        box(f"{pid}_bbd{side}{sx}", (0.014, 0.62, 0.08), (sx * 0.322, -0.2, -0.74), bleu, hip)
    box(f"{pid}_btal{side}", (0.42, 0.04, 0.22), (0, 0.29, -0.7), bleu, hip)


def tenue_gant(pid, hand, side):
    """Gant de boxe rouge (remplace la main) : poing arrondi, pouce, poignet blanc."""
    rouge = mat("#D7263D", 0.28)
    box(f"{pid}_gpoing{side}", (0.62, 0.66, 0.5), (0, -0.04, -0.2), rouge, hand, bevel=0.13)
    box(f"{pid}_gpouce{side}", (0.16, 0.24, 0.3), (-side * 0.33, -0.16, -0.12), rouge, hand, bevel=0.06)
    box(f"{pid}_gpoig{side}", (0.54, 0.56, 0.14), (0, 0, 0.1), mat("#FFFFFF", 0.4), hand, bevel=0.03)


def tenue_costume(pid, r, veste, cravate):
    """Costume-cravate bien visible, même en gros plan : grand plastron blanc en V, pointes de col, revers foncés,
    gros nœud et cravate à pointe devant l'écharpe de maire."""
    blanc = mat("#FFFFFF", 0.5)
    prism(f"{pid}_cv", 0.58, 0.58, 0.02, (0, -0.256, 2.0), blanc, r, rot=(0, 180, 0))
    for sx in (-1, 1):
        box(f"{pid}_ccol{sx}", (0.2, 0.03, 0.11), (sx * 0.12, -0.268, 1.95), blanc, r, rot=(0, sx * 28, 0))
    rev = mat(_sombre(veste), 0.45)
    for sx in (-1, 1):
        box(f"{pid}_crev{sx}", (0.1, 0.025, 0.66), (sx * 0.19, -0.262, 1.72), rev, r, rot=(0, sx * 26, 0))
    cm = mat(cravate, 0.4)
    box(f"{pid}_cnoeud", (0.17, 0.05, 0.13), (0, -0.3, 1.925), cm, r, bevel=0.02)
    box(f"{pid}_ctie", (0.23, 0.03, 0.44), (0, -0.3, 1.65), cm, r)
    prism(f"{pid}_cpt", 0.23, 0.13, 0.03, (0, -0.3, 1.43), cm, r, rot=(0, 180, 0))


def p_char(p, parent=None):
    """Un personnage ; « holo » : le même en hologramme, avec son socle lumineux."""
    global HOLO
    HOLO = bool(p.get("holo"))
    try:
        r = _personnage(p, parent)
    finally:
        HOLO = False
    if p.get("holo"):
        pid = r.name
        cyl(pid + "_socle", 0.85, 0.1, (0, 0, 0.05), mat("#1F2937", 0.4), r, seg=40)
        torus(pid + "_halo", 0.72, 0.05, (0, 0, 0.12), mat("#6FE3FF", 0.3, 4.0), r, seg=40, ring=6)
    return r


def _personnage(p, parent=None):
    """Personnage cubique original. Visages interchangeables (événements face/talk), marche (événement walk)."""
    global HOLO
    pid = p.get("id") or f"char_{len(OBJ)}"
    at = p.get("at", [0, 0, 0])
    par = OBJ.get(p["parent"]) if p.get("parent") else parent
    r = empty(pid, (at[0], at[1], at[2] if len(at) > 2 else 0), p.get("rot", 0), par)
    OBJ[pid] = r
    s = p.get("scale", 1.0)
    r.scale = (s, s, s)
    # Style « blocs » (avatar de jeu en briques, dessin original) : jambes et bras de même section que le torse,
    # tête arrondie sans cou, plastique brillant. Pivots inchangés (gestes, marche, objets tenus).
    skin = mat(p.get("skin", "#E8B98F"), 0.42)
    shirt = mat(p.get("shirt", "#5B8DEF"), 0.4)
    pants = mat(p.get("pants", "#2F3A4F"), 0.42)
    shoes = mat("#1F1F24", 0.4)
    seated = p.get("seated", False)
    tenue = p.get("tenue") if p.get("tenue") in TENUES else None
    legs = []
    for side in (-1, 1):
        hip = empty(f"{pid}_hip{side}", (side * 0.25, 0, 1.0), 0, r)
        box(f"{pid}_leg{side}", (0.5, 0.5, 1.0), (0, 0, -0.5), pants, hip, bevel=0.02)
        if tenue == "baskets":
            tenue_baskets(pid, hip, side)
        else:
            box(f"{pid}_shoe{side}", (0.51, 0.52, 0.14), (0, 0, -0.93), shoes, hip)
        if seated:
            hip.rotation_euler.x = math.radians(-80)
        legs.append(hip)
    box(f"{pid}_torso", (1.0, 0.5, 1.0), (0, 0, 1.5), shirt, r, bevel=0.02)
    if p.get("rayures"):                          # marinière
        for i in range(4):
            box(f"{pid}_ray{i}", (1.012, 0.512, 0.1), (0, 0, 1.14 + i * 0.23), mat(p["rayures"], 0.5), r)
    if p.get("tee") and tenue != "cravate":  # t-shirt de la boutique porté par le personnage (placement produit)
        lines = p["tee"].get("lines", [])
        ink = p["tee"].get("ink", "#FFFDF7")
        for i, ln in enumerate(lines):
            text(f"{pid}_tee{i}", ln, p["tee"].get("size", 0.15), (0, -0.26, 1.8 - i * 0.2),
                 mat(PAL["red"] if i == len(lines) - 1 else ink, 0.6), r, extrude=0.0, fontname="Anton-Regular.ttf")
    arms = []
    for side in (-1, 1):
        sh = empty(f"{pid}_sh{side}", (side * 0.75, 0, 1.95), 0, r)
        box(f"{pid}_arm{side}", (0.48, 0.5, 0.85), (0, 0, -0.375), shirt, sh, bevel=0.02)
        hand = empty(f"{pid}_hand{side}", (0, 0, -0.9), 0, sh)
        if tenue == "gants_boxe":
            tenue_gant(pid, hand, side)
        else:
            box(f"{pid}_handb{side}", (0.47, 0.49, 0.2), (0, 0, 0), skin, hand)
        arms.append((sh, hand))
    if tenue == "cravate":                       # tenue de l'épisode : costume-cravate pour tout le monde
        veste = p.get("shirt", "#5B8DEF")
        tie = p.get("tie")
        if not tie or _ecart(tie, veste) < 110 ** 2:   # cravate du maire de la couleur du costume : invisible
            tie = _contraste(veste, CRAVATES, sum(map(ord, pid)))
        tenue_costume(pid, r, veste, tie)
    elif p.get("suit") and p.get("col_mao"):      # veste à col Mao (sans cravate), col montant
        box(f"{pid}_mao", (0.6, 0.52, 0.1), (0, 0, 2.0), shirt, r)
        for i in range(3):
            box(f"{pid}_btn{i}", (0.06, 0.02, 0.06), (0, -0.26, 1.85 - i * 0.2), mat("#111827", 0.4), r)
    elif p.get("suit") and p.get("open_collar"):  # chemise ouverte, pas de cravate
        box(f"{pid}_shirtv", (0.3, 0.02, 0.36), (0, -0.255, 1.82), mat("#FFFFFF", 0.5), r)
    elif p.get("suit"):
        box(f"{pid}_shirtv", (0.34, 0.02, 0.5), (0, -0.255, 1.75), mat("#FFFFFF", 0.5), r)
        box(f"{pid}_tie", (0.14, 0.03, 0.48), (0, -0.27, 1.7), mat(p.get("tie", "#B01E2F"), 0.4), r)
    if p.get("sash"):
        for i, c in enumerate([PAL["blue"], PAL["white"], PAL["red"]]):
            b = box(f"{pid}_sash{i}", (0.13, 0.04, 1.2), (0.0, -0.27, 1.5), mat(c, 0.5), r, rot=(0, 38, 0))
            b.location.x = -0.12 + i * 0.12
            b.location.z = 1.52 - i * 0.09
    k = 0.92                                     # tête 0.9 (coiffures, barbe, lunettes mises à l'échelle)
    head = empty(f"{pid}_head", (0, 0, 2.49), 0, r)
    box(f"{pid}_headb", (0.9, 0.9, 0.9), (0, 0, 0), skin, head, bevel=0.1)
    exprs = p.get("faces") or [p.get("face", "neutre")]
    iris = p.get("iris", "brun")
    for j, e in enumerate(exprs):
        fq = quad(f"{pid}_face{j}", 0.84, 0.84, (0, -0.456, 0), face_mat(e, iris), head)
        SUB[f"{pid}.face.v{j}"] = fq
        if j > 0:
            fq.hide_render = True
    r["face_names"] = ",".join(exprs)
    hc = mat(p.get("hair_color", "#3A2A1F"), 0.5)
    hair = p.get("hair", "court")
    if tenue in COIFFES and hair in ("casquette", "beret"):
        hair = "court"                           # un seul couvre-chef : celui de l'épisode
    for i, (sz, loc) in enumerate(HAIR.get(hair, [])):
        if tenue == "haut_de_forme" and loc[2] > 0.45:
            continue                             # le chapeau remplace le dessus des cheveux (côtés gardés)
        box(f"{pid}_hair{i}", tuple(v * k for v in sz), tuple(v * k for v in loc), hc, head, bevel=0.02)
    if hair == "chignon" and tenue != "haut_de_forme":
        sphere(f"{pid}_bun", 0.24 * k, (0, 0.38 * k, 0.6 * k), hc, head)
    if p.get("beard"):   # barbe (ex. Durif)
        bas = p.get("beard_bas")     # barbe sous la bouche : on voit le personnage parler
        box(f"{pid}_beard", (0.88, 0.14, 0.26) if bas else (0.86, 0.12, 0.4), (0, -0.45, -0.5 if bas else -0.33),
            mat(p.get("beard_color", p.get("hair_color", "#3A2A1F")), 0.6), head)
    if tenue in COIFFES or tenue in ("lunettes_soleil", "casque_vr"):
        tenue_tete(pid, head, tenue, hair, k)
    if p.get("glasses") and tenue not in ("lunettes_soleil", "casque_vr"):
        for x in (-0.19, 0.19):
            torus(f"{pid}_gl{x}", 0.12, 0.025, (x, -0.47, 0.05), mat("#111827", 0.3), head, rot=(90, 0, 0), seg=24, ring=6)
    if p.get("hold"):
        sh, hand = arms[1]
        sh.rotation_euler.x = math.radians(-80 if p["hold"] != "pancarte" else 170)
        HOLO = False                             # la pancarte d'un hologramme reste une vraie pancarte : elle se lit
        held_prop(p["hold"], pid, r, p.get("sign_text"))
        HOLO = bool(p.get("holo"))
    if p.get("hand_up"):
        arms[1][0].rotation_euler.x = math.radians(170)
    if p.get("arms_crossed") or p.get("porte"):
        for sh, _ in (arms[1:] if p.get("porte") == "balai" else arms):      # le balai se tient d'une main
            sh.rotation_euler.x = math.radians(-70)
    if p.get("porte"):                           # il porte quelque chose à deux mains (la boîte de Mamie)
        SUB[pid + ".porte"] = objets.tenir(E, p["porte"], pid, r)
    SUB[pid + ".legs"] = legs
    SUB[pid + ".arms"] = [a[0] for a in arms]
    SUB[pid + ".head"] = head
    return r


def p_crowd(p):
    """Foule de personnages variés (couleurs, coiffures, visages) disposée en grille irrégulière."""
    import random
    rnd = random.Random(p.get("seed", 1))
    cx, cy = p.get("at", [0, 0])[:2]
    n = p.get("count", 12)
    shirts = p.get("shirts", ["#5B8DEF", "#F2B134", "#EF6F6C", "#7BC47F", "#B983FF", "#FFFDF7", "#2EC4B6", "#F78FB3"])
    hairs = list(HAIR.keys())
    skins = p.get("peaux") or ["#F1C9A5", "#E0AC7E", "#C68642", "#8D5524", "#F6D7B0"]
    hairs = p.get("coiffures") or hairs
    cols = p.get("cols", 4)
    # peaux réparties, pas tirées une à une : chaque rang mélange toute la palette (un premier rang d'une seule couleur
    # faisait dire à l'image autre chose que la phrase)
    rp, teints = random.Random(f"peaux{p.get('seed', 1)}"), []
    while len(teints) < n:
        teints += rp.sample(skins, len(skins))
    for i in range(n):
        x = cx + (i % cols - (cols - 1) / 2) * p.get("dx", 1.7) + rnd.uniform(-0.3, 0.3)
        y = cy + (i // cols) * p.get("dy", 1.8) + rnd.uniform(-0.3, 0.3)
        cp = {"id": f"{p.get('id', 'crowd')}_{i}", "at": [x, y], "rot": p.get("rot", 0) + rnd.uniform(-12, 12),
              "shirt": p.get("shirt") or rnd.choice(shirts), "skin": (rnd.choice(skins), teints[i])[1], "hair": rnd.choice(hairs),
              "hair_color": rnd.choice(p.get("cheveux") or ["#2B1D14", "#6B4423", "#C9A15B", "#1C1C1C", "#8A8A8A", "#B5542C"]),
              "faces": p.get("faces", ["neutre"]), "iris": rnd.choice(["brun", "bleu", "vert"]),
              "hold": p.get("hold") if rnd.random() < p.get("hold_ratio", 1.0) else None,
              "hand_up": rnd.random() < p.get("hand_up_ratio", 0.0), "scale": rnd.uniform(0.92, 1.06),
              "tenue": p.get("tenue"), "holo": p.get("holo"),
              "sign_text": (p.get("sign_texts") or [None])[i % len(p.get("sign_texts") or [None])]}
        p_char(cp)
    OBJ[p.get("id", "crowd")] = OBJ[f"{p.get('id', 'crowd')}_0"]


def p_house(p):
    pid, r = root(p, "house")
    w, d, h = p.get("size", [7, 6, 4.5])
    box(pid + "_b", (w, d, h), (0, 0, h / 2), mat(p.get("color", "#F3E9DC"), 0.85), r)
    roof = prism(pid + "_roof", d + 0.8, p.get("roof_h", 2.4), w + 0.6, (0, 0, h), mat(p.get("roof", "#D9483B"), 0.7),
                 r, rot=(0, 0, 90))
    box(pid + "_door", (1.1, 0.1, 2.0), (w * 0.2, -d / 2 - 0.03, 1.0), mat("#6B4423", 0.6), r)
    for x in (-w * 0.25, w * 0.42):
        box(pid + f"_w{x}", (1.0, 0.1, 1.0), (x if x < 0 else -w * 0.05, -d / 2 - 0.03, h * 0.6),
            mat("#9ED0F5", 0.15, 0.3), r)
    if p.get("poster"):
        box(pid + "_post", (1.4, 0.06, 1.9), (-w * 0.32, -d / 2 - 0.07, 1.6), mat(PAL["red"], 0.6), r)
        text(pid + "_postt", p["poster"], 0.22, (-w * 0.32, -d / 2 - 0.12, 1.6), mat(PAL["white"], 0.5, 0.5), r,
             extrude=0.0, max_width=0)


def p_flag(p):
    if p.get("img"):                       # drapeau à motif (ville du candidat)
        return monde.drapeau(p, E)
    pid, r = root(p, "flag")
    h = p.get("height", 6)
    cyl(pid + "_pole", 0.07, h, (0, 0, h / 2), mat("#D8D8D8", 0.3, metal=0.7), r)
    cols = p.get("colors", [PAL["blue"], "#FFFFFF", PAL["red"]])
    w = p.get("w", 2.4)
    for i, c in enumerate(cols):
        box(pid + f"_s{i}", (w / 3, 0.04, w * 0.66), (0.1 + w / 6 + i * w / 3, 0, h - w * 0.33), mat(c, 0.7), r)


def p_poster(p):
    pid, r = root(p, "poster")
    w, h, z = p.get("w", 2.4), p.get("h", 3.2), p.get("z", 1.0)
    box(pid + "_bg", (w, 0.08, h), (0, 0, z + h / 2), mat(p.get("bg", PAL["blue"]), 0.6), r)
    lines = p.get("lines", ["MON", "MEILLEUR", "PROFIL"])
    for i, ln in enumerate(lines):
        text(pid + f"_t{i}", ln, p.get("size", 0.38), (0, -0.06, z + h * 0.72 - i * 0.5), mat(PAL["white"], 0.5, 0.6),
             r, extrude=0.0)
    if p.get("face"):
        box(pid + "_head", (1.0, 0.06, 1.0), (0, -0.03, z + h * 0.25), mat(p.get("skin", "#E8B98F"), 0.7), r)
        quad(pid + "_face", 0.98, 0.98, (0, -0.07, z + h * 0.25), face_mat(p["face"], "brun"), r)


def p_counter(p):
    """Comptoir de commerce (boulangerie, café)."""
    pid, r = root(p, "counter")
    w = p.get("w", 4)
    box(pid + "_c", (w, 1.2, 1.3), (0, 0, 0.65), mat(p.get("color", "#C98A52"), 0.6), r, bevel=0.05)
    box(pid + "_top", (w + 0.2, 1.4, 0.12), (0, 0, 1.36), mat("#F4EDE1", 0.4), r)
    for i in range(p.get("items", 5)):
        cyl(pid + f"_bg{i}", 0.1, 0.9, (-w / 2 + 0.5 + i * 0.6, -0.2, 1.52), mat("#D9A55B", 0.8), r, rot=(0, 90, 15))
    if p.get("price"):
        box(pid + "_pb", (1.2, 0.05, 0.6), (w / 2 - 0.8, -0.72, 1.0), mat("#111827", 0.6), r)
        text(pid + "_pt", p["price"], 0.3, (w / 2 - 0.8, -0.76, 1.0), mat(PAL["white"], 0.5, 1.0), r, extrude=0.0)


def p_wall(p):
    """Mur de fond simple (intérieurs : boulangerie, mairie)."""
    pid, r = root(p, "wall")
    w, h = p.get("w", 14), p.get("h", 6)
    box(pid + "_w", (w, 0.3, h), (0, 0, h / 2), mat(p.get("color", "#F2E6D8"), 0.9), r)
    box(pid + "_floor", (w, 10, 0.1), (0, -5, 0.05), mat(p.get("floor", "#B98A5A"), 0.7), r)
    if p.get("sign"):
        text(pid + "_sign", p["sign"], 0.6, (0, -0.2, h * 0.8), mat(p.get("sign_color", PAL["blue"]), 0.5), r)


def p_affiche(p):
    """Affiche de propagande du maire (caricature cubique, jamais un portrait réaliste) + slogan."""
    pid, r = root(p, "affiche")
    w, h, z = p.get("w", 2.6), p.get("h", 3.6), p.get("z", 0.6)
    bg = p.get("bg", "#C8102E")
    cyl(pid + "_post", 0.08, z + 0.2, (0, 0.15, (z + 0.2) / 2), mat("#5B6068", 0.5, metal=0.5), parent=r)
    box(pid + "_board", (w, 0.12, h), (0, 0, z + h / 2), mat(bg, 0.55), parent=r)
    box(pid + "_sun", (w * 0.8, 0.02, w * 0.8), (0, -0.07, z + h * 0.62), mat(p.get("accent", "#F2B134"), 0.6, 0.6),
        parent=r, rot=(0, 45, 0))
    head = empty(pid + "_head", (0, -0.1, z + h * 0.62), 0, r)
    head.scale = (0.95, 0.95, 0.95)
    box(pid + "_hb", (0.98, 0.3, 0.98), (0, 0.1, 0), mat(p.get("skin", "#E8B98F"), 0.7), head)
    quad(pid + "_face", 0.96, 0.96, (0, -0.06, 0), face_mat(p.get("face", "fier"), p.get("iris", "brun")), head)
    hc = mat(p.get("hair_color", "#3A2A1F"), 0.85)
    for i, (sz, loc) in enumerate(HAIR.get(p.get("hair", "court"), [])):
        box(pid + f"_h{i}", (sz[0], min(sz[1], 0.3), sz[2]), (loc[0], 0.1, loc[2]), hc, head)
    if p.get("beard"):
        box(pid + "_beard", (0.9, 0.3, 0.45), (0, 0.0, -0.32), mat(p.get("beard_color", "#EDEDED"), 0.9), head)
    if p.get("glasses"):
        for x in (-0.2, 0.2):
            torus(pid + f"_gl{x}", 0.13, 0.025, (x, -0.09, 0.06), mat("#111827", 0.3), head, rot=(90, 0, 0), seg=24, ring=6)
    box(pid + "_band", (w, 0.03, 0.75), (0, -0.075, z + 0.55), mat("#111827", 0.5), parent=r)
    txt = (p.get("texte") or "").upper()[:22]
    sz = min(0.42, 2.3 / max(1, len(txt)) * 1.6)
    text(pid + "_t", txt, sz, (0, -0.1, z + 0.45), mat("#FFFDF7", 0.4, 1.0), parent=r, fontname="Anton-Regular.ttf")


def p_chien(p):
    """Chien cubique, t-shirt à l'effigie du maire en option."""
    pid, r = root(p, "chien")
    fur = mat(p.get("color", "#C9A15B"), 0.85)
    box(pid + "_body", (0.55, 1.1, 0.5), (0, 0, 0.6), fur, r)
    for x in (-0.18, 0.18):
        for y in (-0.38, 0.38):
            box(pid + f"_leg{x}{y}", (0.14, 0.14, 0.4), (x, y, 0.2), fur, r)
    box(pid + "_head", (0.45, 0.45, 0.42), (0, -0.7, 0.95), fur, r)
    box(pid + "_snout", (0.24, 0.22, 0.18), (0, -0.98, 0.88), mat("#3A2A1F", 0.6), r)
    for x in (-0.16, 0.16):
        box(pid + f"_ear{x}", (0.1, 0.14, 0.26), (x, -0.62, 1.2), mat("#7A5A33", 0.85), r)
        box(pid + f"_eye{x}", (0.07, 0.02, 0.07), (x * 0.7, -0.93, 1.03), mat("#111827", 0.3), r)
    box(pid + "_tail", (0.08, 0.35, 0.08), (0, 0.65, 0.85), fur, r, rot=(35, 0, 0))
    if p.get("tee"):
        box(pid + "_tee", (0.6, 0.8, 0.52), (0, -0.05, 0.62), mat(p.get("tee_color", PAL["blue"]), 0.7), r)
        text(pid + "_teet", p["tee"].upper()[:10], 0.16, (0.31, -0.05, 0.66), mat("#FFFDF7", 0.5), r,
             rot=(90, 0, 90), fontname="Anton-Regular.ttf")
        text(pid + "_teet2", p["tee"].upper()[:10], 0.16, (-0.31, -0.05, 0.66), mat("#FFFDF7", 0.5), r,
             rot=(90, 0, -90), fontname="Anton-Regular.ttf")


def _tee_text(pid, r, word, z, half_w, color):
    word = (word or "").upper()[:10]
    if not word:
        return
    for k, (x, rz) in enumerate(((half_w + 0.01, 90), (-half_w - 0.01, -90))):
        text(f"{pid}_tt{k}", word, 0.16, (x, 0, z), mat("#FFFDF7", 0.5), r, rot=(90, 0, rz),
             fontname="Anton-Regular.ttf")


def p_animal(p):
    """Animaux et créatures cubiques qui « votent » (gag absurde) : chat, pigeon, vache, tortue, mouton, canard."""
    pid, r = root(p, "animal")
    sp = p.get("espece", "chat")
    tee = p.get("tee")
    tc = mat(p.get("tee_color", PAL["blue"]), 0.7)
    black = mat("#111827", 0.3)
    if sp == "chat":
        fur = mat(p.get("color", "#E8913A"), 0.85)
        box(pid + "_b", (0.4, 0.8, 0.38), (0, 0, 0.45), fur, r)
        for x in (-0.13, 0.13):
            for y in (-0.28, 0.28):
                box(pid + f"_l{x}{y}", (0.1, 0.1, 0.28), (x, y, 0.14), fur, r)
        box(pid + "_h", (0.38, 0.34, 0.34), (0, -0.52, 0.72), fur, r)
        for x in (-0.11, 0.11):
            box(pid + f"_e{x}", (0.09, 0.05, 0.14), (x, -0.5, 0.95), fur, r, rot=(0, 0, 0))
            box(pid + f"_y{x}", (0.06, 0.02, 0.06), (x * 0.8, -0.7, 0.76), black, r)
        box(pid + "_t", (0.07, 0.07, 0.55), (0, 0.42, 0.75), fur, r, rot=(-25, 0, 0))
        if tee:
            box(pid + "_tee", (0.44, 0.6, 0.4), (0, -0.02, 0.46), tc, r); _tee_text(pid, r, tee, 0.48, 0.22, "#FFF")
    elif sp in ("pigeon", "canard"):
        body = mat("#8C93A3" if sp == "pigeon" else "#F2D300", 0.6)
        sphere(pid + "_b", 0.32, (0, 0, 0.45), body, r, scale=(0.9, 1.25, 0.9))
        sphere(pid + "_h", 0.18, (0, -0.33, 0.78), body if sp == "canard" else mat("#5E6676", 0.6), r)
        box(pid + "_bk", (0.08, 0.16 if sp == "canard" else 0.1, 0.05), (0, -0.52, 0.76), mat("#F28C28", 0.5), r)
        for x in (-0.07, 0.07):
            box(pid + f"_y{x}", (0.04, 0.02, 0.04), (x, -0.48, 0.84), black, r)
            box(pid + f"_l{x}", (0.04, 0.04, 0.2), (x, 0, 0.1), mat("#F28C28", 0.5), r)
        if tee:
            box(pid + "_tee", (0.5, 0.5, 0.3), (0, 0, 0.45), tc, r); _tee_text(pid, r, tee, 0.45, 0.26, "#FFF")
    elif sp == "vache":
        white, spot = mat("#FFFDF7", 0.8), mat("#1F1F24", 0.8)
        box(pid + "_b", (0.9, 1.6, 0.8), (0, 0, 1.05), white, r)
        for i, (x, y, z) in enumerate(((0.46, 0.2, 1.2), (-0.46, -0.3, 1.0), (0.2, 0.5, 1.46))):
            box(pid + f"_s{i}", (0.03 if abs(x) > 0.4 else 0.4, 0.4, 0.3 if abs(x) > 0.4 else 0.03), (x, y, z), spot, r)
        for x in (-0.3, 0.3):
            for y in (-0.6, 0.6):
                box(pid + f"_l{x}{y}", (0.2, 0.2, 0.65), (x, y, 0.33), white, r)
        box(pid + "_h", (0.6, 0.5, 0.55), (0, -1.0, 1.3), white, r)
        box(pid + "_m", (0.5, 0.15, 0.25), (0, -1.28, 1.18), mat("#F7B6C2", 0.6), r)
        for x in (-0.22, 0.22):
            box(pid + f"_c{x}", (0.08, 0.08, 0.25), (x, -1.0, 1.66), mat("#E8DCC2", 0.5), r)
            box(pid + f"_y{x}", (0.08, 0.02, 0.08), (x * 0.7, -1.26, 1.42), black, r)
        if tee:
            box(pid + "_tee", (0.94, 1.0, 0.84), (0, -0.1, 1.05), tc, r); _tee_text(pid, r, tee, 1.1, 0.47, "#FFF")
    elif sp == "tortue":
        sphere(pid + "_sh", 0.5, (0, 0, 0.3), mat("#3E7C3A", 0.6), r, scale=(1, 1.2, 0.6))
        sphere(pid + "_h", 0.17, (0, -0.68, 0.3), mat("#8BC34A", 0.7), r)
        for x in (-0.35, 0.35):
            for y in (-0.35, 0.35):
                box(pid + f"_l{x}{y}", (0.15, 0.15, 0.2), (x, y, 0.08), mat("#8BC34A", 0.7), r)
        if tee:
            text(pid + "_tt", tee.upper()[:8], 0.17, (0, 0, 0.63), mat("#FFFDF7", 0.5), r, rot=(0, 0, 0),
                 fontname="Anton-Regular.ttf")
    elif sp == "mouton":
        wool = mat("#F4F1EA", 0.95)
        for i, (x, y, z) in enumerate(((0, -0.25, 0.75), (0, 0.25, 0.75), (0.2, 0, 0.9), (-0.2, 0, 0.9), (0, 0, 0.6))):
            sphere(pid + f"_w{i}", 0.38, (x, y, z), wool, r)
        box(pid + "_h", (0.3, 0.35, 0.35), (0, -0.62, 0.85), mat("#2B2B2B", 0.7), r)
        for x in (-0.18, 0.18):
            for y in (-0.3, 0.3):
                box(pid + f"_l{x}{y}", (0.1, 0.1, 0.45), (x, y, 0.22), mat("#2B2B2B", 0.7), r)
        if tee:
            box(pid + "_tee", (0.75, 0.6, 0.5), (0, 0, 0.78), tc, r); _tee_text(pid, r, tee, 0.8, 0.38, "#FFF")


PROPS = {
    "ground": p_ground, "road": p_road, "roundabout": p_roundabout, "ring_light": p_ring_light,
    "building": p_building, "mairie": p_facade_set, "facade_set": p_facade_set, "facade_row": p_facade_row,
    "studio_light": p_studio_light, "tripod_camera": p_tripod_camera, "sign": p_sign, "car": p_car,
    "affiche": p_affiche, "chien": p_chien, "animal": p_animal,
    "car_orbit": p_car_orbit, "tree": p_tree, "lamp": p_lamp, "bench": p_bench, "bin": p_bin,
    "person": p_person, "tshirt": p_tshirt, "mascot": p_mascot, "shop": p_shop, "text3d": p_text3d,
    "tribune": p_tribune, "traffic_light": p_traffic_light, "form_stack": p_form_stack, "column": p_column,
    "fountain": p_fountain, "screen": p_screen, "banner": p_banner, "lift_tribune": p_lift_tribune,
    "bus": p_bus, "router_lectern": p_router_lectern, "gps": p_gps, "table": p_table, "scroll": p_scroll,
    "arch": p_arch, "char": p_char, "crowd": p_crowd, "house": p_house, "flag": p_flag, "poster": p_poster,
    "counter": p_counter, "wall": p_wall, "monde": lambda p: monde.construire(p, E),
    **{k: (lambda p, f=f: f(p, E)) for k, f in objets.OBJETS.items()},
}
E = types.SimpleNamespace()     # utilitaires du moteur passés à blender/monde.py (rempli dans main)

# --------------------------------------------------------------------------- scène, caméras, événements


def set_interp(kind):
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = kind
    except Exception:
        pass


def setup_world(mood, profile):
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = profile["res"]
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    try:
        sc.eevee.taa_render_samples = profile["samples"]
    except Exception:
        pass
    for attr, val in (("use_raytracing", profile.get("raytracing", True)), ("use_shadows", True),
                      ("use_gtao", True)):
        try:
            setattr(sc.eevee, attr, val)
        except Exception:
            pass
    try:
        sc.view_settings.view_transform = mood.get("view", "AgX")
        if mood.get("view") == "Standard":
            raise StopIteration
        for look in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
            try:
                sc.view_settings.look = look
                break
            except Exception:
                continue
        sc.view_settings.exposure = mood.get("exposure", 0.0)
    except StopIteration:
        sc.view_settings.look = "None"
        sc.view_settings.exposure = mood.get("exposure", 0.0)
    except Exception:
        pass
    w = bpy.data.worlds.new("world")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*rgb(mood.get("sky", "#BFD9F2")), 1)
    bg.inputs[1].default_value = mood.get("sky_strength", 1.0)
    hdri = os.environ.get("LBF_HDRI", "")
    hd = os.environ.get("LBF_HDRI_DIR", "")
    if hd and mood.get("hdri") and os.path.exists(os.path.join(hd, mood["hdri"] + ".hdr")):
        hdri = os.path.join(hd, mood["hdri"] + ".hdr")       # ciel de l'ambiance (jour, couchant, couvert)
    if "hdri" in mood and not mood["hdri"]:                  # ciel uni voulu (sépia, cosmique)
        hdri = ""
    ciel_hdri = False
    if hdri and os.path.exists(hdri):      # vrai ciel (Poly Haven, CC0) : éclairage et fond de cinéma
        try:
            env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
            env.image = bpy.data.images.load(hdri)
            w.node_tree.links.new(env.outputs["Color"], bg.inputs[0])
            bg.inputs[1].default_value = mood.get("hdri_strength", 1.1)
            ciel_hdri = True
        except Exception as e:
            print("HDRI ignoré :", e)
    if not ciel_hdri and mood.get("sky_top"):
        try:                               # ciel dégradé vu par la caméra ; l'éclairage garde la couleur « sky »
            nt = w.node_tree
            tc = nt.nodes.new("ShaderNodeTexCoord")
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Generated"], sep.inputs[0])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = -0.02
            mr.inputs["From Max"].default_value = 0.45
            nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
            deg = nt.nodes.new("ShaderNodeMix")
            deg.data_type = "RGBA"
            nt.links.new(mr.outputs["Result"], deg.inputs["Factor"])
            deg.inputs["A"].default_value = (*rgb(mood.get("sky_horizon", mood.get("sky", "#BFD9F2"))), 1)
            deg.inputs["B"].default_value = (*rgb(mood["sky_top"]), 1)
            lp = nt.nodes.new("ShaderNodeLightPath")
            vu = nt.nodes.new("ShaderNodeMix")
            vu.data_type = "RGBA"
            nt.links.new(lp.outputs["Is Camera Ray"], vu.inputs["Factor"])
            vu.inputs["A"].default_value = (*rgb(mood.get("sky", "#BFD9F2")), 1)
            nt.links.new(deg.outputs["Result"], vu.inputs["B"])
            nt.links.new(vu.outputs["Result"], bg.inputs[0])
        except Exception as e:
            print("ciel dégradé ignoré :", e)
    cine = mood.get("cinema", True)
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = mood.get("sun_energy", 4.0) * (1.1 if cine else 1.0)
    sd.color = rgb(mood.get("sun_color", "#FFE2B8" if cine else "#FFF1DE"))     # soleil de fin d'après-midi
    sd.angle = math.radians(mood.get("sun_soft", 6))
    sun = bpy.data.objects.new("sun", sd)
    link(sun)
    sun.rotation_euler = tuple(math.radians(a) for a in mood.get("sun_rot", [58, 8, 35] if cine else [48, 8, 35]))
    if cine:                                   # contre-jour froid : découpe les silhouettes (look film)
        rd = bpy.data.lights.new("rim", "SUN")
        rd.energy = 1.6
        rd.color = rgb("#A9CCFF")
        rd.angle = math.radians(10)
        rim = bpy.data.objects.new("rim", rd)
        link(rim)
        rim.rotation_euler = (math.radians(65), 0, math.radians(200))


FILL = {"energie": 20.0}       # lumière d'appoint des visages (réglée par l'ambiance : mood["fill"], LBF_FILL)


def _appoint(cam, name, f0, f1, keys=()):
    """Lumière d'appoint douce attachée à la caméra, allumée seulement pendant son plan : les visages en gros
    plan ne tombent plus dans l'ombre grise (ciel couvert, contre-jour). Sans ombre : ne coûte presque rien.
    L'éclairement baisse comme le carré de la distance : réglée pour un gros plan (~2,9 m), elle est atténuée
    d'autant quand la caméra s'approche (très gros plan), sinon le visage est délavé ; jamais renforcée."""
    e = FILL["energie"]
    if e <= 0:
        return
    ds = [math.dist(k["loc"], k["look"]) for k in keys if "loc" in k and "look" in k]
    if ds:
        e *= max(0.25, min(1.0, (min(ds) / 2.9) ** 2))
    ld = bpy.data.lights.new("fill_" + name[4:], "AREA")
    ld.shape = "DISK"
    ld.size = 1.6
    ld.color = rgb("#FFE9D6")
    try:
        ld.use_shadow = False
    except AttributeError:
        pass
    lo = link(bpy.data.objects.new("fill_" + name[4:], ld), cam)
    lo.location = (0.35, 0.45, 0.0)          # un peu au-dessus et à droite de l'objectif, tournée comme lui
    for f, v in ((f0 - 1, 0.0), (f0, e), (f1, e), (f1 + 1, 0.0)):
        if f < 0:
            continue
        ld.energy = v
        ld.keyframe_insert("energy", frame=f)
    try:
        for fc in _fcurves(ld):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    except Exception:
        pass


def _camera(name, keys, lens, f0, f1, parent, profile, dof=True, fstop=5.6, interp="BEZIER", shake=0.0, dutch=0.0):
    """Une caméra animée sur les images [f0, f1] (clés « t » de 0 à 1). shake : caméra à l'épaule (bruit sur la
    position et le point visé) ; dutch : angle penché en degrés (le haut de l'image suit l'axe Z du point visé)."""
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_end = 1000
    cam = link(bpy.data.objects.new(name, cd), parent)
    tgt = empty("tgt_" + name[4:], (0, 0, 0), 0, parent)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    if profile.get("dof", True) and dof:
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = fstop
    set_interp(interp)
    for k in keys:
        f = f0 + int(round(k["t"] * max(0, f1 - f0)))
        cam.location = k["loc"]
        cam.keyframe_insert("location", frame=f)
        tgt.location = k["look"]
        tgt.keyframe_insert("location", frame=f)
        if "lens" in k:
            cd.lens = k["lens"]
            cd.keyframe_insert("lens", frame=f)
    set_interp("BEZIER")
    if dutch:
        d = Vector(keys[0]["look"]) - Vector(keys[0]["loc"])
        if d.length > 1e-3:
            con.use_target_z = True
            tgt.rotation_mode = "AXIS_ANGLE"
            d.normalize()
            tgt.rotation_axis_angle = (math.radians(dutch), d.x, d.y, d.z)
    if shake:
        try:
            for ob, amp in ((tgt, 0.06), (cam, 0.025)):
                for fc in _fcurves(ob):
                    if fc.data_path == "location":
                        m = fc.modifiers.new("NOISE")
                        m.scale = 9 + 3 * fc.array_index
                        m.strength = amp * shake
                        m.phase = (hash(name) % 50) + 7 * fc.array_index
        except Exception as e:
            print("caméra à l'épaule ignorée :", e)
    try:
        _appoint(cam, name, f0, f1, keys)
    except Exception as e:
        print("lumière d'appoint ignorée :", e)
    return cam


def build_cameras(shots, profile):
    """Une caméra par plan. Un plan (= une phrase) peut contenir plusieurs prises de vues (« plans » : découpage
    façon film, chacune avec ses clés) ; les événements restent repérés sur le plan entier (shot + at)."""
    sc = bpy.context.scene
    frame = 1
    starts = {}
    for s in shots:
        n = max(1, int(round(s["dur"] * FPS)))
        starts[s["id"]] = (frame, n)
        parent = OBJ.get(s["parent"]) if s.get("parent") else None
        plans = s.get("plans") or [{"a": 0.0, "b": 1.0}]
        bounds = [frame + (0 if i == 0 else int(round(p.get("a", 0.0) * n))) for i, p in enumerate(plans)] + [frame + n]
        for i, p in enumerate(plans):
            f0, f1 = bounds[i], max(bounds[i], bounds[i + 1] - 1)
            if f1 < f0 or (i and bounds[i] <= bounds[i - 1]):
                continue
            name = "cam_" + s["id"] + ("" if i == 0 else f"_p{i}")
            cam = _camera(name, p.get("keys") or s["keys"], p.get("lens", s.get("lens", 28)), f0, f1, parent, profile,
                          dof=p.get("dof", s.get("dof", True)), fstop=p.get("fstop", s.get("fstop", 5.6)),
                          interp=p.get("interp", s.get("interp", "BEZIER")), shake=p.get("shake", 0.0),
                          dutch=p.get("dutch", 0.0))
            m = sc.timeline_markers.new(s["id"] + ("" if i == 0 else f"_p{i}"), frame=f0)
            m.camera = cam
            if f0 == 1:
                sc.camera = cam
        frame += n
    sc.frame_start = 1
    sc.frame_end = frame - 1
    return starts



# ---------------------------------------------------------------- cadrage : caméra jamais dans un mur ni collée à une tête

def _occluder(o) -> bool:
    """Gros décor (bâtiment, mairie, colonne, bus, grand panneau) : il ne doit jamais masquer le sujet."""
    try:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]     # taille réelle dans la scène (échelle des parents)
        size = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
        return max(size) > 3.0 and size[2] > 0.5          # sol, routes et places (plats) exclus
    except Exception:
        return False


detail = []


def _inside(sc, dg, p) -> str | None:
    """Point à l'intérieur d'un gros décor ? (le 1er mur touché est vu de l'intérieur : normale dans le sens du rayon)"""
    for d in (Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))):
        hit, loc, nor, _i, obj, _m = sc.ray_cast(dg, Vector(p), d, distance=40.0)
        if hit and _occluder(obj) and nor.dot(d) > 0.2:
            return obj.name
    return None


def _clear(sc, dg, cam, look, lens=30.0):
    """None si le plan est propre, sinon la raison (décor entre la caméra et le sujet, caméra dans un mur, tête
    collée à l'objectif)."""
    v = Vector(cam) - Vector(look)
    L = v.length
    if L < 0.6:
        return "trop près"
    d = v / L
    o = _inside(sc, dg, cam)
    if o:
        return f"caméra dans {o}"
    right = d.cross(Vector((0, 0, 1)))
    if right.length < 1e-3:
        right = Vector((1, 0, 0))
    right.normalize()
    up = right.cross(d).normalized()
    blocked = []
    for k_, off in enumerate((Vector((0, 0, 0)), right * 1.3, -right * 1.3, up * 1.0, -up * 0.8)):
        tgt = Vector(look) + off
        if tgt.z < 0.3:
            continue
        w = Vector(cam) - tgt
        Lw = w.length
        dw = w / Lw
        org, rem = tgt + dw * 1.2, Lw - 1.2       # on part au-delà du sujet lui-même
        for _ in range(12):
            if rem <= 0.3:
                break
            hit, loc, _n, _i, obj, _m = sc.ray_cast(dg, org, dw, distance=rem)
            if not hit:
                break
            if _occluder(obj):
                blocked.append((k_, obj.name))
                break
            step = (loc - org).length + 0.05
            org, rem = loc + dw * 0.05, rem - step
    if len(blocked) >= 2 or any(k_ == 0 for k_, _ in blocked):     # centre masqué, ou une bonne partie de l'image
        return f"masqué par {blocked[0][1]}"
    hit, loc, _n, _i, obj, _m = sc.ray_cast(dg, Vector(cam), -d, distance=min(1.1, L - 0.3))   # rien collé à l'objectif
    if hit:
        return f"collé à {obj.name}"
    # ce que voit l'objectif : 9 rayons répartis dans l'image ; un mur ou un gros décor devant le sujet sur une
    # bonne partie de l'image = plan raté (mur collé sur le côté, façade plein cadre)
    fwd = -d
    tv = math.tan(math.atan(18.0 / max(10.0, lens)) * 0.75)
    th = tv * 9 / 16
    near = []
    for u in (-1, 0, 1):
        for w_ in (-1, 0, 1):
            dr = (fwd + right * (th * u) + up * (tv * w_)).normalized()
            hit, loc, _n, _i, obj, _m = sc.ray_cast(dg, Vector(cam), dr, distance=max(0.8, L * 0.6))
            if hit and (_occluder(obj) or (loc - Vector(cam)).length < 0.8):
                near.append(obj.name)
    if len(near) >= 3:
        return f"image bouchée par {near[0]} ({len(near)}/9)"
    return None


def fix_cameras(shots, starts) -> list:
    """Vérifie chaque plan à plusieurs instants (lancers de rayons) ; un plan qui traverse un décor ou colle une
    tête est remplacé par la position sûre la plus proche (autour du même point visé, puis plongée)."""
    sc = bpy.context.scene
    fixed = []
    global detail
    detail = []
    for s in shots:
        if s.get("parent") or s["id"] not in starts:
            continue
        cam, tgt = bpy.data.objects.get("cam_" + s["id"]), bpy.data.objects.get("tgt_" + s["id"])
        if not cam or not tgt:
            continue
        f0, n = starts[s["id"]]
        frames = sorted({f0 + int(round(i * (n - 1) / 5)) for i in range(6)})
        samples = []
        for f in frames:
            sc.frame_set(f)
            samples.append((f, cam.matrix_world.translation.copy(), tgt.matrix_world.translation.copy()))
        dg = bpy.context.evaluated_depsgraph_get()
        bad = []
        for f, c, t in samples:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            why = _clear(sc, dg, c, t, cam.data.lens)
            if why:
                bad.append(f"{f}:{why}")
        if not bad:
            continue
        look = samples[len(samples) // 2][2]
        c0 = samples[0][1]
        base = math.atan2(c0.x - look.x, -(c0.y - look.y))
        dist0 = max(3.0, min(14.0, (c0 - look).length))
        cands = []
        for r in (dist0, dist0 * 0.8, 7.0, 5.5, 4.0):
            for da in (0, 25, -25, 50, -50, 80, -80):
                a = base + math.radians(da)
                for h in (max(0.6, r * 0.35), r * 0.7):
                    cands.append(Vector((look.x + r * math.sin(a), look.y - r * math.cos(a), look.z + h)))
        cands.append(Vector((look.x + 0.5, look.y - 2.5, look.z + 9.0)))        # plongée, dernier recours
        best = None
        for cand in cands:
            ok = True
            for f, _c, t in samples:
                sc.frame_set(f)
                if _clear(sc, bpy.context.evaluated_depsgraph_get(), cand, t, cam.data.lens):
                    ok = False
                    break
            if ok:
                best = cand
                break
        detail.append({"plan": s["id"], "defauts": bad[:3], "corrige": best is not None})
        if best is None:
            continue
        cam.animation_data_clear()      # Blender 5 (actions à calques) : la caméra n'a que des clés de position
        cam.location = best
        cam.keyframe_insert("location", frame=f0)
        cam.location = look + (best - look) * 0.9          # léger travelling avant
        cam.keyframe_insert("location", frame=f0 + n - 1)
        fixed.append(s["id"])
    sc.frame_set(1)
    return fixed

def shot_frame(starts, ev):
    f0, n = starts[ev["shot"]]
    return f0 + int(round(ev.get("at", 0.0) * (n - 1)))


def apply_orbits(total_frames):
    set_interp("LINEAR")
    for oid, o in list(OBJ.items()):
        if "orbit_period" in o.keys():
            period = float(o["orbit_period"])
            z0 = o.rotation_euler.z
            o.keyframe_insert("rotation_euler", index=2, frame=1)
            o.rotation_euler.z = z0 + 2 * math.pi * (total_frames / FPS) / period
            o.keyframe_insert("rotation_euler", index=2, frame=total_frames)


GESTURES = {"point", "wave", "cheer", "facepalm", "shrug", "jump", "fall", "spin", "bow", "nod", "shake", "clap",
            "arms_up", "cross_arms", "cough", "look_l", "look_r", "lean", "panic"}


def gesture(ev, f0, f1):
    """Gestes des personnages pilotés par le script (le personnage fait ce que dit la narration)."""
    import re as _re
    tgt, kind = ev["target"], ev["kind"]
    ids = [k for k in OBJ if k == tgt or _re.fullmatch(_re.escape(tgt) + r"_\d+", k)]
    f1 = max(f1, f0 + 8)
    R = math.radians
    for oid in ids:
        if f"{oid}.arms" not in SUB:
            continue
        o, (la, ra), head = OBJ[oid], SUB[f"{oid}.arms"], SUB[f"{oid}.head"]

        def hold(obj, path, idx, val, a=f0, b=f1, ease=4):
            v = getattr(obj, path)
            rest = v[idx]
            obj.keyframe_insert(path, index=idx, frame=max(1, a))
            v[idx] = val
            obj.keyframe_insert(path, index=idx, frame=a + ease)
            obj.keyframe_insert(path, index=idx, frame=b - ease)
            v[idx] = rest
            obj.keyframe_insert(path, index=idx, frame=b)

        if kind == "point":
            hold(ra, "rotation_euler", 0, R(-92))
        elif kind == "arms_up":
            hold(ra, "rotation_euler", 0, R(165)); hold(la, "rotation_euler", 0, R(165))
        elif kind == "cross_arms":
            hold(ra, "rotation_euler", 0, R(-70)); hold(la, "rotation_euler", 0, R(-70))
        elif kind == "facepalm":
            hold(ra, "rotation_euler", 0, R(-150)); hold(head, "rotation_euler", 0, R(12))
        elif kind == "shrug":
            hold(ra, "rotation_euler", 1, R(-45)); hold(la, "rotation_euler", 1, R(45))
            hold(ra, "rotation_euler", 0, R(-35)); hold(la, "rotation_euler", 0, R(-35)); hold(head, "rotation_euler", 1, R(12))
        elif kind in ("wave", "clap", "nod", "shake", "jump", "cheer"):
            if kind == "wave":
                hold(ra, "rotation_euler", 0, R(150))
            if kind in ("clap",):
                hold(ra, "rotation_euler", 0, R(-80)); hold(la, "rotation_euler", 0, R(-80))
            if kind == "cheer":
                hold(ra, "rotation_euler", 0, R(160)); hold(la, "rotation_euler", 0, R(160))
            z0, x0 = o.location.z, POS.get(oid, (o.location.x, 0))[0]
            for i, fr in enumerate(range(f0 + 4, f1 - 3, 5)):
                up = i % 2 == 0
                if kind == "wave":
                    ra.rotation_euler.y = R(-25 if up else 25); ra.keyframe_insert("rotation_euler", index=1, frame=fr)
                elif kind == "clap":
                    ra.rotation_euler.y = R(-22 if up else 0); la.rotation_euler.y = R(22 if up else 0)
                    ra.keyframe_insert("rotation_euler", index=1, frame=fr); la.keyframe_insert("rotation_euler", index=1, frame=fr)
                elif kind == "nod":
                    head.rotation_euler.x = R(-14 if up else 6); head.keyframe_insert("rotation_euler", index=0, frame=fr)
                elif kind == "shake":
                    o.location.x = x0 + (0.07 if up else -0.07); o.keyframe_insert("location", index=0, frame=fr)
                elif kind in ("jump", "cheer"):
                    o.location.z = z0 + (0.7 if up else 0.0); o.keyframe_insert("location", index=2, frame=fr)
            ra.rotation_euler.y = 0; la.rotation_euler.y = 0; head.rotation_euler.x = 0
            o.location.z, o.location.x = z0, x0
            for obj, path, idx in ((ra, "rotation_euler", 1), (la, "rotation_euler", 1), (head, "rotation_euler", 0),
                                   (o, "location", 2), (o, "location", 0)):
                obj.keyframe_insert(path, index=idx, frame=f1)
        elif kind == "fall":
            o.keyframe_insert("rotation_euler", index=0, frame=f0)
            o.rotation_euler.x = R(82)
            o.keyframe_insert("rotation_euler", index=0, frame=f0 + 8)
        elif kind == "spin":
            z = ROT.get(oid, o.rotation_euler.z)
            o.keyframe_insert("rotation_euler", index=2, frame=f0)
            o.rotation_euler.z = z + R(360)
            o.keyframe_insert("rotation_euler", index=2, frame=f1)
            o.rotation_euler.z = z
        elif kind in ("look_l", "look_r"):        # regarde sur le côté (tête), puis revient
            hold(head, "rotation_euler", 2, R(55 if kind == "look_l" else -55), ease=5)
        elif kind == "lean":                       # se penche vers l'avant (curiosité, confrontation)
            hold(o, "rotation_euler", 0, R(14), ease=6)
        elif kind == "panic":                      # bras en l'air qui s'agitent, petits sauts
            hold(ra, "rotation_euler", 0, R(160)); hold(la, "rotation_euler", 0, R(160))
            z0 = o.location.z
            for i, fr in enumerate(range(f0 + 3, f1 - 2, 3)):
                up = i % 2 == 0
                ra.rotation_euler.y = R(-30 if up else 30); la.rotation_euler.y = R(30 if up else -30)
                ra.keyframe_insert("rotation_euler", index=1, frame=fr); la.keyframe_insert("rotation_euler", index=1, frame=fr)
                o.location.z = z0 + (0.25 if up else 0.0); o.keyframe_insert("location", index=2, frame=fr)
            ra.rotation_euler.y = 0; la.rotation_euler.y = 0; o.location.z = z0
            for obj, path, idx in ((ra, "rotation_euler", 1), (la, "rotation_euler", 1), (o, "location", 2)):
                obj.keyframe_insert(path, index=idx, frame=f1)
        elif kind == "bow":
            hold(o, "rotation_euler", 0, R(-28), ease=6)
        elif kind == "cough":     # main devant la bouche, buste qui sursaute
            hold(ra, "rotation_euler", 0, R(-140))
            for i, fr in enumerate(range(f0 + 5, f1 - 3, 6)):
                o.rotation_euler.x = R(-9 if i % 2 == 0 else 0)
                o.keyframe_insert("rotation_euler", index=0, frame=fr)
            o.rotation_euler.x = 0
            o.keyframe_insert("rotation_euler", index=0, frame=f1)


def seul_plan(seuls, starts):
    """Cache chaque décor « seul_plan » hors de son plan : plusieurs scènes du format histoire partagent un même
    emplacement de la ville, leurs objets ne doivent jamais apparaître dans le plan d'une autre. Les objets déjà
    animés (visages qui parlent) gardent leurs clés dans le plan et sont forcés cachés en dehors."""
    for sid, noms in seuls:
        if sid not in starts:
            continue
        f0, n = starts[sid]
        f1 = f0 + n
        for nom in noms:
            o = bpy.data.objects.get(nom)
            if o is None:
                continue
            fc = next((c for c in _fcurves(o) if c.data_path == "hide_render"), None)
            # sans clé : l'état de construction (les visages en réserve d'un personnage qui ne parle pas restent cachés ; avant le 30/12,
            # ils s'affichaient tous l'un sur l'autre : double paire de sourcils, bouche toujours ouverte)
            v0 = bool(fc.evaluate(f0) > 0.5) if fc else bool(o.hide_render)
            if fc:
                for kp in fc.keyframe_points:
                    if kp.co[0] < f0 or kp.co[0] >= f1:
                        kp.co[1] = 1.0
            if f0 > 1:
                o.hide_render = True
                o.keyframe_insert("hide_render", frame=1)
            o.hide_render = v0
            o.keyframe_insert("hide_render", frame=f0)
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=f1)
            if fc:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


RUE = ("flag", "car", "car_orbit", "lamp", "affiche", "shop", "house", "tree")


def sans_rue(noms, plans, starts):
    """L'immeuble coupé en deux et le toit se filment de loin : rien de la rue ne passe devant l'objectif."""
    if not plans:
        return
    for nom in noms:
        o = bpy.data.objects.get(nom)
        if o is None or any(c.data_path == "hide_render" for c in _fcurves(o)):
            continue
        v0 = bool(o.hide_render)
        for sid, (f0, _n) in sorted(starts.items(), key=lambda x: x[1][0]):
            o.hide_render = v0 or sid in plans
            o.keyframe_insert("hide_render", frame=max(1, f0))
        o.hide_render = v0


def pose_nuit(events, starts):
    """Événement « nuit » : pendant ces plans-là seulement, le soleil et le ciel sont presque éteints (clés constantes, plan par plan)."""
    noirs = {e["shot"] for e in events if e["type"] == "nuit" and e.get("shot") in starts}
    if not noirs:
        return
    fond = bpy.context.scene.world.node_tree.nodes.get("Background").inputs[1]
    cibles = [(fond, "default_value", 0.26)] + [(bpy.data.lights[n], "energy", k) for n, k in (("sun", 0.05), ("rim", 0.45)) if n in bpy.data.lights]
    set_interp("CONSTANT")
    for o, champ, k in cibles:
        v0 = float(getattr(o, champ))
        for sid, (f0, _n) in sorted(starts.items(), key=lambda x: x[1][0]):
            setattr(o, champ, v0 * k if sid in noirs else v0)
            o.keyframe_insert(champ, frame=max(1, f0))
        setattr(o, champ, v0)
        for fc in _fcurves(o if champ == "energy" else bpy.context.scene.world.node_tree):      # d'un coup au changement de plan, jamais en fondu
            for kf in fc.keyframe_points:
                kf.interpolation = "CONSTANT"
    set_interp("BEZIER")


def apply_events(events, starts):
    shown = {}
    pose_nuit(events, starts)
    for ev in sorted(events, key=lambda e: shot_frame(starts, e)):
        f = shot_frame(starts, ev)
        t = ev["type"]
        if t == "swap_text":
            base, k, count = ev["target"], ev["show"], ev["count"]
            prev = shown.get(base, 0)
            for j in range(count):
                o = SUB[f"{base}.v{j}"]
                o.hide_render = j != prev
                o.keyframe_insert("hide_render", frame=max(1, f - 1))
                o.hide_render = j != k
                o.keyframe_insert("hide_render", frame=f)
            shown[base] = k
        elif t == "face":
            names = OBJ[ev["target"]]["face_names"].split(",")
            k = names.index(ev["expr"])
            base = f"{ev['target']}.face"
            prev = shown.get(base, 0)
            for j in range(len(names)):
                o = SUB[f"{base}.v{j}"]
                o.hide_render = j != prev
                o.keyframe_insert("hide_render", frame=max(1, f - 1))
                o.hide_render = j != k
                o.keyframe_insert("hide_render", frame=f)
            shown[base] = k
        elif t == "talk":
            names = OBJ[ev["target"]]["face_names"].split(",")
            a, b = names.index(ev.get("rest", names[0])), names.index(ev.get("open", "parle"))
            base = f"{ev['target']}.face"
            end = shot_frame(starts, {"shot": ev["shot"], "at": ev.get("until", 1.0)})
            cur = shown.get(base, 0)
            fr = f
            toggle = True
            while fr < end:
                k = b if toggle else a
                for j in range(len(names)):
                    o = SUB[f"{base}.v{j}"]
                    o.hide_render = j != cur
                    o.keyframe_insert("hide_render", frame=max(1, fr - 1))
                    o.hide_render = j != k
                    o.keyframe_insert("hide_render", frame=fr)
                cur = k
                toggle = not toggle
                fr += ev.get("step", 4)
            for j in range(len(names)):
                o = SUB[f"{base}.v{j}"]
                o.hide_render = j != cur
                o.keyframe_insert("hide_render", frame=max(1, fr - 1))
                o.hide_render = j != a
                o.keyframe_insert("hide_render", frame=fr)
            shown[base] = a
        elif t == "gesture":
            gesture(ev, f, shot_frame(starts, {"shot": ev["shot"], "at": ev.get("until", 0.95)}))
        elif t == "tape":          # trois coups de balai au plafond : le balai et le bras montent, d'un coup sec
            b_, bras = SUB.get(f"{ev['target']}.porte"), (SUB.get(f"{ev['target']}.arms") or [None, None])[1]
            if b_ is not None:
                set_interp("LINEAR")
                z0, a0 = b_.location.z, math.radians(-70)
                pas_ = max(4, int(ev.get("pas", 0.26) * FPS))
                for j in range(int(ev.get("coups", 3))):
                    fj = f + j * pas_
                    for df, k_ in ((-3, 0.0), (0, 1.0), (3, 0.0)):
                        b_.location.z = z0 + 0.3 * k_
                        b_.keyframe_insert("location", index=2, frame=max(1, fj + df))
                        if bras is not None:
                            bras.rotation_euler.x = a0 - math.radians(17) * k_
                            bras.keyframe_insert("rotation_euler", index=0, frame=max(1, fj + df))
                b_.location.z = z0
                set_interp("BEZIER")
        elif t == "sortie":        # rond-point : une voiture met son clignotant et s'en va
            objets.sortie_rond_point(ev["target"], E, f, shot_frame(starts, {"shot": ev["shot"], "at": ev.get("part", 0.7)}),
                                     shot_frame(starts, {"shot": ev["shot"], "at": ev.get("until", 1.0)}))
        elif t == "walk":
            # marche (ou course) : le personnage se tourne dans le sens de la marche, jambes et bras balancés,
            # tête qui monte et descend. « from » : il entre dans le champ (part de repère + from, arrive au repère) ;
            # « by » : il part du point où il est (marches enchaînées suivies dans POS) ; « turn » : False = il
            # recule sans se retourner ; « end_rot » : orientation finale (degrés), par défaut celle de départ
            # pour une entrée (il arrive et fait face), celle de la marche sinon.
            import re as _re
            tgt = ev["target"]
            ids = [k for k in OBJ if k == tgt or _re.fullmatch(_re.escape(tgt) + r"_\d+", k)]
            n = max(2, int(ev.get("dur", 3.0) * FPS))
            run = bool(ev.get("run"))
            for oid in ids:
                o = OBJ[oid]
                if f"{oid}.legs" not in SUB:
                    continue
                x0, y0 = POS.get(oid, (o.location.x, o.location.y))
                rz0 = ROT.get(oid, o.rotation_euler.z)
                if ev.get("from"):
                    fx, fy = ev["from"]
                    sx, sy, ex, ey = x0 + fx, y0 + fy, x0, y0
                else:
                    dx, dy = ev.get("by", [0, 3])
                    sx, sy, ex, ey = x0, y0, x0 + dx, y0 + dy
                set_interp("LINEAR")
                o.location.x, o.location.y = sx, sy
                if ev.get("from"):
                    o.keyframe_insert("location", index=0, frame=1)
                    o.keyframe_insert("location", index=1, frame=1)
                o.keyframe_insert("location", index=0, frame=f)
                o.keyframe_insert("location", index=1, frame=f)
                o.location.x, o.location.y = ex, ey
                o.keyframe_insert("location", index=0, frame=f + n)
                o.keyframe_insert("location", index=1, frame=f + n)
                POS[oid] = (ex, ey)
                o.location.x, o.location.y = (sx, sy) if ev.get("from") else (x0, y0)
                if ev.get("turn", True) and math.hypot(ex - sx, ey - sy) > 0.2:
                    head_to = math.atan2(ex - sx, -(ey - sy))
                    walk_rz = rz0 + ((head_to - rz0 + math.pi) % (2 * math.pi) - math.pi)
                    set_interp("BEZIER")
                    if ev.get("from"):
                        o.rotation_euler.z = walk_rz
                        o.keyframe_insert("rotation_euler", index=2, frame=1)
                        o.keyframe_insert("rotation_euler", index=2, frame=f + n - 3)
                    else:
                        o.rotation_euler.z = rz0
                        o.keyframe_insert("rotation_euler", index=2, frame=max(1, f - 1))
                        o.rotation_euler.z = walk_rz
                        o.keyframe_insert("rotation_euler", index=2, frame=f + 5)
                    end_rz = walk_rz
                    if "end_rot" in ev:
                        end_rz = math.radians(ev["end_rot"])
                    elif ev.get("from"):
                        end_rz = rz0
                    if abs(end_rz - walk_rz) > 1e-3:
                        o.rotation_euler.z = walk_rz
                        o.keyframe_insert("rotation_euler", index=2, frame=f + n - 1)
                        o.rotation_euler.z = end_rz
                        o.keyframe_insert("rotation_euler", index=2, frame=f + n + 6)
                    ROT[oid] = end_rz
                    o.rotation_euler.z = walk_rz if ev.get("from") else rz0
                set_interp("BEZIER")
                ph = (hash(oid) % 7) * 0.6
                hz = 2.6 if run else 1.6
                swing = math.radians(ev.get("swing", 55 if run else 28))
                st = 2 if run else 3
                head = SUB[f"{oid}.head"]
                hz0 = head.location.z
                for fr in range(f, f + n + 1, st):
                    a = math.sin((fr - f) / FPS * 2 * math.pi * hz + ph) * swing
                    for i, hip in enumerate(SUB[f"{oid}.legs"]):
                        hip.rotation_euler.x = a * (1 if i == 0 else -1)
                        hip.keyframe_insert("rotation_euler", index=0, frame=fr)
                    for i, sh in enumerate(SUB[f"{oid}.arms"]):
                        if i == 1 and abs(sh.rotation_euler.x) > math.radians(40):
                            continue  # bras qui tient un objet
                        sh.rotation_euler.x = -a * (1 if i == 0 else -1) * (1.3 if run else 1.0)
                        sh.keyframe_insert("rotation_euler", index=0, frame=fr)
                    head.location.z = hz0 + abs(math.sin((fr - f) / FPS * 2 * math.pi * hz + ph)) * (0.12 if run else 0.06)
                    head.keyframe_insert("location", index=2, frame=fr)
                for i, hip in enumerate(SUB[f"{oid}.legs"]):    # pieds joints à l'arrivée
                    hip.rotation_euler.x = 0
                    hip.keyframe_insert("rotation_euler", index=0, frame=f + n + st)
                for i, sh in enumerate(SUB[f"{oid}.arms"]):
                    if i == 1 and abs(sh.rotation_euler.x) > math.radians(40):
                        continue
                    sh.rotation_euler.x = 0
                    sh.keyframe_insert("rotation_euler", index=0, frame=f + n + st)
                head.location.z = hz0
                head.keyframe_insert("location", index=2, frame=f + n + st)
                if run:                                         # buste penché en avant pendant la course
                    o.keyframe_insert("rotation_euler", index=0, frame=max(1, f - 1))
                    o.rotation_euler.x = math.radians(12)
                    o.keyframe_insert("rotation_euler", index=0, frame=f + 4)
                    o.keyframe_insert("rotation_euler", index=0, frame=f + n - 2)
                    o.rotation_euler.x = 0
                    o.keyframe_insert("rotation_euler", index=0, frame=f + n + 4)
        elif t == "turn":
            # se tourner (vers la caméra, vers quelqu'un) : « to » orientation absolue en degrés, ou « by » relatif ;
            # « back » : revient à l'orientation de départ à la fraction « back » du plan
            import re as _re
            tgt = ev["target"]
            ids = [k for k in OBJ if k == tgt or _re.fullmatch(_re.escape(tgt) + r"_\d+", k)]
            d = max(3, int(ev.get("dur", 0.3) * FPS))
            for oid in ids:
                o = OBJ[oid]
                rz0 = ROT.get(oid, o.rotation_euler.z)
                goal = math.radians(ev["to"]) if "to" in ev else rz0 + math.radians(ev.get("by", 90))
                goal = rz0 + ((goal - rz0 + math.pi) % (2 * math.pi) - math.pi)
                set_interp("BEZIER")
                o.rotation_euler.z = rz0
                o.keyframe_insert("rotation_euler", index=2, frame=max(1, f - 1))
                o.rotation_euler.z = goal
                o.keyframe_insert("rotation_euler", index=2, frame=f + d)
                ROT[oid] = goal
                if ev.get("back") is not None:
                    fb = shot_frame(starts, {"shot": ev["shot"], "at": ev["back"]})
                    if fb > f + d + 2:
                        o.keyframe_insert("rotation_euler", index=2, frame=fb)
                        o.rotation_euler.z = rz0
                        o.keyframe_insert("rotation_euler", index=2, frame=fb + d)
                        ROT[oid] = rz0
                o.rotation_euler.z = rz0
        elif t == "nod":
            head = SUB[f"{ev['target']}.head"]
            n = int(ev.get("dur", 1.0) * FPS)
            for fr in range(f, f + n + 1, 4):
                head.rotation_euler.x = math.sin((fr - f) / 4 * math.pi / 2) * math.radians(ev.get("deg", 8))
                head.keyframe_insert("rotation_euler", index=0, frame=fr)
        elif t == "scene_life":
            # format v6 : les objets d'une scène n'existent que pendant ses plans (échelle ~0 en dehors). On
            # n'utilise pas hide_render : il écraserait les variantes de visage des personnages.
            import re as _re
            tgt = ev["target"]
            ids = [k for k in OBJ if k == tgt or _re.fullmatch(_re.escape(tgt) + r"_\d+", k)]
            f_on = f
            f_off = starts[ev["until_shot"]][0] if ev.get("until_shot") in starts else None
            set_interp("CONSTANT")
            for oid in ids:
                o = OBJ[oid]
                s0 = tuple(o.scale)
                tiny = (1e-4, 1e-4, 1e-4)
                keys = [(1, s0 if f_on <= 1 else tiny)]
                if f_on > 1:
                    keys += [(f_on - 1, tiny), (f_on, s0)]
                if f_off and f_off > f_on:
                    keys += [(f_off - 1, s0), (f_off, tiny)]
                for fr, sc_ in keys:
                    o.scale = sc_
                    o.keyframe_insert("scale", frame=max(1, fr))
                o.scale = s0 if f_on <= 1 else tiny
        elif t in ("hide", "show"):
            o = OBJ.get(ev["target"]) or SUB.get(ev["target"])
            objs = [o] + list(o.children_recursive)
            for x in objs:
                x.hide_render = t == "show"
                x.keyframe_insert("hide_render", frame=max(1, f - 1))
                x.hide_render = t == "hide"
                x.keyframe_insert("hide_render", frame=f)
        elif t == "light":
            o = SUB[ev["target"]]
            set_interp("CONSTANT")
            if o.type == "LIGHT":
                o.data.energy = ev.get("from", o.data.energy)
                o.data.keyframe_insert("energy", frame=max(1, f - 1))
                o.data.energy = ev["energy"]
                o.data.keyframe_insert("energy", frame=f)
        elif t == "drop":           # tombe du ciel et s'écrase (accroche : il se passe un truc énorme avant 1 s)
            o = OBJ[ev["target"]]
            end = o.location.copy()
            d = max(2, int(ev.get("dur", 0.38) * FPS))
            set_interp("LINEAR")
            o.location = end + Vector((0, 0, ev.get("height", 9.0)))
            o.keyframe_insert("location", frame=max(1, f))
            o.location = end + Vector((0, 0, -0.35))
            o.keyframe_insert("location", frame=f + d)
            set_interp("BEZIER")
            o.location = end + Vector((0, 0, 0.18))
            o.keyframe_insert("location", frame=f + d + 3)
            o.location = end
            o.keyframe_insert("location", frame=f + d + 6)
        elif t == "explosion":      # BOUM : boule de feu qui gonfle puis disparaît, débris projetés
            import random as _rnd
            rr = _rnd.Random(ev.get("seed", 5))
            px, py, pz = ev["pos"]
            set_interp("BEZIER")
            for k_, (col, emit, sz, d0) in enumerate((("#FFB703", 8.0, 3.6, 7), ("#FB5607", 5.0, 2.6, 9),
                                                       ("#FFFFFF", 10.0, 1.6, 5))):
                o = sphere(f"boom_{f}_{k_}", 1.0, (px, py, pz), mat(col, 0.4, emit))
                o.scale = (0.001, 0.001, 0.001)
                o.keyframe_insert("scale", frame=max(1, f - 1))
                o.scale = (sz, sz, sz)
                o.keyframe_insert("scale", frame=f + d0)
                o.scale = (0.001, 0.001, 0.001)
                o.keyframe_insert("scale", frame=f + d0 + 10)
            set_interp("LINEAR")
            for i in range(int(ev.get("n", 36))):
                o = box(f"debris_{f}_{i}", (0.35, 0.25, 0.3), (0, 0, -40),
                        mat(rr.choice(["#3B3F46", "#B98A5A", "#EF233C", "#FFFDF7", "#F2B134"]), 0.7))
                o.keyframe_insert("location", frame=max(1, f - 1))
                o.location = (px, py, pz)
                o.keyframe_insert("location", frame=f)
                a = rr.uniform(0, 2 * math.pi)
                dist = rr.uniform(3, 9)
                o.location = (px + dist * math.cos(a), py + dist * math.sin(a), rr.uniform(0.1, 6))
                o.keyframe_insert("location", frame=f + rr.randint(10, 22))
                o.location = (px + dist * 1.2 * math.cos(a), py + dist * 1.2 * math.sin(a), 0.15)
                o.keyframe_insert("location", frame=f + 30)
                o.location = (0, 0, -40)
                o.keyframe_insert("location", frame=f + 90)
                o.rotation_euler = (0, 0, 0)
                o.keyframe_insert("rotation_euler", frame=f)
                o.rotation_euler = (rr.uniform(3, 12), rr.uniform(3, 12), rr.uniform(0, 6))
                o.keyframe_insert("rotation_euler", frame=f + 30)
            set_interp("BEZIER")
        elif t == "confettis":      # final : pluie de confettis 3D sur la scène (la ville a gagné)
            import random as _rnd
            rr = _rnd.Random(ev.get("seed", 3))
            cx, cy = ev["pos"][0], ev["pos"][1]
            mats = [mat(c, 0.5, 0.4) for c in ("#EF233C", "#F2B134", "#2ECC71", "#1649FF", "#FF6FB5", "#FFFFFF")]
            set_interp("LINEAR")
            for i in range(int(ev.get("n", 70))):
                o = box(f"conf_{f}_{i}", (0.18, 0.03, 0.12), (0, 0, -40), rr.choice(mats))
                st = Vector((cx + rr.uniform(-4.5, 4.5), cy + rr.uniform(-5.0, 2.0), rr.uniform(6.0, 10.0)))
                dur = int(rr.uniform(1.6, 2.8) * FPS)
                o.keyframe_insert("location", frame=max(1, f - 1))
                o.location = st
                o.keyframe_insert("location", frame=f)
                o.location = Vector((st.x + rr.uniform(-1.5, 1.5), st.y + rr.uniform(-1.0, 1.0), 0.06))
                o.keyframe_insert("location", frame=f + dur)
                o.location = Vector((0, 0, -40))                   # rangé sous le sol ensuite (décors réutilisés)
                o.keyframe_insert("location", frame=f + dur + 75)
                o.rotation_euler = (0, 0, 0)
                o.keyframe_insert("rotation_euler", frame=f)
                o.rotation_euler = (rr.uniform(4, 16), rr.uniform(4, 16), rr.uniform(0, 8))
                o.keyframe_insert("rotation_euler", frame=f + dur)
            set_interp("BEZIER")
        elif t == "pluie":          # il pleut des feuilles (tickets, cartes, bulletins, formulaires…) pendant le plan
            import random as _rnd
            rr = _rnd.Random(ev.get("seed", 7))
            cx, cy = ev["pos"][0], ev["pos"][1]
            mats = [mat(c, 0.5, 0.25) for c in (ev.get("couleurs") or ["#FFFDF7", "#F4E9CF", "#DDE6F0"])]
            w, h = ev.get("taille") or (0.42, 0.6)
            fin = shot_frame(starts, {"shot": ev["shot"], "at": ev.get("until", 1.0)})
            set_interp("LINEAR")
            for i in range(int(ev.get("n", 60))):
                o = box(f"pluie_{f}_{i}", (w, 0.02, h), (0, 0, -40), rr.choice(mats))
                dur = int(rr.uniform(1.1, 1.9) * FPS)
                f0 = f + int(rr.uniform(-0.6, max(0.1, (fin - f) / FPS - 0.6)) * FPS)   # déjà en l'air à la 1re image
                x, y = cx + rr.uniform(-3.4, 3.4), cy + rr.uniform(-3.2, 2.6)
                x2, y2, z1 = x + rr.uniform(-1, 1), y + rr.uniform(-0.6, 0.6), rr.uniform(6.5, 8.5)
                r0, r1 = [rr.uniform(0, 6) for _ in range(3)], [rr.uniform(-7, 7) for _ in range(3)]
                fd = max(1, f0)
                q = min(1.0, max(0.0, (fd - f0) / dur))
                o.keyframe_insert("location", frame=max(1, fd - 1) if fd > 1 else 1)
                o.location = (x + (x2 - x) * q, y + (y2 - y) * q, z1 + (0.05 - z1) * q)
                o.rotation_euler = [a + b * q for a, b in zip(r0, r1)]
                o.keyframe_insert("location", frame=fd)
                o.keyframe_insert("rotation_euler", frame=fd)
                o.location = (x2, y2, 0.05)
                o.rotation_euler = (math.radians(90), 0, r0[2] + r1[2])
                o.keyframe_insert("location", frame=max(fd + 1, f0 + dur))
                o.keyframe_insert("rotation_euler", frame=max(fd + 1, f0 + dur))
                o.keyframe_insert("location", frame=max(fd + 2, f0 + dur, fin - 1))
                o.location = (0, 0, -40)
                o.keyframe_insert("location", frame=max(fd + 3, f0 + dur + 1, fin))
            set_interp("BEZIER")
        elif t == "move":
            o = OBJ[ev["target"]]
            set_interp(ev.get("interp", "BEZIER"))
            here = o.location.copy()
            if ev["target"] in POS:
                o.location.x, o.location.y = POS[ev["target"]]
            o.keyframe_insert("location", frame=f)
            o.location = ev["to"]
            o.keyframe_insert("location", frame=f + int(ev.get("dur", 1.0) * FPS))
            set_interp("BEZIER")
            POS[ev["target"]] = (ev["to"][0], ev["to"][1])
            o.location = here


def fix_swap_initial(events):
    """Avant tout événement, seule la variante 0 de chaque texte changeant est visible."""
    seen = set()
    for ev in events:
        if ev["type"] == "swap_text" and ev["target"] not in seen:
            seen.add(ev["target"])
            for j in range(ev["count"]):
                o = SUB[f"{ev['target']}.v{j}"]
                o.hide_render = j != 0
                o.keyframe_insert("hide_render", frame=1)


PROFILES = {
    "preview": {"res": (540, 960), "samples": 8, "dof": False, "raytracing": False},
    "final": {"res": (1080, 1920), "samples": 32, "dof": True, "raytracing": True},
    "bench": {"res": (1080, 1920), "samples": 32, "dof": True, "raytracing": True},
    # GitHub Actions (CPU, Mesa llvmpipe) : même cadre 1080×1920, moins d'échantillons
    "cloud": {"res": (1080, 1920), "samples": 10, "dof": False, "raytracing": False},
    # secours si le CPU est trop lent : 720×1280 agrandi au montage, une image sur deux (dupliquée)
    "fast": {"res": (720, 1280), "samples": 5, "dof": True, "raytracing": False, "step": 2},
}


def _fcurves(obj) -> list:
    """Courbes d'animation d'un objet (Blender 4 classique ou Blender 5 à calques)."""
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    out = list(getattr(act, "fcurves", []) or [])
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    job = json.load(open(argv[0], encoding="utf-8"))
    out = job["out_dir"]
    os.makedirs(out, exist_ok=True)
    profile = dict(PROFILES[job.get("profile", "final")])
    if job.get("quality") in PROFILES:
        profile = dict(PROFILES[job["quality"]])
    if job.get("res"):                     # planche de cadrage : petite résolution, rendu rapide
        profile["res"] = tuple(job["res"])
        profile["samples"] = int(job.get("samples") or min(profile.get("samples", 16), 8))
    t0 = time.time()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    STYLE["brique"] = job.get("mood", {}).get("style") == "brique"
    E.__dict__.update({k: v for k, v in globals().items() if not k.startswith("__")})
    setup_world(job.get("mood", {}), profile)
    rue = []                   # voitures, lampadaires, drapeaux de la rue : cachés pendant les plans « sans_rue »
    seuls = []                 # format histoire : décor visible seulement pendant son plan (« seul_plan »)
    for p in job["set"]:
        fn = PROPS.get(p["type"])
        if fn is None:
            raise ValueError(f"Prop inconnu (refusé) : {p['type']}")
        avant = set(bpy.data.objects.keys()) if p.get("seul_plan") or p["type"] in RUE else None
        fn(p)
        if avant is not None and not p.get("seul_plan"):
            rue += [n for n in bpy.data.objects.keys() if n not in avant]
        elif avant is not None:
            seuls.append((p["seul_plan"], [n for n in bpy.data.objects.keys() if n not in avant]))
    if STYLE["brique"]:
        monde.finition(E, job.get("mood", {}).get("ville", ""))
    FILL["energie"] = float(os.environ.get("LBF_FILL", job.get("mood", {}).get("fill", 20.0)))
    starts = build_cameras(job["shots"], profile)
    total = bpy.context.scene.frame_end
    apply_orbits(total)
    fix_swap_initial(job.get("events", []))
    apply_events(job.get("events", []), starts)
    seul_plan(seuls, starts)
    sans_rue(rue, {e["shot"] for e in job.get("events", []) if e["type"] == "nuit" and e.get("sans_rue")}, starts)
    try:                                       # personnages jamais figés
        for oid, o in list(OBJ.items()):
            if f"{oid}.legs" not in SUB:
                continue
            have = {(fc.data_path, fc.array_index) for fc in _fcurves(o)}
            if ("location", 2) not in have:            # sans écraser les clés posées par les déplacements
                o.keyframe_insert("location", index=2, frame=1)
            if ("rotation_euler", 2) not in have:
                o.keyframe_insert("rotation_euler", index=2, frame=1)
            for fc in _fcurves(o):
                if (fc.data_path, fc.array_index) in (("location", 2), ("rotation_euler", 2)):
                    m = fc.modifiers.new("NOISE")
                    m.scale = 14 + (hash(oid) % 9)
                    m.strength = 0.05 if fc.data_path == "location" else 0.06
                    m.phase = hash(oid) % 97
    except Exception as e:
        print("mouvement permanent ignoré :", e)
    if job.get("cadrage", False):       # activé en production après validation (tools/cadrage.py)
        try:
            fixed = fix_cameras(job["shots"], starts)
            print("LBF_CADRAGE", json.dumps({"plans_corriges": fixed, "detail": detail}, ensure_ascii=False), flush=True)
        except Exception as e:      # le cadrage ne doit jamais empêcher le rendu
            print("LBF_CADRAGE_ERREUR", repr(e), flush=True)

    sc = bpy.context.scene
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_overwrite = False     # rendu reprenable : les images déjà faites sont gardées
    sc.render.use_placeholder = True
    frames_dir = os.path.join(out, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    sc.render.filepath = os.path.join(frames_dir, "f_")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"))
    build_time = time.time() - t0

    stills = job.get("stills", [])
    for st in stills:
        f = shot_frame(starts, st)
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, st["name"])
        bpy.ops.render.render(write_still=True)
    sc.render.filepath = os.path.join(frames_dir, "f_")

    fr = job.get("frame_range")
    if fr:
        sc.frame_start, sc.frame_end = fr
    if profile.get("step"):
        sc.frame_step = int(profile["step"])
    if job.get("frame_step"):                # rendu en morceaux entrelacés (lbf/produce.py, rendre_morceau)
        sc.frame_step = int(job["frame_step"])
    t1 = time.time()
    if not job.get("stills_only"):
        bpy.ops.render.render(animation=True)
    render_time = time.time() - t1
    report = {"frames": sc.frame_end - sc.frame_start + 1, "fps": FPS, "build_s": round(build_time, 2),
              "render_s": round(render_time, 2), "engine": sc.render.engine, "blender": bpy.app.version_string,
              "res": list(profile["res"]), "samples": profile["samples"],
              "shot_starts": {k: v[0] for k, v in starts.items()}}
    json.dump(report, open(os.path.join(out, "render_report.json"), "w", encoding="utf-8"), indent=2)
    print("LBF_RENDER_DONE", json.dumps(report))


if __name__ == "__main__":
    main()
