"""Monde « briques » — une ville par candidat : la France sous X, exagérée, en style jouet en plastique.

Exécuté DANS Blender par engine.py (aucun code fourni par un modèle) :
  - construire(p, E) : prop {"type": "monde", "ville": <id>, "seed": <graine du quartier>, "maire": {...}}
  - drapeau(p, E)    : mât + drapeau ondulé à motif (PNG de assets/drapeaux, dessins originaux : tools/drapeaux.py)
  - finition(E, sol) : après la construction : sol à plots, trottoirs à plots, façades en briques.
E est l'espace de noms des utilitaires du moteur (box, cyl, sphere, torus, prism, text, quad, mat, p_char…).

Chaque ville garde son identité (monument, drapeaux, couleurs, catalogue de bâtiments) ; la graine de l'épisode
change le quartier montré (placement, tailles, variantes) : chaque épisode se passe ailleurs dans la même ville.
Catalogue procédural : ~40 générateurs paramétriques × graines → des milliers de variantes de modèles.
"""
import math
import os
import random

try:                       # hors de Blender (planificateur) : seules les données VILLES servent
    import bmesh
    import bpy
except ImportError:
    bmesh = bpy = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAP_DIR = os.path.join(ROOT, "assets", "drapeaux")
_MATS = {}
_IMG_MATS = {}

# --------------------------------------------------------------------------- identité des villes
# Exagération assumée du programme / de l'image publique de chaque politicien (jamais des habitants désignés
# par leur origine : « pas d'immigrés » est moqué par l'absurde administratif — contrôles, murs, douanes).
VILLES = {
    "melenchonville": {
        "drapeaux": ["rouge", "palestine", "rouge"], "sol": "#5DBB4A",
        "couleurs": ["#C8102E", "#B9B4AA", "#9E9A91", "#D7263D", "#E8DCC6", "#F2B134"],
        "lots": [("bloc_sovietique", 5), ("immeuble", 3), ("tour_hologramme", 1), ("drapeau_geant", 2),
                 ("panneau", 2), ("parc", 1)],
        "slogans": ["TOUT EST NATIONALISÉ", "6e RÉPUBLIQUE", "TAXONS TOUT", "ASSEMBLÉE POPULAIRE",
                    "LE BRUIT ET LA FUREUR", "CONFISQUÉ PAR LE PEUPLE"],
        "monument": {"type": "statue", "couleur": "#A3322A", "socle": "LE GUIDE", "bras": True},
    },
    "marineville": {
        "drapeaux": ["lys_bleu", "lys_blanc", "tricolore"], "sol": "#5DBB4A",
        "couleurs": ["#22306B", "#F4F1E8", "#1649FF", "#E8DCC6", "#D7263D", "#D4A017"],
        "lots": [("immeuble", 4), ("checkpoint", 4), ("mur_frontiere", 2), ("boulangerie_papiers", 2),
                 ("panneau", 2), ("drapeau_geant", 1)],
        "slogans": ["PAPIERS SVP", "PRÉFÉRENCE NATIONALE", "CONTRÔLE D'IDENTITÉ", "FRONTIÈRE ICI",
                    "VOUS ÊTES ICI ? JUSTIFIEZ.", "DEUXIÈME CONTRÔLE"],
        "monument": {"type": "couronne", "couleur": "#D4A017", "socle": "ROYAUME DE MARINE"},
    },
    "zemmourville": {
        "drapeaux": ["lys_blanc", "tricolore", "lys_bleu"], "sol": "#8E9A5A", "sepia": True,
        "couleurs": ["#CDBFA3", "#BFAF8E", "#D8CCB2", "#8C7B5E", "#6B5A3E", "#E9DFC8"],
        "lots": [("rempart", 4), ("donjon", 2), ("checkpoint", 4), ("vieille_voiture", 3), ("immeuble", 2),
                 ("panneau", 2)],
        "slogans": ["RETOUR EN 1965", "C'ÉTAIT MIEUX AVANT", "DOUANE", "DOUANE N°2", "CONTRÔLE DU CONTRÔLE",
                    "TÉLÉ EN NOIR ET BLANC"],
        "monument": {"type": "chateau", "couleur": "#BFAF8E", "socle": "1965"},
    },
    "macronville": {
        "drapeaux": ["europe", "euro", "tricolore"], "sol": "#4CAF50",
        "couleurs": ["#0B1B3F", "#DDE8F2", "#1649FF", "#BCD3E6", "#F2F5F8", "#D4A017"],
        "lots": [("tour_verre", 5), ("banque", 2), ("peage", 3), ("panneau", 3), ("immeuble", 2)],
        "slogans": ["PRIVATISÉ", "START-UP NATION", "49.3", "EN MÊME TEMPS", "PÉAGE", "TRAVERSE LA RUE"],
        "monument": {"type": "statue", "couleur": "#E8B923", "or": True, "socle": "JUPITER"},
    },
    "bardellaville": {
        "drapeaux": ["cravate", "tricolore", "cravate"], "sol": "#5DBB4A",
        "couleurs": ["#1B2A4A", "#22306B", "#FFFDF7", "#1649FF", "#D9E2EA", "#C8102E"],
        "lots": [("immeuble_costume", 6), ("fer_geant", 2), ("haie_cubique", 3), ("immeuble", 2),
                 ("panneau", 2)],
        "slogans": ["ZÉRO PLI", "TENUE CORRECTE EXIGÉE", "PELOUSE REPASSÉE", "CRAVATE OBLIGATOIRE",
                    "SUCCURSALE DE MARINEVILLE", "VALIDÉ PAR MARINE ?"],
        "monument": {"type": "statue", "couleur": "#F4F1E8", "socle": "ZÉRO PLI"},
    },
    "glucksmannville": {
        "drapeaux": ["europe", "bobo", "europe"], "sol": "#6BBF59",
        "couleurs": ["#E8C9C0", "#9BC46B", "#F4EBDD", "#C7D8C6", "#E6D3B3", "#B9A68A"],
        "lots": [("cafe_bobo", 5), ("toit_vegetal", 3), ("eolienne", 2), ("velos", 3), ("panneau", 2)],
        "slogans": ["OAT LATTE 7 €", "MATCHA POUR TOUS", "UN CAP. PEUT-ÊTRE.", "TERRASSE VÉGÉTALE",
                    "ATELIER CÉRAMIQUE", "NOTRE GAUCHE"],
        "monument": {"type": "cap", "couleur": "#F4EBDD", "socle": "UN CAP CLAIR"},
    },
    "rinerville": {
        "drapeaux": ["judo", "tricolore", "judo"], "sol": "#7DBE6A", "tatami": True,
        "couleurs": ["#FFFDF7", "#1649FF", "#D7263D", "#111827", "#E9EEF5", "#F2B134"],
        "lots": [("dojo", 5), ("podium", 3), ("immeuble", 3), ("panneau", 2), ("drapeau_geant", 1)],
        "slogans": ["IPPON", "TATAMI OBLIGATOIRE", "INTERDIT DE TOMBER", "SALUT EN ENTRANT",
                    "CEINTURE NOIRE EXIGÉE", "KIMONO DU LUNDI"],
        "monument": {"type": "statue", "couleur": "#FFFDF7", "socle": "1", "echelle": 8.5},
    },
    "durifville": {
        "drapeaux": ["cosmique", "cosmique", "tricolore"], "sol": "#A78BEA", "cosmos": True,
        "couleurs": ["#B983FF", "#7FDBFF", "#FFE066", "#F5E9FF", "#7BE07B", "#FF8FD8"],
        "lots": [("ovni", 3), ("cristal", 4), ("pyramide", 3), ("antenne", 2), ("immeuble", 2), ("panneau", 2)],
        "slogans": ["PARKING OVNI", "VIBREZ", "ACCUEIL EXTRATERRESTRES", "ÉNERGIE COSMIQUE",
                    "MAIRIE COSMIQUE", "ATTERRISSAGE AUTORISÉ", "GRAND MONARQUE", "VOTEZ COSMIQUE"],
        "monument": {"type": "statue", "couleur": "#FFFDF7", "socle": "COSMIQUE", "bras": True, "halo": True},
    },
    "lisnardville": {
        "drapeaux": ["palmier", "zero_norme", "tricolore"], "sol": "#5DBB4A", "tapis": True,
        "couleurs": ["#F4EBDD", "#FFFDF7", "#E9C46A", "#F2D6C1", "#BFD7EA", "#C8102E"],
        "lots": [("palace", 4), ("palmiers", 3), ("broyeuse", 2), ("yacht", 2), ("normes_abrogees", 2),
                 ("panneau", 2)],
        "slogans": ["ZÉRO NORME", "CERFA INTERDIT", "IL SE PASSE QUELQUE CHOSE", "TAPIS ROUGE OBLIGATOIRE",
                    "NORMES STUPIDES : BROYÉES", "MOINS D'ÉTAT", "INTERDIT D'INTERDIRE"],
        "monument": {"type": "marches", "couleur": "#F4EBDD", "socle": "IL SE PASSE QUELQUE CHOSE"},
    },
}

# Zones à laisser libres : rues, scènes des épisodes (et couloirs de caméra au sud de chaque scène), mairie, décor.
KEEP = [(-10, 10, -130, 40), (-130, 130, -12, 12), (-17, 17, -17, 17), (-20, 20, -116, -16), (-15, 15, 42, 68),
        (-24, 24, 12, 52), (-58, -30, -30, 14), (30, 58, -30, 14), (-54, -26, -80, -36), (-14, 14, -124, -78),
        (-14, 14, -80, -36), (33, 56, -52, -30), (-36, -4, 90, 102)]
KEEP += [(bx - 7.5, bx + 7.5, by - 6.5, by + 6.5) for bx, by in
         [(-26, 24), (26, 24), (-66, 22), (66, 22), (-26, 66), (26, 66), (-66, -24), (66, -26)]]


def _libre(x, y, r):
    return all(x + r < a or x - r > b or y + r < c or y - r > d for a, b, c, d in KEEP)


# --------------------------------------------------------------------------- matériaux plastique / plots / briques

def _sock(socks, ident):
    for s in socks:
        if s.identifier == ident:
            return s
    return socks[ident]


def _new_mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes.get("Principled BSDF")


def _plastique(bsdf, rough=0.3):
    bsdf.inputs["Roughness"].default_value = rough
    if "nocoat" in os.environ.get("LBF_MONDE_TEST", ""):
        return
    for k, v in (("Coat Weight", 0.25), ("Coat Roughness", 0.08)):
        try:
            bsdf.inputs[k].default_value = v
        except Exception:
            pass


def _fondu(n, l, near, far):
    """1 près de la caméra → 0 au loin (évite le moiré des petits motifs à l'horizon)."""
    cam = n.new("ShaderNodeCameraData")
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = near
    mr.inputs["From Max"].default_value = far
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    l.new(cam.outputs["View Distance"], mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_col(n, l, fac, a, b):
    mx = n.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    if isinstance(fac, (int, float)):
        _sock(mx.inputs, "Factor_Float").default_value = fac
    else:
        l.new(fac, _sock(mx.inputs, "Factor_Float"))
    for ident, v in (("A_Color", a), ("B_Color", b)):
        if isinstance(v, tuple):
            _sock(mx.inputs, ident).default_value = v
        else:
            l.new(v, _sock(mx.inputs, ident))
    return _sock(mx.outputs, "Result_Color")


def _math(n, l, op, a, b=None):
    m = n.new("ShaderNodeMath")
    m.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            l.new(v, m.inputs[i])
    return m.outputs[0]


def _maprange(n, l, v, a, b, c, d, smooth=False):
    mr = n.new("ShaderNodeMapRange")
    if smooth:
        mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = a
    mr.inputs["From Max"].default_value = b
    mr.inputs["To Min"].default_value = c
    mr.inputs["To Max"].default_value = d
    l.new(v, mr.inputs["Value"])
    return mr.outputs["Result"]


def mat_plots(E, color, pitch=1.0, near=18.0, far=55.0, cosmos=False):
    """Plaque à plots (sol, trottoirs, toits) : relief par bump procédural, aucun polygone en plus."""
    key = ("plots", color, pitch, cosmos)
    if key in _MATS:
        return _MATS[key]
    m, n, l, bsdf = _new_mat(f"plots_{len(_MATS)}")
    base = (*E.rgb(color), 1.0)
    dark = tuple(c * 0.72 for c in base[:3]) + (1.0,)
    tc = n.new("ShaderNodeTexCoord")
    vm = n.new("ShaderNodeVectorMath")
    vm.operation = "SCALE"
    l.new(tc.outputs["Object"], vm.inputs[0])
    vm.inputs[3].default_value = 1.0 / pitch
    fr = n.new("ShaderNodeVectorMath")
    fr.operation = "FRACTION"
    l.new(vm.outputs[0], fr.inputs[0])
    sub = n.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    l.new(fr.outputs[0], sub.inputs[0])
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    mul = n.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    l.new(sub.outputs[0], mul.inputs[0])
    mul.inputs[1].default_value = (1.0, 1.0, 0.0)
    ln = n.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    l.new(mul.outputs[0], ln.inputs[0])
    d = ln.outputs["Value"]
    h = _maprange(n, l, d, 0.27, 0.31, 1.0, 0.0, smooth=True)
    ring = _math(n, l, "MULTIPLY", _maprange(n, l, d, 0.30, 0.33, 0.0, 1.0), _maprange(n, l, d, 0.33, 0.40, 1.0, 0.0))
    fade = _fondu(n, l, near, far)
    col = _mix_col(n, l, _math(n, l, "MULTIPLY", ring, fade), base, dark)
    l.new(col, bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.06
    l.new(_math(n, l, "MULTIPLY", fade, 0.85), bump.inputs["Strength"])
    l.new(h, bump.inputs["Height"])
    l.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _plastique(bsdf, 0.34)
    if cosmos:                     # sol cosmique : poussière d'étoiles qui brille
        vo = n.new("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 0.35
        l.new(tc.outputs["Object"], vo.inputs["Vector"])
        st = _maprange(n, l, vo.outputs["Distance"], 0.0, 0.07, 2.5, 0.0)
        bsdf.inputs["Emission Color"].default_value = (*E.rgb("#FFE9A8"), 1.0)
        l.new(st, bsdf.inputs["Emission Strength"])
    m.diffuse_color = base
    _MATS[key] = m
    return m


def mat_tatami(E):
    if "tatami" in _MATS:
        return _MATS["tatami"]
    m, n, l, bsdf = _new_mat("tatami")
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick")
    br.offset = 0.5
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    br.inputs["Color1"].default_value = (*E.rgb("#8DBF5A"), 1)
    br.inputs["Color2"].default_value = (*E.rgb("#D9C27A"), 1)
    br.inputs["Mortar"].default_value = (*E.rgb("#3B4A2A"), 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.04
    br.inputs["Brick Width"].default_value = 4.0
    br.inputs["Row Height"].default_value = 2.0
    br.inputs["Bias"].default_value = -0.4
    l.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    m.diffuse_color = (*E.rgb("#8DBF5A"), 1)
    _MATS["tatami"] = m
    return m


def mat_brique(E, color):
    """Façade en briques de plastique (texture procédurale + relief des joints), fondue au loin."""
    key = ("brique", color)
    if key in _MATS:
        return _MATS[key]
    m, n, l, bsdf = _new_mat(f"brique_{len(_MATS)}")
    base = (*E.rgb(color), 1.0) if isinstance(color, str) else tuple(color[:3]) + (1.0,)
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs[0])
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(_math(n, l, "ADD", sep.outputs[0], sep.outputs[1]), comb.inputs[0])
    l.new(sep.outputs[2], comb.inputs[1])
    br = n.new("ShaderNodeTexBrick")
    br.offset = 0.5
    l.new(comb.outputs[0], br.inputs["Vector"])
    br.inputs["Color1"].default_value = base
    br.inputs["Color2"].default_value = tuple(c * 0.88 for c in base[:3]) + (1.0,)
    br.inputs["Mortar"].default_value = tuple(c * 0.62 for c in base[:3]) + (1.0,)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Brick Width"].default_value = 0.95
    br.inputs["Row Height"].default_value = 0.38
    br.inputs["Bias"].default_value = 0.0
    fade = _fondu(n, l, 20.0, 70.0)
    l.new(_mix_col(n, l, fade, base, br.outputs["Color"]), bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.03
    l.new(_math(n, l, "MULTIPLY", fade, 0.5), bump.inputs["Strength"])
    l.new(_math(n, l, "SUBTRACT", 1.0, br.outputs["Fac"]), bump.inputs["Height"])
    l.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _plastique(bsdf, 0.36)
    m.diffuse_color = base
    _MATS[key] = m
    return m


def mat_verre(E, color="#7FB3D9"):
    key = ("verre", color)
    if key not in _MATS:
        m, n, l, bsdf = _new_mat(f"verre_{len(_MATS)}")
        bsdf.inputs["Base Color"].default_value = (*E.rgb(color), 1)
        bsdf.inputs["Roughness"].default_value = 0.06
        bsdf.inputs["Metallic"].default_value = 0.65
        bsdf.inputs["Emission Color"].default_value = (*E.rgb("#BFE3FF"), 1)
        bsdf.inputs["Emission Strength"].default_value = 0.15
        m.diffuse_color = (*E.rgb(color), 1)
        _MATS[key] = m
    return _MATS[key]


def mat_image(E, nom, emit=0.25):
    if nom in _IMG_MATS:
        return _IMG_MATS[nom]
    path = os.path.join(DRAP_DIR, f"{nom}.png")
    m, n, l, bsdf = _new_mat(f"drap_{nom}")
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    l.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    l.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit
    bsdf.inputs["Roughness"].default_value = 0.55
    _IMG_MATS[nom] = m
    return m


# --------------------------------------------------------------------------- briques de base

def _drap_mesh(E, name, w, h, mat, parent, loc, wave=0.18, phase=0.0):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_grid(bm, x_segments=10, y_segments=1, size=0.5, calc_uvs=True)
    for v in bm.verts:
        u = v.co.x + 0.5
        v.co.x = u * w
        v.co.y *= h
        v.co.z = wave * u * math.sin(u * 7.0 + phase)
    return E._finish(name, bm, mat, loc, (90, 0, 0), parent, True)


def drapeau(p, E):
    """Mât + drapeau ondulé (motif PNG) ; « tricolore » reste en géométrie (bandes)."""
    pid, r = E.root(p, "flag")
    h = p.get("height", 6)
    w = p.get("w", 2.4)
    nom = p.get("img", "tricolore")
    E.cyl(pid + "_pole", 0.08 * max(1.0, h / 7), h, (0, 0, h / 2), E.mat("#D8D8D8", 0.3, metal=0.7), r)
    E.cyl(pid + "_knob", 0.14 * max(1.0, h / 7), 0.25 * max(1.0, h / 7), (0, 0, h + 0.1),
          E.mat("#F6C445", 0.3, metal=0.8), r, seg=8)
    if nom == "tricolore" or not os.path.exists(os.path.join(DRAP_DIR, f"{nom}.png")):
        for i, c in enumerate(["#1649FF", "#FFFFFF", "#EF233C"]):
            E.box(pid + f"_s{i}", (w / 3, 0.04, w * 0.66), (0.1 + w / 6 + i * w / 3, 0, h - w * 0.33), E.mat(c, 0.7), r)
        return r
    _drap_mesh(E, pid + "_tissu", w, w * 2 / 3, mat_image(E, nom), r, (0.08, 0, h - w / 3 - 0.05),
               wave=0.12 * w, phase=(hash(pid) % 7))
    return r


def _enseigne(E, pid, txt, loc, w, parent, bg="#C8102E", fg="#FFFDF7", size=None, emit=0.8, depth=0.3):
    hgt = (size or min(1.4, w / max(4, len(txt)) * 1.6)) * 1.7
    E.box(pid + "_bg", (w, depth, hgt), loc, E.mat(bg, 0.4), parent, bevel=0.04)
    t = E.text(pid + "_tx", txt, size or min(1.4, w / max(4, len(txt)) * 1.6),
               (loc[0], loc[1] - depth / 2 - 0.02, loc[2]), E.mat(fg, 0.4, emit), parent, extrude=0.0,
               fontname="Anton-Regular.ttf")
    t.data.resolution_u = 2           # lettres plates, peu de triangles (des centaines d'enseignes)
    return t


def _etoile3d(E, name, r, loc, mat, parent, depth=0.4, rot=(90, 0, 0)):
    bm = bmesh.new()
    pts = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.42
        pts.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), -depth / 2)))
    f = bm.faces.new(pts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in ext["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return E._finish(name, bm, mat, loc, rot, parent, False)


def _arbre_bloc(E, pid, x, y, rnd, parent=None, col=None):
    r = E.empty(pid, (x, y, 0), rnd.uniform(0, 90), parent)
    h = rnd.uniform(2.0, 3.4)
    E.box(pid + "_tr", (0.5, 0.5, h), (0, 0, h / 2), E.mat("#6B4F3A", 0.8), r)
    g = col or rnd.choice(["#3FA34D", "#2E8B57", "#6BBF59", "#4CAF50"])
    s = rnd.uniform(2.4, 3.4)
    E.box(pid + "_c1", (s, s, s * 0.7), (0, 0, h + s * 0.3), E.mat(g, 0.6), r, bevel=0.08)
    E.box(pid + "_c2", (s * 0.65, s * 0.65, s * 0.5), (0, 0, h + s * 0.85), E.mat(g, 0.6), r, bevel=0.08)
    return r


# --------------------------------------------------------------------------- catalogue procédural (lots)
# Chaque générateur : (E, pid, x, y, rnd, th, grand) — façade tournée vers le sud (-Y), d'où viennent les caméras.

def g_immeuble(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d = rnd.uniform(8, 12), rnd.uniform(7, 10)
    h = rnd.uniform(16, 34) if grand else rnd.uniform(7, 15)
    col = rnd.choice(th["couleurs"])
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, col), r)
    E.box(pid + "_roof", (w + 0.5, d + 0.5, 0.5), (0, 0, h + 0.25), mat_plots(E, "#8A8F98", 0.8), r)
    E._windows(pid, r, w, h - 0.8, -d / 2 - 0.02, 1.2, rnd.choice(["#26313F", "#7FB3D9", "#FFE8A3"]),
               max(2, int(w / 2.4)), max(1, int(h / 3.2)))
    r["h"], r["d"] = h, d
    toit = rnd.random()
    if toit < 0.3:
        E.cyl(pid + "_tank", 1.1, 2.2, (rnd.uniform(-2, 2), 0, h + 1.6), E.mat(rnd.choice(th["couleurs"]), 0.4), r)
    elif toit < 0.55:
        drapeau({"id": pid + "_fl", "at": [rnd.uniform(-2, 2), 0, h + 0.5], "height": 4,
                 "img": rnd.choice(th["drapeaux"]), "w": 2.4}, E).parent = r
    elif toit < 0.8:
        _enseigne(E, pid + "_ad", rnd.choice(th["slogans"]), (0, -d / 2 + 0.5, h + 1.6), w * 0.95, r,
                  bg=rnd.choice(th["couleurs"][:3]))
    return r


def g_panneau(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.uniform(-12, 12))
    hp = rnd.uniform(5, 9) if grand else rnd.uniform(3, 5)
    for sx in (-3, 3):
        E.box(pid + f"_p{sx}", (0.35, 0.35, hp), (sx, 0, hp / 2), E.mat("#2B2F36", 0.5), r)
    _enseigne(E, pid + "_b", rnd.choice(th["slogans"]), (0, 0, hp + 1.4), 9.5, r,
              bg=rnd.choice(th["couleurs"][:3]), size=0.95)
    return r


def g_parc(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    E.box(pid + "_pl", (11, 11, 0.3), (0, 0, 0.15), mat_plots(E, "#4CAF50", 1.0), r)
    for i in range(rnd.randint(3, 5)):
        _arbre_bloc(E, f"{pid}_t{i}", rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd, r)
    return r


def g_drapeau_geant(E, pid, x, y, rnd, th, grand):
    h = rnd.uniform(14, 22)
    return drapeau({"id": pid, "at": [x, y], "height": h, "w": h * 0.45, "img": rnd.choice(th["drapeaux"])}, E)


# — Mélenchonville : blocs « soviétiques », hologrammes, drapeaux rouges et palestiniens
def g_bloc_sovietique(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d = rnd.uniform(12, 16), rnd.uniform(7, 9)
    h = rnd.uniform(18, 30) if grand else rnd.uniform(9, 15)
    gris = rnd.choice(["#B9B4AA", "#A8A39A", "#C9C3B8"])
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, gris), r)
    E.box(pid + "_roof", (w + 0.4, d + 0.4, 0.4), (0, 0, h + 0.2), mat_plots(E, "#7E7A72", 0.8), r)
    E._windows(pid, r, w, h - 0.6, -d / 2 - 0.02, 1.0, "#2F3440", max(3, int(w / 2.0)), max(2, int(h / 2.8)),
               win=(0.9, 1.1))
    E.box(pid + "_ban", (2.2, 0.15, h * 0.7), (w * 0.3, -d / 2 - 0.12, h * 0.55), E.mat("#C8102E", 0.5), r)
    E.text(pid + "_bant", "\n".join(rnd.choice(["TAXONS", "PEUPLE", "NATIONALISÉ", "RÉVOLUTION"])), 0.9,
           (w * 0.3, -d / 2 - 0.22, h * 0.55), E.mat("#F6C445", 0.4, 0.8), r, fontname="Anton-Regular.ttf",
           extrude=0.0).data.resolution_u = 2
    _etoile3d(E, pid + "_star", 1.8, (0, 0, h + 2.4), E.mat("#E4312B", 0.3, 1.2), r)
    return r


def g_tour_hologramme(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    h = rnd.uniform(14, 22)
    E.cyl(pid + "_mat", 1.0, h, (0, 0, h / 2), E.mat("#2B2F36", 0.4, metal=0.6), r, seg=8)
    E.cyl(pid + "_cone", 3.0, 3.0, (0, 0, h + 1.5), E.mat("#9BE7FF", 0.2, 2.2), r, r2=0.8, seg=24)
    E.sphere(pid + "_holo", 2.6, (0, 0, h + 5.2), E.mat("#9BE7FF", 0.2, 3.0), r)
    _enseigne(E, pid + "_s", "HOLOGRAMME", (0, -1.2, 3.5), 5.5, r, bg="#0B1B3F", fg="#58D3FF")
    return r


# — Marineville / Zemmourville : contrôles partout, murs, douanes, remparts
def g_checkpoint(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.choice([0, 0, 90, -90]))
    E.box(pid + "_cab", (2.6, 2.4, 2.8), (0, 0, 1.4), mat_brique(E, rnd.choice(["#E8DCC6", "#F4F1E8", "#D8CCB2"])), r)
    E.box(pid + "_vit", (2.0, 0.1, 1.0), (0, -1.22, 1.9), E.mat("#7FB3D9", 0.1, 0.2), r)
    E.box(pid + "_toit", (3.2, 3.0, 0.3), (0, 0, 2.95), E.mat("#22306B", 0.4), r)
    for i in range(6):
        E.box(pid + f"_bar{i}", (0.9, 0.18, 0.18), (1.9 + i * 0.9, -1.4, 1.1),
              E.mat("#EF233C" if i % 2 == 0 else "#FFFDF7", 0.4), r)
    E.box(pid + "_post", (0.3, 0.3, 1.2), (1.5, -1.4, 0.6), E.mat("#2B2F36", 0.5), r)
    _enseigne(E, pid + "_s", rnd.choice(["CONTRÔLE", "PAPIERS SVP", "DOUANE", "CONTRÔLE N°2"]), (0, -1.3, 3.8), 4.2,
              r, bg="#F2D300", fg="#111111", emit=0.2)
    drapeau({"id": pid + "_fl", "at": [-1.6, 0.8], "height": 5, "img": rnd.choice(th["drapeaux"]), "w": 1.8}, E).parent = r
    return r


def g_mur_frontiere(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    L = rnd.uniform(14, 20)
    E.box(pid + "_mur", (L, 1.2, 6.5), (0, 0, 3.25), mat_brique(E, "#D8D2C4"), r)
    for i in range(int(L / 2)):
        E.box(pid + f"_bar{i}", (0.25, 0.25, 1.6), (-L / 2 + 1 + i * 2, 0, 7.3), E.mat("#4A4F57", 0.4, metal=0.6), r)
    tour = E.empty(pid + "_tour", (L / 2 + 1.5, 0, 0), 0, r)
    E.box(pid + "_tb", (2.4, 2.4, 10), (0, 0, 5), mat_brique(E, "#BFB6A8"), tour)
    E.box(pid + "_tc", (3.4, 3.4, 2.2), (0, 0, 11.1), E.mat("#22306B", 0.4), tour)
    E.cyl(pid + "_beam", 1.2, 9, (0, -4.5, 7.5), E.mat("#FFF6C9", 0.2, 1.6), tour, r2=0.35,
          rot=(70, 0, 0), seg=16)
    _enseigne(E, pid + "_s", rnd.choice(["FRONTIÈRE", "FRONTIÈRE ICI", "FRONTIÈRE (ENCORE)"]), (0, -0.7, 4.2),
              8.5, r, bg="#22306B")
    return r


def g_boulangerie_papiers(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d, h = 10, 7, 6.5
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, "#F6E3C5"), r)
    E.box(pid + "_win", (w * 0.8, 0.1, h * 0.5), (0, -d / 2 - 0.02, h * 0.4), E.mat("#26313F", 0.2), r)
    _enseigne(E, pid + "_s", "BOULANGERIE", (0, -d / 2 - 0.2, h - 0.8), w * 0.8, r, bg="#22306B")
    g_checkpoint(E, pid + "_cp", -2.5, -d / 2 - 3.5, rnd, th, grand).parent = r
    _enseigne(E, pid + "_pap", "PAPIERS SVP", (3.3, -d / 2 - 2.5, 2.3), 3.6, r, bg="#F2D300", fg="#111111", emit=0.2)
    return r


def g_rempart(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    L, H = rnd.uniform(14, 20), rnd.uniform(7, 10)
    pierre = mat_brique(E, rnd.choice(["#BFAF8E", "#CDBFA3", "#B8A68A"]))
    E.box(pid + "_mur", (L, 3, H), (0, 0, H / 2), pierre, r)
    for i in range(int(L / 1.6)):
        E.box(pid + f"_cr{i}", (0.8, 3, 1.0), (-L / 2 + 0.4 + i * 1.6, 0, H + 0.5), pierre, r)
    for sx in (-1, 1):
        E.cyl(pid + f"_tour{sx}", 2.4, H + 4, (sx * L / 2, 0, (H + 4) / 2), pierre, r, seg=16)
        E.cyl(pid + f"_toit{sx}", 2.9, 3.5, (sx * L / 2, 0, H + 5.75), E.mat("#5A3D2B", 0.5), r, r2=0.05, seg=16)
    if rnd.random() < 0.5:
        _enseigne(E, pid + "_s", rnd.choice(th["slogans"]), (0, -1.7, H * 0.55), L * 0.6, r, bg="#3A2A1A",
                  fg="#E9DFC8")
    return r


def g_donjon(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    s, H = rnd.uniform(7, 10), rnd.uniform(14, 24) if grand else rnd.uniform(10, 14)
    pierre = mat_brique(E, rnd.choice(["#BFAF8E", "#CDBFA3"]))
    E.box(pid + "_body", (s, s, H), (0, 0, H / 2), pierre, r)
    for i in range(4):
        for j in (-1, 1):
            E.box(pid + f"_cr{i}{j}", (s / 8, 0.8, 1.0), (-s / 2 + s / 8 + i * s / 4, j * (s / 2 - 0.4), H + 0.5),
                  pierre, r)
    E.box(pid + "_porte", (2.6, 0.2, 3.8), (0, -s / 2 - 0.05, 1.9), E.mat("#3A2A1A", 0.7), r)
    drapeau({"id": pid + "_fl", "at": [0, 0, H], "height": 5, "img": rnd.choice(th["drapeaux"]), "w": 2.6},
            E).parent = r
    return r


def g_vieille_voiture(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.choice([0, 180, 20]))
    c = E.mat(rnd.choice(["#D8CCB2", "#6B8F71", "#8C2F2F", "#2F4A6B", "#E9DFC8"]), 0.3)
    E.box(pid + "_caisse", (4.0, 1.9, 0.9), (0, 0, 0.85), c, r, bevel=0.3)
    E.sphere(pid + "_toit", 1.0, (-0.2, 0, 1.35), c, r, scale=(1.4, 0.9, 0.6))
    for sx in (-1.3, 1.3):
        for sy in (-0.95, 0.95):
            E.cyl(pid + f"_r{sx}{sy}", 0.42, 0.3, (sx, sy, 0.42), E.mat("#1F1F24", 0.6), r, rot=(90, 0, 0), seg=16)
    for sy in (-0.6, 0.6):
        E.sphere(pid + f"_ph{sy}", 0.2, (2.0, sy, 0.95), E.mat("#FFF1C9", 0.2, 2.0), r)
    return r


# — Macronville : tours de verre, banques, péages, tout est privatisé
def g_tour_verre(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w = rnd.uniform(8, 12)
    h = rnd.uniform(30, 60) if grand else rnd.uniform(14, 24)
    verre = mat_verre(E, rnd.choice(["#7FB3D9", "#5E8FB8", "#9EC9E8", "#3E6E9E"]))
    if rnd.random() < 0.5:
        E.box(pid + "_body", (w, w, h), (0, 0, h / 2), verre, r)
    else:
        E.cyl(pid + "_body", w / 2, h, (0, 0, h / 2), verre, r, seg=24)
    for k in range(int(h / 4)):
        E.box(pid + f"_bande{k}", (w + 0.1, w + 0.1, 0.18), (0, 0, 2 + k * 4), E.mat("#DDE8F2", 0.2, metal=0.8), r)
    if rnd.random() < 0.6:
        _enseigne(E, pid + "_s", rnd.choice(["PRIVATISÉ", "START-UP", "BANQUE", "HOLDING", "CONSULTING"]),
                  (0, -w / 2 - 0.3, h * 0.82), w * 0.95, r, bg="#0B1B3F", fg="#F6C445")
    return r


def g_banque(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d, h = rnd.uniform(14, 18), 9, rnd.uniform(9, 12)
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, "#F2F5F8"), r)
    for i in range(6):
        E.cyl(pid + f"_col{i}", 0.5, h * 0.75, (-w / 2 + 1.4 + i * (w - 2.8) / 5, -d / 2 - 1, h * 0.375 + 0.6),
              E.mat("#FFFDF7", 0.4), r)
    E.box(pid + "_marches", (w, 2.5, 0.6), (0, -d / 2 - 1.2, 0.3), E.mat("#DDE8F2", 0.5), r)
    E.prism(pid + "_fronton", w + 0.6, 2.6, 2.6, (0, -d / 2 + 0.2, h), E.mat("#FFFDF7", 0.4), r)
    _enseigne(E, pid + "_s", rnd.choice(["BANQUE", "BANQUE PRIVÉE", "PRIVATISÉ"]), (0, -d / 2 - 1.4, h * 0.82),
              w * 0.6, r, bg="#0B1B3F", fg="#F6C445")
    return r


def g_peage(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    E.box(pid + "_auvent", (14, 6, 0.6), (0, 0, 5.2), E.mat("#1649FF", 0.4), r)
    _enseigne(E, pid + "_s", rnd.choice(["PÉAGE", "PÉAGE PIÉTON", "PÉAGE DU TROTTOIR"]), (0, -3.2, 5.2), 10, r,
              bg="#0B1B3F", fg="#F6C445", size=0.9)
    for i, sx in enumerate((-5, 0, 5)):
        E.box(pid + f"_cab{i}", (1.6, 2.4, 2.6), (sx, 0, 1.3), E.mat("#F2F5F8", 0.4), r)
        E.box(pid + f"_pil{i}", (0.3, 0.3, 4.0), (sx, 0, 3.2), E.mat("#2B2F36", 0.4), r)
        for k in range(4):
            E.box(pid + f"_bar{i}{k}", (0.8, 0.15, 0.15), (sx + 1.2 + k * 0.8, -1.3, 1.0),
                  E.mat("#EF233C" if k % 2 == 0 else "#FFFDF7", 0.4), r)
        E.text(pid + f"_prix{i}", rnd.choice(["2,40 €", "4,90 €", "9,99 €"]), 0.4, (sx, -1.25, 2.0),
               E.mat("#7CFC9A", 0.3, 2.0), r, fontname="Anton-Regular.ttf")
    return r


# — Bardellaville : la ville « zéro pli » — immeubles en costume-cravate, pelouses repassées, haies au cordeau
def g_immeuble_costume(E, pid, x, y, rnd, th, grand):
    """Un immeuble habillé : veste, chemise blanche, cravate, boutons dorés, pochette."""
    r = E.empty(pid, (x, y, 0), 0)
    w, d = rnd.uniform(9, 13), rnd.uniform(7, 9)
    h = rnd.uniform(18, 32) if grand else rnd.uniform(9, 15)
    veste = rnd.choice(["#1B2A4A", "#22306B", "#2B2F36", "#1F3B73"])
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, veste), r)
    E.box(pid + "_col", (w * 0.5, d * 0.7, 0.9), (0, 0, h + 0.45), E.mat("#FFFDF7", 0.35), r)   # col de chemise
    yf = -d / 2 - 0.05
    E.prism(pid + "_chem", w * 0.46, h * 0.42, 0.12, (0, yf, h), E.mat("#FFFDF7", 0.35), r, rot=(0, 180, 0))
    cr = E.mat(rnd.choice(["#1649FF", "#C8102E", "#0B1B3F"]), 0.3)
    E.box(pid + "_noeud", (w * 0.1, 0.3, w * 0.09), (0, yf - 0.12, h - w * 0.06), cr, r)
    E.box(pid + "_cravate", (w * 0.09, 0.22, h * 0.34), (0, yf - 0.14, h - w * 0.1 - h * 0.17), cr, r)
    E.box(pid + "_pointe", (w * 0.09, 0.22, w * 0.09), (0, yf - 0.14, h - w * 0.1 - h * 0.34), cr, r,
          rot=(0, 45, 0))
    rev = E.mat(veste, 0.25)
    for sx in (-1, 1):
        E.box(pid + f"_revers{sx}", (w * 0.08, 0.2, h * 0.36), (sx * w * 0.15, yf - 0.08, h * 0.8), rev, r,
              rot=(0, sx * 18, 0))
    for k in range(3):
        E.cyl(pid + f"_bouton{k}", w * 0.035, 0.2, (w * 0.06, yf - 0.1, h * (0.42 - k * 0.12)),
              E.mat("#F6C445", 0.25, metal=0.9), r, rot=(90, 0, 0), seg=12)
    E.box(pid + "_pochette", (w * 0.14, 0.2, w * 0.06), (-w * 0.3, yf - 0.1, h * 0.62), E.mat("#FFFDF7", 0.3), r)
    if rnd.random() < 0.35:
        _enseigne(E, pid + "_s", rnd.choice(["TENUE CORRECTE EXIGÉE", "ZÉRO PLI", "CRAVATE OBLIGATOIRE"]),
                  (0, yf - 0.3, 2.2), w * 0.8, r, bg="#FFFDF7", fg="#1B2A4A", size=0.7)
    r["h"], r["d"] = h, d
    return r


def g_fer_geant(E, pid, x, y, rnd, th, grand):
    """Fer à repasser géant qui repasse la pelouse : une bande d'herbe parfaitement lisse derrière lui."""
    r = E.empty(pid, (x, y, 0), rnd.uniform(-30, 30))
    s = rnd.uniform(1.6, 2.4) * (1.5 if grand else 1)
    E.box(pid + "_lisse", (2.6 * s, 9 * s, 0.06), (0, 4.5 * s, 0.04), E.mat("#7EDB6A", 0.15), r)
    E.cyl(pid + "_semelle", 1.6 * s, 0.5 * s, (0, -0.2 * s, 0.25 * s), E.mat("#C9CED6", 0.15, metal=0.9), r,
          seg=3, rot=(0, 0, 90))
    E.cyl(pid + "_coque", 1.45 * s, 1.0 * s, (0, -0.1 * s, 1.0 * s), E.mat("#1649FF", 0.25), r, r2=0.75 * s, seg=3,
          rot=(0, 0, 90))
    fil = E.mat("#111827", 0.5)                         # le fil, jusqu'à une prise géante
    E.cyl(pid + "_fil", 0.12 * s, 7 * s, (0, 4.6 * s, 0.25 * s), fil, r, rot=(90, 0, 0), seg=8)
    E.box(pid + "_prise", (1.2 * s, 0.8 * s, 1.2 * s), (0, 8.4 * s, 0.6 * s), E.mat("#FFFDF7", 0.4), r, bevel=0.1)
    E.box(pid + "_poignee", (0.35 * s, 2.0 * s, 0.35 * s), (0, 0.3 * s, 2.3 * s), E.mat("#FFFDF7", 0.3), r)
    for k, yy in enumerate((-0.4, 1.0)):
        E.box(pid + f"_pied{k}", (0.3 * s, 0.3 * s, 0.9 * s), (0, yy * s, 1.75 * s), E.mat("#FFFDF7", 0.3), r)
    vap = E.mat("#E8F4FF", 0.3, 0.6)
    for k in range(3):                                  # petits jets de vapeur à la pointe
        E.sphere(pid + f"_vap{k}", (0.22 + 0.08 * k) * s, (0, -1.9 * s - k * 0.3 * s, (0.6 + k * 0.5) * s), vap, r)
    _enseigne(E, pid + "_s", "PELOUSE REPASSÉE", (3.4 * s, 0, 1.6 * s), 7, r, bg="#1B2A4A", fg="#FFFDF7", size=0.7)
    return r


def g_haie_cubique(E, pid, x, y, rnd, th, grand):
    """Haies taillées au millimètre, avec la règle et le panneau de l'inspecteur des plis."""
    r = E.empty(pid, (x, y, 0), rnd.choice([0, 90]))
    c = rnd.uniform(1.6, 2.4)
    vert = E.mat("#2E8B57", 0.45)
    for i in range(5):
        E.box(pid + f"_h{i}", (c, c, c), (-5 + i * 2.5, 0, c / 2), vert, r, bevel=0.03)
    E.box(pid + "_regle", (12, 0.5, 0.12), (0, -1.6, 0.9 + c / 2), E.mat("#F6C445", 0.4), r)
    for k in range(13):
        E.box(pid + f"_gr{k}", (0.06, 0.52, 0.14), (-6 + k, -1.6, 0.92 + c / 2), E.mat("#111827", 0.4), r)
    _enseigne(E, pid + "_s", rnd.choice(["ZÉRO PLI", "TAILLÉ AU CORDEAU", "PLI = 135 €"]), (0, -1.2, c + 2.6), 6, r,
              bg="#FFFDF7", fg="#1B2A4A", size=0.75)
    return r


# — Glucksmannville : bobo — cafés, vélos, toits végétaux, éoliennes
def _velo(E, pid, x, y, parent, col):
    r = E.empty(pid, (x, y, 0), 0, parent)
    m = E.mat(col, 0.3)
    for sx in (-0.55, 0.55):
        E.torus(pid + f"_r{sx}", 0.36, 0.05, (sx, 0, 0.42), E.mat("#1F1F24", 0.5), r, rot=(90, 0, 0), seg=20, ring=6)
    E.box(pid + "_cadre", (1.1, 0.07, 0.07), (0, 0, 0.7), m, r)
    E.box(pid + "_selle", (0.3, 0.14, 0.07), (-0.3, 0, 0.95), E.mat("#5A3D2B", 0.5), r)
    E.box(pid + "_tige", (0.07, 0.07, 0.35), (-0.3, 0, 0.8), m, r)
    E.box(pid + "_guid", (0.07, 0.5, 0.07), (0.45, 0, 1.0), m, r)
    return r


def g_cafe_bobo(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d, h = rnd.uniform(9, 12), 7, rnd.uniform(6, 9)
    col = rnd.choice(th["couleurs"])
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, col), r)
    E.box(pid + "_win", (w * 0.8, 0.1, h * 0.5), (0, -d / 2 - 0.02, h * 0.38), E.mat("#26313F", 0.2), r)
    E.box(pid + "_toit", (w, d, 0.6), (0, 0, h + 0.3), mat_plots(E, "#6BBF59", 0.8), r)
    for i in range(3):
        a = _arbre_bloc(E, f"{pid}_pl{i}", -w / 3 + i * w / 3, 0, rnd, r, "#3FA34D")
        a.scale = (0.5, 0.5, 0.5)
        a.location.z = h + 0.6
    _enseigne(E, pid + "_s", rnd.choice(["OAT LATTE 7 €", "BIO", "VEGAN", "FRIPERIE", "CÉRAMIQUE", "KOMBUCHA",
                                         "CONCEPT STORE", "MATCHA BAR"]),
              (0, -d / 2 - 0.2, h - 0.9), w * 0.8, r, bg=rnd.choice(["#9BC46B", "#E8C9C0", "#B9A68A"]), fg="#2B2B2B",
              emit=0.1)
    for i in range(2):
        _velo(E, f"{pid}_v{i}", -2 + i * 4, -d / 2 - 2.2, r, rnd.choice(["#9BC46B", "#E8C9C0", "#F2B134"]))
    for i in range(3):
        E.box(pid + f"_bac{i}", (1.4, 0.8, 0.6), (-w / 3 + i * w / 3, -d / 2 - 0.8, 0.3), E.mat("#8E5B45", 0.6), r)
        E.box(pid + f"_herbe{i}", (1.3, 0.7, 0.5), (-w / 3 + i * w / 3, -d / 2 - 0.8, 0.75), E.mat("#4CAF50", 0.6), r)
    return r


def g_toit_vegetal(E, pid, x, y, rnd, th, grand):
    r = g_immeuble(E, pid, x, y, rnd, th, grand)
    top = r["h"] + 0.5
    for i in range(rnd.randint(3, 6)):
        _arbre_bloc(E, f"{pid}_v{i}", rnd.uniform(-3, 3), rnd.uniform(-2.5, 2.5), rnd, r).location.z = top
    return r


def g_eolienne(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.uniform(-20, 20))
    h = rnd.uniform(18, 28)
    E.cyl(pid + "_mat", 0.7, h, (0, 0, h / 2), E.mat("#F4F1E8", 0.3), r, r2=0.4)
    hub = E.empty(pid + "_hub", (0, -0.8, h), 0, r)
    E.box(pid + "_nac", (1.2, 2.2, 1.2), (0, 0.8, 0), E.mat("#F4F1E8", 0.3), hub)
    for k in range(3):
        b = E.box(pid + f"_pale{k}", (0.6, 0.2, h * 0.38), (0, 0, 0), E.mat("#FFFDF7", 0.3), hub)
        a = math.radians(k * 120 + rnd.uniform(0, 120))
        b.location = (math.sin(a) * h * 0.19, -0.2, math.cos(a) * h * 0.19)
        b.rotation_euler = (0, a, 0)
    hub.rotation_mode = "XYZ"
    hub.keyframe_insert("rotation_euler", index=1, frame=1)
    hub.rotation_euler.y = math.radians(360 * 8)
    hub.keyframe_insert("rotation_euler", index=1, frame=1800)
    return r


def g_velos(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.choice([0, 90]))
    E.box(pid + "_piste", (12, 3, 0.08), (0, 0, 0.05), E.mat("#2E9D5A", 0.6), r)
    for i in range(rnd.randint(4, 8)):
        _velo(E, f"{pid}_v{i}", -5 + i * 1.4, rnd.uniform(-0.8, 0.8), r,
              rnd.choice(["#9BC46B", "#E8C9C0", "#F2B134", "#7FDBFF", "#FFFDF7"]))
    return r


# — Rinerville : dojos, podiums, ceintures noires
def g_dojo(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d, h = rnd.uniform(10, 14), 9, rnd.uniform(5, 7)
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, rnd.choice(["#FFFDF7", "#F6F1E7", "#E9EEF5"])), r)
    toit = E.mat(rnd.choice(["#2B2F36", "#8C2F2F", "#1649FF"]), 0.4)
    E.box(pid + "_t1", (w + 3, d + 3, 0.6), (0, 0, h + 0.3), toit, r)
    E.prism(pid + "_t2", d + 2, 3.0, w + 1, (0, 0, h + 0.6), toit, r, rot=(0, 0, 90))
    E.box(pid + "_ceinture", (w + 0.1, d + 0.1, 0.5), (0, 0, h * 0.62), E.mat("#111827", 0.5), r)
    E.box(pid + "_porte", (3.0, 0.2, 3.2), (0, -d / 2 - 0.05, 1.6), E.mat("#8E5B45", 0.5), r)
    _enseigne(E, pid + "_s", rnd.choice(["DOJO MUNICIPAL", "DOJO", "SALLE DE CHUTE", "TATAMI 24/24"]),
              (0, -d / 2 - 0.25, h * 0.85), w * 0.7, r, bg="#111827", fg="#FFFDF7")
    return r


def g_podium(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    s = rnd.uniform(1.6, 2.8)
    for i, (sx, h, c, txt) in enumerate(((0, 3, "#F6C445", "1"), (-3.2, 2, "#C9CED6", "2"), (3.2, 1.4, "#C98A4B", "3"))):
        E.box(pid + f"_m{i}", (3.2 * s / 2, 3 * s / 2, h * s), (sx * s / 2, 0, h * s / 2), E.mat("#FFFDF7", 0.3), r)
        E.text(pid + f"_n{i}", txt, 1.3 * s / 2, (sx * s / 2, -1.6 * s / 2, h * s * 0.55), E.mat("#1649FF", 0.3), r,
               fontname="Anton-Regular.ttf")
        E.cyl(pid + f"_med{i}", 0.9 * s / 2, 0.25, (sx * s / 2, 0, h * s + 1.2 * s / 2), E.mat(c, 0.2, metal=0.9), r,
              rot=(90, 0, 0))
    return r


# — Durifville : ovnis, cristaux, pyramides
def g_ovni(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.uniform(0, 360))
    z = rnd.uniform(14, 26)
    disc = E.empty(pid + "_d", (0, 0, z), 0, r)
    E.sphere(pid + "_coque", 4.0, (0, 0, 0), E.mat("#C9CED6", 0.2, metal=0.8), disc, scale=(1, 1, 0.25))
    E.sphere(pid + "_dome", 1.8, (0, 0, 0.8), E.mat("#7FDBFF", 0.1, 1.5), disc, scale=(1, 1, 0.8))
    E.torus(pid + "_feux", 3.6, 0.18, (0, 0, -0.2), E.mat(rnd.choice(["#7BE07B", "#FF8FD8", "#FFE066"]), 0.2, 5.0),
            disc, seg=32, ring=6)
    E.cyl(pid + "_rayon", 1.4, z, (0, 0, -z / 2), E.mat("#C9FFC9", 0.2, 1.4), disc, r2=0.5, seg=24)
    disc.keyframe_insert("location", index=2, frame=1)
    for fc in E._fcurves(disc):
        if fc.data_path == "location":
            m = fc.modifiers.new("NOISE")
            m.scale, m.strength = 40, 1.2
    return r


def g_cristal(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.uniform(0, 360))
    for i in range(rnd.randint(3, 6)):
        h = rnd.uniform(3, 10) * (1.6 if grand else 1)
        c = rnd.choice(["#B983FF", "#7FDBFF", "#FF8FD8", "#7BE07B"])
        cr = E.cyl(pid + f"_c{i}", rnd.uniform(0.6, 1.3), h, (rnd.uniform(-2.5, 2.5), rnd.uniform(-2.5, 2.5), h / 2),
                   E.mat(c, 0.1, 1.8), r, r2=0.05, seg=6)
        cr.rotation_euler = (math.radians(rnd.uniform(-18, 18)), math.radians(rnd.uniform(-18, 18)), 0)
    return r


def g_pyramide(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 45)
    h = rnd.uniform(14, 24) if grand else rnd.uniform(7, 11)
    E.cyl(pid + "_p", h * 0.8, h, (0, 0, h / 2), mat_brique(E, rnd.choice(["#FFE066", "#F5E9FF", "#E9C46A"])), r,
          r2=0.01, seg=4)
    E.sphere(pid + "_oeil", h * 0.09, (0, 0, h * 0.95), E.mat("#FFE066", 0.2, 6.0), r)
    return r


# — Lisnardville : Cannes partout — tapis rouge, palaces, palmiers, yachts garés sur le trottoir, broyeuses à normes
def _palmier(E, pid, x, y, rnd, parent=None, h=None):
    r = E.empty(pid, (x, y, 0), rnd.uniform(0, 360), parent)
    h = h or rnd.uniform(6, 10)
    tronc = E.mat("#A9825A", 0.7)
    n = 5
    for k in range(n):
        E.cyl(pid + f"_t{k}", 0.38 - k * 0.03, h / n + 0.1, (k * 0.12, 0, h / n * (k + 0.5)), tronc, r, seg=8)
    feuille = E.mat(rnd.choice(["#2E8B57", "#3FA34D", "#2F9E44"]), 0.5)
    for k in range(7):
        a = k * 360 / 7
        f = E.empty(pid + f"_f{k}", (n * 0.12, 0, h), a, r)
        E.box(pid + f"_fb{k}", (3.4, 0.7, 0.12), (1.6, 0, -0.5), feuille, f, rot=(0, 22, 0))
    return r


def g_palmiers(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    for i in range(rnd.randint(3, 5)):
        _palmier(E, f"{pid}_p{i}", rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd, r,
                 h=rnd.uniform(8, 14) if grand else None)
    return r


def g_palace(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), 0)
    w, d = rnd.uniform(14, 20), rnd.uniform(8, 10)
    h = rnd.uniform(16, 26) if grand else rnd.uniform(9, 14)
    E.box(pid + "_body", (w, d, h), (0, 0, h / 2), mat_brique(E, rnd.choice(["#F4EBDD", "#FFFDF7", "#F2D6C1"])), r)
    E._windows(pid, r, w, h - 1.0, -d / 2 - 0.02, 2.0, "#7FB3D9", max(3, int(w / 2.6)), max(2, int(h / 3.0)))
    for k in range(max(2, int(h / 3.0))):
        E.box(pid + f"_balc{k}", (w * 0.96, 1.0, 0.18), (0, -d / 2 - 0.5, 1.9 + k * 3.0), E.mat("#FFFDF7", 0.4), r)
    E.box(pid + "_auvent", (w * 0.5, 2.4, 0.4), (0, -d / 2 - 1.2, 3.4), E.mat("#C8102E", 0.4), r)
    E.box(pid + "_tapis", (3.0, 9, 0.06), (0, -d / 2 - 4.5, 0.05), E.mat("#B3122E", 0.7), r)
    for sx in (-2.0, 2.0):
        for k in range(3):
            E.cyl(pid + f"_pot{sx}{k}", 0.12, 1.1, (sx, -d / 2 - 2 - k * 3, 0.55), E.mat("#F6C445", 0.2, metal=0.9),
                  r, seg=8)
    _enseigne(E, pid + "_s", rnd.choice(["GRAND HÔTEL", "PALACE", "SUITE ROYALE", "HÔTEL ZÉRO NORME"]),
              (0, -d / 2 - 0.3, h - 1.2), w * 0.7, r, bg="#0B1B3F", fg="#F6C445", size=1.0)
    drapeau({"id": pid + "_fl", "at": [0, 0, h + 0.3], "height": 5, "img": rnd.choice(th["drapeaux"]), "w": 3},
            E).parent = r
    r["h"], r["d"] = h, d
    return r


def g_yacht(E, pid, x, y, rnd, th, grand):
    """Yacht garé sur le trottoir : plus de normes, plus de port."""
    r = E.empty(pid, (x, y, 0), rnd.uniform(-20, 20))
    s = rnd.uniform(1.0, 1.4) * (1.5 if grand else 1)
    blanc = E.mat("#FFFDF7", 0.2)
    E.box(pid + "_coque", (12 * s, 3.6 * s, 2.0 * s), (0, 0, 1.5 * s), blanc, r, bevel=0.3)
    E.cyl(pid + "_proue", 1.8 * s, 2.0 * s, (6.4 * s, 0, 1.5 * s), blanc, r, seg=3)
    E.box(pid + "_ligne", (12.2 * s, 3.7 * s, 0.3 * s), (0, 0, 0.9 * s), E.mat("#0B1B3F", 0.3), r)
    E.box(pid + "_pont1", (7 * s, 3.0 * s, 1.4 * s), (-0.8 * s, 0, 3.2 * s), blanc, r, bevel=0.2)
    E.box(pid + "_vitres", (7.1 * s, 3.1 * s, 0.5 * s), (-0.8 * s, 0, 3.3 * s), E.mat("#1F2A38", 0.1), r)
    E.box(pid + "_pont2", (3.6 * s, 2.4 * s, 1.0 * s), (-1.5 * s, 0, 4.4 * s), blanc, r, bevel=0.15)
    for k in range(4):                                   # cales sous la coque : il est bien garé sur le bitume
        E.box(pid + f"_cale{k}", (0.6 * s, 3.0 * s, 0.5 * s), ((-4.5 + k * 3) * s, 0, 0.25 * s),
              E.mat("#8E5B45", 0.7), r)
    _enseigne(E, pid + "_s", rnd.choice(["STATIONNEMENT LIBRE", "GARÉ EN DOUBLE FILE", "ZÉRO NORME, ZÉRO PORT"]),
              (0, -2.2 * s, 6.6 * s), 8, r, bg="#C8102E", fg="#FFFDF7", size=0.7)
    return r


def g_broyeuse(E, pid, x, y, rnd, th, grand):
    """Broyeuse à normes géante : piles de formulaires dessus, lanières de papier dessous."""
    r = E.empty(pid, (x, y, 0), rnd.uniform(-10, 10))
    s = rnd.uniform(1.4, 2.0) * (1.4 if grand else 1)
    E.box(pid + "_corps", (6 * s, 4 * s, 4 * s), (0, 0, 2 * s), E.mat("#2B2F36", 0.3), r, bevel=0.15)
    E.box(pid + "_fente", (5 * s, 0.4 * s, 0.1 * s), (0, 0, 4.02 * s), E.mat("#111827", 0.5), r)
    E.box(pid + "_voyant", (0.5 * s, 0.1, 0.5 * s), (2.3 * s, -2.02 * s, 3.3 * s), E.mat("#7CFC9A", 0.2, 4.0), r)
    papier = E.mat("#FFFDF7", 0.6)
    for k in range(rnd.randint(4, 7)):
        E.box(pid + f"_pile{k}", (4.4 * s, 3.0 * s, 0.45 * s), (rnd.uniform(-0.2, 0.2) * s, 0.2 * s,
              (4.3 + k * 0.47) * s), papier, r, rot=(0, 0, rnd.uniform(-8, 8)))
    for k in range(10):
        E.box(pid + f"_lan{k}", (0.12 * s, 0.03, rnd.uniform(0.8, 2.0) * s),
              (-2.2 * s + k * 0.48 * s, -2.1 * s, 0.6 * s), papier, r)
    _enseigne(E, pid + "_s", rnd.choice(["BROYEUSE À NORMES", "CERFA : BROYÉ", "NORMES STUPIDES ICI"]),
              (0, -2.1 * s, 3.0 * s), 5.5 * s, r, bg="#C8102E", fg="#FFFDF7", size=0.55 * s)
    return r


def g_normes_abrogees(E, pid, x, y, rnd, th, grand):
    """Cimetière de panneaux d'interdiction arrachés, avec le compteur du maire."""
    r = E.empty(pid, (x, y, 0), rnd.uniform(-20, 20))
    for k in range(rnd.randint(6, 10)):
        pa = E.empty(pid + f"_pn{k}", (rnd.uniform(-4, 4), rnd.uniform(-3, 3), 0), rnd.uniform(0, 360), r)
        pa.rotation_euler.x = math.radians(rnd.uniform(-60, 60))
        E.box(pid + f"_mat{k}", (0.15, 0.15, 3.0), (0, 0, 1.5), E.mat("#9AA0A8", 0.4, metal=0.6), pa)
        E.cyl(pid + f"_disq{k}", 0.8, 0.08, (0, -0.1, 3.0), E.mat("#FFFDF7", 0.4), pa, rot=(90, 0, 0), seg=20)
        E.torus(pid + f"_bord{k}", 0.72, 0.1, (0, -0.16, 3.0), E.mat("#C8102E", 0.4), pa, rot=(90, 0, 0), seg=20, ring=6)
    _enseigne(E, pid + "_s", rnd.choice(["NORMES ABROGÉES : 12 000", "PANNEAUX INUTILES", "INTERDIT D'INTERDIRE"]),
              (0, -3.8, 4.2), 8, r, bg="#0B1B3F", fg="#F6C445", size=0.7)
    return r


# — Durifville : antennes vers l'univers, ciel de planètes
def g_antenne(E, pid, x, y, rnd, th, grand):
    r = E.empty(pid, (x, y, 0), rnd.uniform(0, 360))
    h = rnd.uniform(6, 10) * (1.6 if grand else 1)
    E.cyl(pid + "_mat", 0.5, h, (0, 0, h / 2), E.mat("#F5E9FF", 0.3), r, seg=12)
    pa = E.empty(pid + "_par", (0, 0, h), 0, r)
    pa.rotation_euler.x = math.radians(-40)
    E.sphere(pid + "_bol", h * 0.35, (0, 0, 0), E.mat("#F5E9FF", 0.25, metal=0.4), pa, scale=(1, 1, 0.3))
    E.cyl(pid + "_tige", 0.12, h * 0.4, (0, 0, h * 0.25), E.mat("#B983FF", 0.3), pa, seg=8)
    E.sphere(pid + "_cap", 0.45, (0, 0, h * 0.46), E.mat("#7BE07B", 0.2, 6.0), pa)
    _enseigne(E, pid + "_s", rnd.choice(["ALLÔ L'UNIVERS", "RÉSEAU COSMIQUE", "5G GALACTIQUE"]), (0, -1.2, 2.6), 6, r,
              bg="#4B2A8C", fg="#FFE066", size=0.6)
    return r


def ciel_cosmique(E):
    """Planètes géantes dans le ciel de jour + étincelles dorées (une seule maille : rendu léger)."""
    for nom, rad, loc, col, anneau in (("planete_rose", 46, (-260, 520, 190), "#FF8FD8", True),
                                       ("planete_bleue", 26, (300, 470, 240), "#7FDBFF", False),
                                       ("lune_or", 16, (70, 600, 320), "#FFE066", False)):
        E.sphere(nom, rad, loc, E.mat(col, 0.4, 1.4), None)
        if anneau:
            E.torus(nom + "_anneau", rad * 1.7, rad * 0.08, loc, E.mat("#FFE7FF", 0.3, 1.6), None, rot=(70, 0, 25),
                    seg=64, ring=6)
    rnd = random.Random(7)
    bm = bmesh.new()
    for _ in range(140):
        az, el = rnd.uniform(-80, 260), rnd.uniform(12, 75)
        d = rnd.uniform(560, 700)
        c = (d * math.cos(math.radians(el)) * math.cos(math.radians(az)),
             d * math.cos(math.radians(el)) * math.sin(math.radians(az)), d * math.sin(math.radians(el)))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(1.2, 2.8),
                                   matrix=__import__("mathutils").Matrix.Translation(c))
    E._finish("etoiles", bm, E.mat("#FFE680", 0.3, 4.0), (0, 0, 0), (0, 0, 0), None, False)


GEN = {k[2:]: v for k, v in globals().items() if k.startswith("g_")}


# --------------------------------------------------------------------------- monuments (fixes : identité)

def _statue(E, pid, at, mon, maire):
    look = dict(maire or {})
    c = mon["couleur"]
    for k in ("skin", "shirt", "pants", "hair_color", "tie", "beard_color"):
        look[k] = c
    look.update(id=pid + "_st", at=[at[0], at[1], 6.0], rot=0, scale=mon.get("echelle", 7.0),
                faces=["fier"], hand_up=bool(mon.get("bras")), hold=mon.get("tient"), sash=False)
    look.pop("parent", None)
    E.p_char(look)
    if mon.get("or"):           # la statue dorée brille (métal)
        for o in bpy.data.objects:
            if o.name.startswith(pid + "_st") and o.type == "MESH" and "face" not in o.name:
                o.data.materials[0] = E.mat(c, 0.25, metal=0.9)
    r = E.empty(pid, (at[0], at[1], 0), 0)
    E.box(pid + "_socle", (12, 12, 6), (0, 0, 3), mat_brique(E, "#D8D2C4"), r)
    E.box(pid + "_marche", (16, 16, 1), (0, 0, 0.5), mat_brique(E, "#BFB6A8"), r)
    _enseigne(E, pid + "_s", mon["socle"], (0, -6.1, 3.4), 10, r, bg="#111827", fg="#F6C445", size=1.2)
    if mon.get("halo"):
        E.torus(pid + "_halo", 4.5, 0.4, (0, 0.5, 6 + 3.3 * mon.get("echelle", 7.0)), E.mat("#FFE066", 0.2, 8.0), r,
                rot=(90, 0, 0))
    return r


def monument(E, ville, th, maire):
    mon = th["monument"]
    at = (0, 124)
    t = mon["type"]
    if t == "statue":
        _statue(E, "monument", at, mon, maire)
    elif t == "couronne":
        r = E.empty("monument", (at[0], at[1], 0), 0)
        E.box("monument_mur", (60, 4, 14), (0, 0, 7), mat_brique(E, "#D8D2C4"), r)
        E.box("monument_porte", (10, 4.4, 10), (0, 0, 5), E.mat("#22306B", 0.4), r)
        E.torus("monument_cour", 7, 1.2, (0, 0, 24), E.mat(mon["couleur"], 0.25, metal=0.9), r, seg=48, ring=12)
        for k in range(8):
            a = math.radians(k * 45)
            E.cyl(f"monument_pic{k}", 1.0, 6, (7 * math.cos(a), 7 * math.sin(a), 27.5), E.mat(mon["couleur"], 0.25,
                  metal=0.9), r, r2=0.1, seg=8)
            E.sphere(f"monument_perle{k}", 0.8, (7 * math.cos(a), 7 * math.sin(a), 30.7), E.mat("#C8102E", 0.2, 1.0), r)
        _enseigne(E, "monument_s", mon["socle"], (0, -2.3, 12), 24, r, bg="#22306B", fg="#F6C445", size=1.4)
        for sx in (-26, -14, 14, 26):
            drapeau({"id": f"monument_fl{sx}", "at": [sx, -2.5, 14], "height": 7, "img": th["drapeaux"][abs(sx) % 2],
                     "w": 4}, E).parent = r
    elif t == "chateau":
        r = E.empty("monument", (at[0], at[1], 0), 0)
        pierre = mat_brique(E, mon["couleur"])
        E.box("monument_mur", (70, 5, 16), (0, 0, 8), pierre, r)
        for i in range(30):
            E.box(f"monument_cr{i}", (1.2, 5, 1.6), (-34.4 + i * 2.37, 0, 16.8), pierre, r)
        for sx in (-36, -12, 12, 36):
            E.cyl(f"monument_tour{sx}", 4.5, 26, (sx, 0, 13), pierre, r, seg=20)
            E.cyl(f"monument_toit{sx}", 5.4, 8, (sx, 0, 30), E.mat("#5A3D2B", 0.5), r, r2=0.1, seg=20)
            drapeau({"id": f"monument_fl{sx}", "at": [sx, 0, 34], "height": 6, "img": th["drapeaux"][abs(sx) % 3],
                     "w": 3.6}, E).parent = r
        E.box("monument_pont", (9, 14, 0.6), (0, -9, 0.3), E.mat("#6B4423", 0.6), r)      # pont-levis
        E.box("monument_herse", (9, 0.4, 11), (0, -2.6, 5.5), E.mat("#2E2620", 0.6), r)
        _enseigne(E, "monument_s", mon["socle"], (0, -2.9, 13.4), 12, r, bg="#3A2A1A", fg="#E9DFC8", size=1.6)
    elif t == "cap":                       # panneau géant : un cap clair… dans toutes les directions
        r = E.empty("monument", (at[0], at[1], 0), 0)
        E.cyl("monument_mat", 1.0, 34, (0, 0, 17), E.mat("#F4EBDD", 0.4), r, seg=16)
        caps = ["PAR ICI", "PAR LÀ", "OU ICI", "À VOIR", "PEUT-ÊTRE", "EUROPE", "DEMAIN", "LÀ-BAS"]
        for k, c in enumerate(caps):
            a = k * 45 + 10
            fl = E.empty(f"monument_f{k}", (0, 0, 12 + k * 2.6), a, r)
            E.box(f"monument_fb{k}", (11, 0.4, 2.0), (5.5, 0, 0), E.mat(["#9BC46B", "#E8C9C0", "#B9A68A"][k % 3], 0.4), fl)
            E.prism(f"monument_fp{k}", 3.0, 1.6, 0.4, (11, 0, 0), E.mat(["#9BC46B", "#E8C9C0", "#B9A68A"][k % 3], 0.4),
                    fl, rot=(0, 90, 0))
            E.text(f"monument_ft{k}", c, 1.1, (5.5, -0.3, 0), E.mat("#2B2B2B", 0.4), fl, fontname="Anton-Regular.ttf")
        _enseigne(E, "monument_s", mon["socle"], (0, -1.6, 5), 12, r, bg="#2B2B2B", fg="#F4EBDD", size=1.3)
        for i, sx in enumerate((-40, 40, -64, 64)):
            g_eolienne(E, f"monument_eol{i}", sx, 18 + i * 6, random.Random(i), th, True).parent = r
    elif t == "marches":                   # Lisnardville : montée des marches, tapis rouge, statue tout en haut
        r = E.empty("monument", (at[0], at[1], 0), 0)
        pierre = mat_brique(E, mon["couleur"])
        for k in range(8):
            E.box(f"monument_m{k}", (40 - k * 1.2, 3.0, 1.0), (0, -27 + k * 3.0, 0.5 + k * 1.0), pierre, r)
            E.box(f"monument_tap{k}", (8, 3.02, 1.04), (0, -27 + k * 3.0, 0.5 + k * 1.0), E.mat("#B3122E", 0.7), r)
        E.box("monument_tapsol", (8, 14, 0.06), (0, -36, 0.04), E.mat("#B3122E", 0.7), r)
        E.box("monument_fond", (56, 3, 32), (0, 12, 16), pierre, r)
        _enseigne(E, "monument_s", mon["socle"], (0, 10.3, 28), 44, r, bg="#0B1B3F", fg="#F6C445", size=2.4)
        for sx in (-1, 1):
            for k in range(4):
                _palmier(E, f"monument_palm{sx}{k}", sx * (24 + (k % 2) * 4), -30 + k * 9, random.Random(k), r, h=14)
            for k in range(5):
                E.cyl(f"monument_pot{sx}{k}", 0.25, 2.0, (sx * 5, -40 + k * 3.2, 1.0), E.mat("#F6C445", 0.2, metal=0.9),
                      r, seg=10)
        look = dict(maire or {})
        look.update(id="monument_st", at=[at[0], at[1] - 2, 8.0], rot=0, scale=6.0, faces=["fier"], hand_up=True,
                    sash=False)
        for k in ("skin", "shirt", "pants", "hair_color", "tie", "beard_color"):
            look[k] = "#E8B923"
        look.pop("parent", None)
        E.p_char(look)
        for o in bpy.data.objects:          # statue dorée, comme une récompense de festival
            if o.name.startswith("monument_st") and o.type == "MESH" and "face" not in o.name:
                o.data.materials[0] = E.mat("#E8B923", 0.25, metal=0.9)
        g_broyeuse(E, "monument_broy", 44, 140, random.Random(4), th, True).scale = (1.6, 1.6, 1.6)
    if ville == "durifville":
        g_pyramide(E, "monument_pyr", -48, 150, random.Random(1), th, True)
        g_ovni(E, "monument_ovni", 30, 140, random.Random(2), th, True)
        ciel_cosmique(E)
    if ville == "bardellaville":
        g_fer_geant(E, "monument_fer", 40, 136, random.Random(5), th, True).scale = (2.2, 2.2, 2.2)
    if ville == "rinerville":
        g_podium(E, "monument_pod", 44, 140, random.Random(3), th, True).scale = (3, 3, 3)


# --------------------------------------------------------------------------- construction de la ville

def construire(p, E):
    ville = p.get("ville", "")
    th = VILLES.get(ville)
    if th is None:
        return None
    rnd = random.Random(f"{ville}-{p.get('seed', '')}")
    monument(E, ville, th, p.get("maire"))
    gens, poids = zip(*th["lots"])
    n = 0
    pas = p.get("pas", 15)
    for gx in range(-126, 127, pas):
        for gy in range(-126, 168, pas):
            x, y = gx + rnd.uniform(-2.5, 2.5), gy + rnd.uniform(-2.5, 2.5)
            if abs(x) < 46 and (84 if th["monument"]["type"] == "marches" else 100) < y < 150:   # place du monument
                continue
            if not _libre(x, y, 6.5) or rnd.random() < 0.18:
                continue
            grand = y > 72 or abs(x) > 84
            nom = rnd.choices(gens, poids)[0]
            if not grand and nom in ("drapeau_geant", "tour_hologramme", "eolienne", "ovni", "yacht", "fer_geant") and rnd.random() < 0.5:
                nom = "immeuble"
            try:
                lot = GEN[nom](E, f"lot{n}", x, y, rnd, th, grand)
                if lot is not None:
                    lot["grand"] = grand
            except Exception as e:          # un modèle raté ne doit jamais casser le rendu
                print("lot ignoré :", nom, repr(e))
            n += 1
    for i in range(rnd.randint(14, 22)):        # arbres en blocs dans les interstices
        x, y = rnd.uniform(-120, 120), rnd.uniform(-120, 160)
        if _libre(x, y, 2.5):
            _arbre_bloc(E, f"arbre_bloc{i}", x, y, rnd)
    print("LBF_MONDE", ville, "lots", n, flush=True)
    return n


# --------------------------------------------------------------------------- finition plastique

def _hexa(lin):
    def f(v):
        v = max(0.0, min(1.0, v))
        return v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return "#%02X%02X%02X" % tuple(int(round(f(v) * 255)) for v in tuple(lin)[:3])


def finition(E, ville=""):
    th = VILLES.get(ville, {})
    sol = th.get("sol", "#5DBB4A")
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data.materials:
            continue
        nm = o.name
        try:
            hexa = _hexa(o.data.materials[0].diffuse_color)
        except Exception:
            continue
        if nm == "ground":
            o.data.materials[0] = mat_tatami(E) if th.get("tatami") else mat_plots(E, sol, 1.0, cosmos=th.get("cosmos", False))
        elif "_walk" in nm and th.get("tapis"):
            o.data.materials[0] = mat_plots(E, "#B3122E", 0.9)
        elif "_walk" in nm or nm.endswith("_island"):
            o.data.materials[0] = mat_plots(E, hexa, 0.9)
        elif (nm.endswith("_body") and nm.startswith(("bld", "commerce", "boutique", "shop"))) or \
                (nm.startswith("house") and nm.endswith("_b")) or nm.endswith("_slab"):
            o.data.materials[0] = mat_brique(E, hexa)
        elif nm.startswith("bld") and nm.endswith("_roof"):
            o.data.materials[0] = mat_plots(E, hexa, 0.8)
    t = os.environ.get("LBF_MONDE_TEST", "")
    if "hide" in t:
        for o in bpy.data.objects:
            r = o
            while r.parent is not None:
                r = r.parent
            if r.name.startswith(("lot", "arbre_bloc", "monument")) and (o.type == "FONT" or "hideall" in t
                                                                      or ("hidewin" in t and o.name.endswith("_win"))
                                                                      or ("hidebody" in t and o.name.endswith("_body"))
                                                                      or ("hidebevel" in t and any(m.type == "BEVEL" for m in getattr(o, "modifiers", [])))):
                if o.type == "FONT" and "hidefont" not in t and "hideall" not in t:
                    continue
                o.hide_render = True
    if "noalpha" in t:
        for o in bpy.data.objects:
            if o.type == "MESH" and o.data.materials and o.data.materials[0] and \
                    getattr(o.data.materials[0], "surface_render_method", "") == "BLENDED":
                o.hide_render = True
                print("LBF_ALPHA", o.name, flush=True)
    if "stats" in t:
        dg = bpy.context.evaluated_depsgraph_get()
        par = {}
        for o in bpy.data.objects:
            if o.type not in ("MESH", "FONT"):
                continue
            ev = o.evaluated_get(dg)
            try:
                me = ev.to_mesh()
                n = sum(len(pg.vertices) - 2 for pg in me.polygons)
                ev.to_mesh_clear()
            except Exception:
                continue
            k = o.type + ":" + "".join(ch for ch in o.name.split("_")[-1] if ch.isalpha())[:10]
            a = par.setdefault(k, [0, 0])
            a[0] += 1
            a[1] += n
        top = sorted(par.items(), key=lambda kv: -kv[1][1])[:15]
        print("LBF_STATS total_tris", sum(v[1] for v in par.values()), "objets", sum(v[0] for v in par.values()), flush=True)
        for k, v in top:
            print("LBF_STATS", k, v, flush=True)
    if "fusion" in t:
        fusionner()
    if "noshadow" in t:
        for o in bpy.data.objects:
            r = o
            while r.parent is not None:
                r = r.parent
            if r.name.startswith(("lot", "arbre_bloc", "monument")):
                o.visible_shadow = False
    if "simple" in t:
        for o in bpy.data.objects:
            if o.type == "MESH" and o.data.materials and o.data.materials[0] and \
                    o.data.materials[0].name.startswith(("plots", "brique", "tatami")):
                o.data.materials[0] = E.mat(_hexa(o.data.materials[0].diffuse_color), 0.3)


def _anime(o):
    while o is not None:
        if o.animation_data is not None:
            return True
        o = o.parent
    return False


def fusionner(prefixes=("lot", "arbre_bloc", "monument")):
    """Fusionne chaque modèle statique du monde en un seul objet (un lot = un objet au lieu de dizaines : le
    rendu CPU reste rapide, le découpage par lot garde l'élimination hors champ). Les lots du fond ne projettent
    pas d'ombre (mémoire d'ombres saturée sinon). Les pièces animées (éoliennes, ovnis) restent à part."""
    def racine(o):
        while o.parent is not None:
            o = o.parent
        return o
    dg = bpy.context.evaluated_depsgraph_get()
    groupes = {}
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT") and not o.hide_render and not _anime(o):
            r = racine(o)
            if r.name.startswith(prefixes):
                groupes.setdefault(r.name, (r, []))[1].append(o)
    n = 0
    for nom, (r, objs) in groupes.items():
        news = []
        for o in objs:
            try:
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            except Exception:
                continue
            me.transform(o.matrix_world)
            no = bpy.data.objects.new(o.name + "_f", me)
            bpy.context.scene.collection.objects.link(no)
            news.append(no)
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        if len(news) > 1:
            with bpy.context.temp_override(active_object=news[0], object=news[0], selected_objects=news,
                                           selected_editable_objects=news):
                bpy.ops.object.join()
        if news:
            news[0].name = nom + "_fusion"
            if r.get("grand") or nom.startswith("monument"):
                news[0].visible_shadow = False
        n += len(objs)
    print("LBF_MONDE fusion", n, "objets en", len(groupes), flush=True)
