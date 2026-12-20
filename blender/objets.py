"""Objets « inserts » du format histoire (20/12, retour du propriétaire : « ça va trop vide les vidéos ») :
un plan = ce que dit la voix. « Il faut un cap » → une boussole ; « la France est dans le noir » → des bougies ;
« record d'export » → des pylônes ; « le vote » → une urne. Le spectateur voit l'idée, même son coupé.

Exécuté DANS Blender par engine.py (aucun code fourni par un modèle). E = utilitaires du moteur (box, cyl, sphere,
torus, prism, text, mat, empty, root, point_light, _fcurves…), rempli par engine.main avant la construction.
Chaque objet est posé sur son point « at », face caméra vers -Y, à l'échelle d'un personnage (~3 m de haut)
sauf les grands (éolienne, centrale, pylônes, hémicycle). Dessins originaux, aucun logo ni marque.
"""
import math
import random

try:
    import bpy
except ImportError:          # hors de Blender (planificateur) : seule la liste des noms sert
    bpy = None


def _rad(a):
    return math.radians(a)


def _tourne(E, o, axe, tours_par_s, phase=0.0, sym=1):
    """Rotation continue sans à-coup (clés linéaires + cycles) ; sym = symétrie de l'objet (3 pales → 3)."""
    try:
        pas = 2 * math.pi / sym
        f1 = 1 + max(1, int(round(30 / (tours_par_s * sym))))
        o.rotation_euler[axe] = phase
        o.keyframe_insert("rotation_euler", index=axe, frame=1)
        o.rotation_euler[axe] = phase + pas
        o.keyframe_insert("rotation_euler", index=axe, frame=f1)
        for fc in E._fcurves(o):
            if fc.data_path == "rotation_euler" and fc.array_index == axe:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
                m = fc.modifiers.new("CYCLES")
                m.mode_before = m.mode_after = "REPEAT_OFFSET"
    except Exception as e:      # une animation ratée ne casse jamais le rendu
        print("rotation ignorée :", repr(e))


def _flotte(E, o, amp=0.25, periode_f=60):
    try:
        z = o.location.z
        for f, dz in ((1, 0.0), (1 + periode_f // 2, amp), (1 + periode_f, 0.0)):
            o.location.z = z + dz
            o.keyframe_insert("location", index=2, frame=f)
        for fc in E._fcurves(o):
            if fc.data_path == "location" and fc.array_index == 2:
                fc.modifiers.new("CYCLES")
    except Exception as e:
        print("flottement ignoré :", repr(e))


def _cadran(E, pid, r, R, z, fond, bord, parent):
    """Disque vertical face caméra (axe Y) + anneau."""
    E.cyl(pid + "_disc", R, 0.3, (0, 0, z), E.mat(fond, 0.5), parent, rot=(90, 0, 0), seg=64)
    E.torus(pid + "_rim", R, 0.16, (0, -0.1, z), E.mat(bord, 0.3, metal=0.6), parent, rot=(90, 0, 0), ring=12)


def _aiguille(E, pid, z, angle, longueur, couleur, parent, queue=None, larg=0.16):
    piv = E.empty(pid, (0, -0.25, z), 0, parent)
    piv.rotation_euler = (0, _rad(angle), 0)
    E.box(pid + "_a", (larg, 0.06, longueur), (0, 0, longueur / 2), E.mat(couleur, 0.4, 0.3), piv)
    if queue:
        E.box(pid + "_q", (larg, 0.06, longueur * 0.8), (0, 0, -longueur * 0.4), E.mat(queue, 0.4), piv)
    return piv


# --------------------------------------------------------------------------- objets

def o_boussole(p, E):
    """Boussole géante sur pied. angle : direction de l'aiguille (°) ; double : 2e aiguille (vert) ; folle :
    l'aiguille tourne sans arrêt (pas de cap)."""
    pid, r = E.root(p, "boussole")
    z = 3.2
    E.cyl(pid + "_pied", 0.14, z - 1.6, (0, 0.2, (z - 1.6) / 2), E.mat("#5B6068", 0.5, metal=0.5), r)
    E.cyl(pid + "_socle", 0.9, 0.2, (0, 0.2, 0.1), E.mat("#3B3F46", 0.6), r)
    _cadran(E, pid, 1.6, 1.75, z, "#F4F1E8", "#C9A227", r)
    for lettre, (dx, dz) in {"N": (0, 1.25), "S": (0, -1.25), "E": (1.25, 0), "O": (-1.25, 0)}.items():
        E.text(f"{pid}_{lettre}", lettre, 0.42, (dx, -0.2, z + dz), E.mat("#111827", 0.5), r)
    a = float(p.get("angle", 35))
    piv = _aiguille(E, pid + "_ai", z, a, 1.15, "#EF233C", r, queue="#FFFDF7")
    if p.get("double"):
        _aiguille(E, pid + "_ai2", z, -a, 1.15, "#2ECC71", r, queue="#FFFDF7")
    if p.get("folle"):
        _tourne(E, piv, 1, 0.8)
    E.sphere(pid + "_axe", 0.13, (0, -0.32, z), E.mat("#C9A227", 0.3, metal=0.8), r)


def o_horloge(p, E):
    """Grande horloge de rue. heure : « 10:10 » ; vite : les aiguilles tournent (le temps file)."""
    pid, r = E.root(p, "horloge")
    z = 3.6
    E.cyl(pid + "_pied", 0.16, z, (0, 0.2, z / 2), E.mat("#2B2F36", 0.5, metal=0.5), r)
    _cadran(E, pid, 1.5, 1.6, z + 0.4, "#FFFDF7", "#1649FF", r)
    for i in range(12):
        a = 2 * math.pi * i / 12
        L = 0.32 if i % 3 == 0 else 0.16
        b = E.box(f"{pid}_h{i}", (0.09, 0.05, L), (1.3 * math.sin(a), -0.17, z + 0.4 + 1.3 * math.cos(a)),
                  E.mat("#111827", 0.5), r)
        b.rotation_euler = (0, a, 0)
    h, m = (str(p.get("heure", "10:10")) + ":0").split(":")[:2]
    h, m = int(h) % 12, int(m) % 60
    pm = _aiguille(E, pid + "_min", z + 0.4, m * 6, 1.15, "#111827", r, larg=0.1)
    ph = _aiguille(E, pid + "_hr", z + 0.4, h * 30 + m * 0.5, 0.75, "#EF233C", r, larg=0.15)
    if p.get("vite"):
        _tourne(E, pm, 1, 0.5)
        _tourne(E, ph, 1, 0.04)


def o_eolienne(p, E):
    pid, r = E.root(p, "eolienne")
    H = 10.0
    E.cyl(pid + "_mat", 0.32, H, (0, 0, H / 2), E.mat("#F4F1E8", 0.4), r, r2=0.18)
    E.box(pid + "_nac", (0.7, 1.6, 0.7), (0, 0.3, H + 0.2), E.mat("#F4F1E8", 0.4), r, bevel=0.15)
    hub = E.empty(pid + "_hub", (0, -0.6, H + 0.2), 0, r)
    E.sphere(pid + "_nez", 0.38, (0, -0.1, 0), E.mat("#FFFDF7", 0.3), hub, scale=(1, 1.4, 1))
    for i in range(3):
        bl = E.empty(f"{pid}_b{i}", (0, 0, 0), 0, hub)
        bl.rotation_euler = (0, _rad(120 * i), 0)
        E.box(f"{pid}_pale{i}", (0.42, 0.08, 4.6), (0, 0, 2.5), E.mat("#FFFDF7", 0.35), bl, bevel=0.06)
        E.box(f"{pid}_bout{i}", (0.3, 0.09, 0.5), (0, 0, 4.6), E.mat("#EF233C", 0.4), bl)
    if p.get("tourne", True):
        _tourne(E, hub, 1, 0.25, phase=float(p.get("phase", 0.0)), sym=3)


def o_centrale(p, E):
    """Tour de refroidissement + vapeur, petit bâtiment réacteur."""
    pid, r = E.root(p, "centrale")
    b = E.mat("#D9D4C7", 0.8)
    E.cyl(pid + "_bas", 4.2, 6.0, (0, 0, 3.0), b, r, r2=3.0, seg=48)
    E.cyl(pid + "_haut", 3.0, 3.5, (0, 0, 7.75), b, r, r2=3.4, seg=48)
    E.torus(pid + "_lev", 3.4, 0.12, (0, 0, 9.5), E.mat("#B8B1A3", 0.8), r, ring=8)
    E.cyl(pid + "_trou", 3.2, 0.1, (0, 0, 9.47), E.mat("#3B3F46", 0.9), r, seg=48)
    vap = E.mat("#FFFFFF", 0.9, 0.15)
    rnd = random.Random(pid)
    for i in range(9):
        s = E.sphere(f"{pid}_v{i}", rnd.uniform(1.4, 2.4), (rnd.uniform(-1.6, 1.6), rnd.uniform(-1.2, 1.2),
                                                           10.6 + i * 0.75 + rnd.uniform(-0.3, 0.3)), vap, r)
        _flotte(E, s, amp=0.5, periode_f=90 + 7 * i)
    E.box(pid + "_bat", (5.0, 4.0, 3.6), (6.5, 1.0, 1.8), E.mat("#E8E4DA", 0.7), r)
    E.cyl(pid + "_dome", 1.9, 1.2, (6.5, 1.0, 4.0), E.mat("#C9CED6", 0.5), r, r2=1.2)


def o_panneau_solaire(p, E):
    pid, r = E.root(p, "solaire")
    cols, rows = int(p.get("cols", 4)), int(p.get("rows", 3))
    cel, cad = E.mat("#16336B", 0.15, metal=0.3), E.mat("#C9CED6", 0.3, metal=0.7)
    for j in range(rows):
        for i in range(cols):
            x, y = (i - (cols - 1) / 2) * 2.4, j * 2.6
            pan = E.empty(f"{pid}_p{i}_{j}", (x, y, 1.1), 0, r)
            pan.rotation_euler = (_rad(-28), 0, 0)
            E.box(f"{pid}_c{i}_{j}", (2.2, 1.4, 0.08), (0, 0, 0), cel, pan)
            E.box(f"{pid}_f{i}_{j}", (2.3, 1.5, 0.05), (0, 0, -0.05), cad, pan)
            E.box(f"{pid}_l{i}_{j}", (0.1, 0.1, 1.0), (x, y + 0.3, 0.5), cad, r)


def o_pylones(p, E):
    """Ligne à haute tension : n pylônes en enfilade (vers +Y) et les câbles."""
    pid, r = E.root(p, "pylones")
    n, gap = int(p.get("n", 3)), float(p.get("gap", 14))
    acier = E.mat("#5B6068", 0.45, metal=0.7)
    for k in range(n):
        y = k * gap
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg = E.cyl(f"{pid}_{k}_{sx}{sy}", 0.09, 9.2, (sx * 0.8, y + sy * 0.8, 4.5), acier, r)
                leg.rotation_euler = (_rad(sy * 4.5), _rad(-sx * 4.5), 0)
        for z, w in ((5.5, 3.2), (7.2, 4.4), (8.6, 3.0)):
            E.box(f"{pid}_{k}_bras{z}", (w * 2, 0.14, 0.14), (0, y, z), acier, r)
    if n > 1:
        for z, w in ((5.5, 3.2), (7.2, 4.4), (8.6, 3.0)):
            for sx in (-1, 1):
                L = gap * (n - 1)
                E.cyl(f"{pid}_cable{z}{sx}", 0.03, L, (sx * w * 0.95, L / 2, z - 0.35), E.mat("#22252C", 0.5), r,
                      rot=(90, 0, 0), seg=6)


def o_ampoule(p, E):
    pid, r = E.root(p, "ampoule")
    on = p.get("allume", True)
    z = 2.6
    verre = E.mat("#FFE9A8", 0.2, 7.0, emit_color="#FFD36B") if on else E.mat("#C9CED6", 0.15, alpha=0.55)
    E.sphere(pid + "_bulbe", 1.2, (0, 0, z + 1.1), verre, r, scale=(1, 1, 1.12))
    E.cyl(pid + "_col", 0.62, 0.7, (0, 0, z - 0.1), verre, r, r2=0.85)
    for i in range(4):
        E.torus(f"{pid}_vis{i}", 0.6, 0.07, (0, 0, z - 0.55 - i * 0.16), E.mat("#B8C0CC", 0.3, metal=0.9), r, ring=8)
    E.cyl(pid + "_plot", 0.3, 0.2, (0, 0, z - 1.25), E.mat("#22252C", 0.4), r)
    E.cyl(pid + "_fil", 0.05, 4.0, (0, 0, z + 4.1), E.mat("#111827", 0.5), r, seg=8)
    if on:
        E.point_light(pid + "_lum", 900, (0, -1.6, z + 1.0), color="#FFD9A0", radius=1.0, parent=r)


def o_bougies(p, E):
    """Table du dîner aux chandelles (la panne, la crise)."""
    pid, r = E.root(p, "bougies")
    E.box(pid + "_plateau", (3.4, 1.8, 0.12), (0, 0, 1.0), E.mat("#7A4E2D", 0.6), r)
    for x in (-1.5, 1.5):
        for y in (-0.7, 0.7):
            E.box(f"{pid}_pied{x}{y}", (0.12, 0.12, 1.0), (x, y, 0.5), E.mat("#5A3A22", 0.6), r)
    for i, x in enumerate((-0.7, 0.0, 0.7)):
        h = (0.9, 1.2, 0.8)[i]
        E.cyl(f"{pid}_bg{i}", 0.09, h, (x, 0, 1.06 + h / 2), E.mat("#FFFDF7", 0.6), r)
        fl = E.sphere(f"{pid}_fl{i}", 0.08, (x, 0, 1.12 + h + 0.08), E.mat("#FFB347", 0.3, 12.0), r,
                      scale=(1, 1, 1.9))
        _flotte(E, fl, amp=0.02, periode_f=12 + i * 3)
    for x in (-1.2, 1.2):
        E.cyl(f"{pid}_as{x}", 0.32, 0.04, (x, -0.35, 1.08), E.mat("#F4F1E8", 0.4), r)
    E.point_light(pid + "_lum", 260, (0, -0.4, 2.6), color="#FFB070", radius=0.4, parent=r)


def o_urne(p, E):
    pid, r = E.root(p, "urne")
    E.box(pid + "_table", (2.6, 1.4, 1.1), (0, 0, 0.55), E.mat("#1649FF", 0.6), r)
    E.box(pid + "_verre", (1.4, 1.0, 1.4), (0, 0, 1.8), E.mat("#DDE6F0", 0.05, alpha=0.35), r)
    for x in (-0.7, 0.7):
        for y in (-0.5, 0.5):
            E.box(f"{pid}_ar{x}{y}", (0.06, 0.06, 1.4), (x, y, 1.8), E.mat("#2B2F36", 0.4, metal=0.5), r)
    E.box(pid + "_cou", (1.5, 1.1, 0.12), (0, 0, 2.55), E.mat("#2B2F36", 0.4, metal=0.5), r)
    E.box(pid + "_fente", (0.7, 0.12, 0.13), (0, 0, 2.57), E.mat("#111827", 0.9), r)
    E.box(pid + "_bull", (0.6, 0.02, 0.45), (0, 0, 2.8), E.mat("#FFFDF7", 0.7), r)
    rnd = random.Random(pid)
    for i in range(int(p.get("enveloppes", 7))):
        e = E.box(f"{pid}_env{i}", (0.5, 0.35, 0.03), (rnd.uniform(-0.45, 0.45), rnd.uniform(-0.3, 0.3),
                                                      1.15 + i * 0.07), E.mat("#E6C79C", 0.8), r)
        e.rotation_euler = (0, 0, _rad(rnd.uniform(-40, 40)))


def o_billets(p, E):
    pid, r = E.root(p, "billets")
    rnd = random.Random(pid)
    vert, bande = E.mat("#5FA36A", 0.7), E.mat("#F2E6C9", 0.6)
    n = int(p.get("piles", 7))
    for i in range(n):
        x, y = (i % 4 - 1.5) * 1.15 + rnd.uniform(-0.1, 0.1), (i // 4) * 0.9
        h = rnd.uniform(0.5, 1.6) * float(p.get("hauteur", 1.0))
        pile = E.box(f"{pid}_p{i}", (1.0, 0.5, h), (x, y, h / 2), vert, r)
        pile.rotation_euler = (0, 0, _rad(rnd.uniform(-8, 8)))
        E.box(f"{pid}_b{i}", (0.25, 0.52, h * 0.3 + 0.05), (x, y, h * 0.55), bande, r)
    E.text(pid + "_eur", p.get("texte", "€"), 0.8, (0, -0.6, 2.3), E.mat("#F2B134", 0.3, 0.8), r)


def o_piece(p, E):
    pid, r = E.root(p, "piece")
    z = 1.8
    o = E.mat("#E8B923", 0.25, metal=0.9)
    E.cyl(pid + "_disque", 1.6, 0.32, (0, 0, z), o, r, rot=(90, 0, 0), seg=64)
    E.torus(pid + "_rim", 1.55, 0.1, (0, -0.16, z), o, r, rot=(90, 0, 0), ring=8)
    E.text(pid + "_t", p.get("texte", "€"), 1.3, (0, -0.25, z), E.mat("#B8860B", 0.3, metal=0.9), r)


def o_calendrier(p, E):
    pid, r = E.root(p, "calendrier")
    z = 2.8
    E.box(pid + "_page", (2.6, 0.12, 3.0), (0, 0, z), E.mat("#FFFDF7", 0.7), r)
    E.box(pid + "_tete", (2.6, 0.14, 0.8), (0, -0.01, z + 1.1), E.mat("#EF233C", 0.6), r)
    E.text(pid + "_mois", str(p.get("mois", "JANVIER")).upper()[:12], 0.34, (0, -0.1, z + 1.1),
           E.mat("#FFFDF7", 0.5, 0.5), r)
    E.text(pid + "_jour", str(p.get("jour", "1"))[:4], 1.2, (0, -0.1, z - 0.3), E.mat("#111827", 0.5), r)
    if p.get("annee"):
        E.text(pid + "_an", str(p["annee"])[:6], 0.3, (0, -0.1, z - 1.2), E.mat("#5B6068", 0.5), r)
    for x in (-0.8, 0, 0.8):
        E.torus(f"{pid}_an{x}", 0.16, 0.04, (x, 0, z + 1.55), E.mat("#9AA3AF", 0.3, metal=0.9), r, ring=8)
    E.cyl(pid + "_pied", 0.1, z - 1.5, (0, 0.2, (z - 1.5) / 2), E.mat("#5B6068", 0.5, metal=0.5), r)


def o_valise(p, E):
    pid, r = E.root(p, "valise")
    c = p.get("couleur", "#1649FF")
    E.box(pid + "_corps", (2.0, 0.9, 1.5), (0, 0, 1.0), E.mat(c, 0.4), r, bevel=0.12)
    E.torus(pid + "_poignee", 0.35, 0.07, (0, 0, 1.78), E.mat("#111827", 0.4), r, rot=(90, 0, 0), ring=8)
    for x in (-0.7, 0.7):
        E.cyl(f"{pid}_roue{x}", 0.13, 0.1, (x, 0.3, 0.15), E.mat("#111827", 0.6), r, rot=(0, 90, 0))
    for i, (col, x, z) in enumerate((("#F2B134", -0.5, 1.2), ("#2ECC71", 0.4, 0.8), ("#EF233C", 0.55, 1.3))):
        E.box(f"{pid}_st{i}", (0.42, 0.02, 0.3), (x, -0.46, z), E.mat(col, 0.6), r)


def o_cartons(p, E):
    pid, r = E.root(p, "cartons")
    rnd = random.Random(pid)
    kraft, scotch = E.mat("#C49A6C", 0.85), E.mat("#E0C9A0", 0.5)
    n, z = int(p.get("n", 5)), 0.0
    tas = [(0, 0), (1.25, 0.1), (-1.2, -0.05), (0.6, 0.0), (-0.5, 0.05), (0.1, 0.0)]
    for i in range(n):
        x, _ = tas[i % len(tas)]
        lvl = 0 if i < 3 else (1 if i < 5 else 2)
        s = rnd.uniform(1.0, 1.2)
        zz = lvl * 1.1 + s / 2
        b = E.box(f"{pid}_c{i}", (s, s * 0.9, s), (x if lvl == 0 else (x * 0.6), rnd.uniform(-0.1, 0.1), zz), kraft, r)
        b.rotation_euler = (0, 0, _rad(rnd.uniform(-10, 10)))
        E.box(f"{pid}_s{i}", (s * 1.01, 0.2, s * 1.01), (0, 0, 0), scotch, b)
    if p.get("texte"):
        E.text(pid + "_t", str(p["texte"]).upper()[:14], 0.22, (0, -0.62, 0.6), E.mat("#111827", 0.7), r)


def o_fusee(p, E):
    pid, r = E.root(p, "fusee")
    E.cyl(pid + "_corps", 0.9, 5.0, (0, 0, 3.0), E.mat("#FFFDF7", 0.4), r)
    E.cyl(pid + "_nez", 0.9, 1.8, (0, 0, 6.4), E.mat("#EF233C", 0.4), r, r2=0.02)
    E.torus(pid + "_hublot", 0.38, 0.08, (0, -0.88, 4.3), E.mat("#C9A227", 0.3, metal=0.8), r, rot=(90, 0, 0), ring=8)
    E.sphere(pid + "_vitre", 0.33, (0, -0.86, 4.3), E.mat("#5DADE2", 0.1, 0.6), r, scale=(1, 0.3, 1))
    for i in range(3):
        a = _rad(120 * i + 90)
        f = E.box(f"{pid}_aileron{i}", (0.1, 1.3, 1.6), (math.cos(a) * 1.1, math.sin(a) * 1.1, 1.2),
                  E.mat("#EF233C", 0.4), r)
        f.rotation_euler = (0, 0, a - _rad(90))
    if p.get("decolle", True):
        fl = E.cyl(pid + "_flamme", 0.7, 2.2, (0, 0, -0.6), E.mat("#FF8C1A", 0.3, 14.0), r, r2=0.05)
        fl.rotation_euler = (_rad(180), 0, 0)
        _flotte(E, r, amp=0.6, periode_f=50)


def o_ovni(p, E):
    pid, r = E.root(p, "ovni")
    z = float(p.get("z", 5.0))
    corps = E.empty(pid + "_c", (0, 0, z), 0, r)
    E.sphere(pid + "_disque", 3.0, (0, 0, 0), E.mat("#B8C0CC", 0.25, metal=0.8), corps, scale=(1, 1, 0.22))
    E.sphere(pid + "_dome", 1.3, (0, 0, 0.45), E.mat("#9FE6B8", 0.1, 1.5), corps, scale=(1, 1, 0.75))
    for i in range(10):
        a = 2 * math.pi * i / 10
        E.sphere(f"{pid}_led{i}", 0.16, (2.6 * math.cos(a), 2.6 * math.sin(a), -0.15),
                 E.mat("#F2B134" if i % 2 else "#2ECC71", 0.3, 9.0), corps)
    if p.get("rayon", True):
        E.cyl(pid + "_rayon", 0.6, z - 0.4, (0, 0, -(z - 0.4) / 2 - 0.3), E.mat("#C8FFD8", 0.5, 1.2, alpha=0.3),
              corps, r2=2.4)
    _tourne(E, corps, 2, 0.15)
    _flotte(E, corps, amp=0.35, periode_f=70)


def o_hemicycle(p, E):
    """Assemblée : gradins en arc face caméra (vers -Y), députés en blocs, perchoir au centre."""
    pid, r = E.root(p, "hemicycle")
    rnd = random.Random(pid)
    couleurs = p.get("couleurs") or ["#C8102E", "#F78FB3", "#2ECC71", "#F2B134", "#1649FF", "#0B1B3F"]
    peaux = ["#F1C9A5", "#D9A07A", "#B07A55", "#8A5A3C", "#F5D7C0"]
    E.box(pid + "_sol", (26, 16, 0.1), (0, 5, 0.05), E.mat("#7A1E2C", 0.8), r)
    for rang in range(5):
        R, zr = 5.0 + rang * 1.7, 0.45 + rang * 0.55
        n = 9 + rang * 3
        for i in range(n):
            th = _rad(-78 + 156 * i / (n - 1))
            x, y = R * math.sin(th), R * math.cos(th)
            siege = E.box(f"{pid}_s{rang}_{i}", (1.1, 0.9, zr), (x, y, zr / 2), E.mat("#5A2A22", 0.7), r)
            siege.rotation_euler = (0, 0, -th)
            if rnd.random() < 0.82:
                col = couleurs[min(len(couleurs) - 1, int((th + _rad(78)) / _rad(156) * len(couleurs)))]
                E.box(f"{pid}_d{rang}_{i}", (0.55, 0.4, 0.7), (x, y, zr + 0.35), E.mat(col, 0.5), r)
                E.box(f"{pid}_t{rang}_{i}", (0.42, 0.42, 0.42), (x, y, zr + 0.95),
                      E.mat(rnd.choice(peaux), 0.6), r)
    E.box(pid + "_perchoir", (3.0, 1.2, 1.6), (0, 1.2, 0.8), E.mat("#C9A227", 0.4, metal=0.4), r)
    E.box(pid + "_fond", (30, 0.5, 6), (0, 15.5, 3), E.mat("#E8DCC6", 0.8), r)
    E.text(pid + "_titre", p.get("texte", "ASSEMBLÉE"), 0.9, (0, 15.2, 4.6), E.mat("#7A1E2C", 0.5), r)


def o_plateau_tv(p, E):
    """Plateau de journal télévisé : bureau, écran géant derrière (texte), projecteurs."""
    pid, r = E.root(p, "plateau")
    E.cyl(pid + "_sol", 6.0, 0.1, (0, 1.5, 0.05), E.mat("#101A33", 0.25), r, seg=64)
    E.box(pid + "_bureau", (4.2, 1.2, 1.15), (0, -0.4, 0.58), E.mat("#1649FF", 0.35), r, bevel=0.1)
    E.box(pid + "_dessus", (4.4, 1.4, 0.08), (0, -0.4, 1.2), E.mat("#FFFDF7", 0.3), r)
    E.text(pid + "_logo", p.get("logo", "LA VILLE INFO"), 0.36, (0, -1.04, 0.62), E.mat("#FFFDF7", 0.4, 1.0), r)
    E.box(pid + "_ecran", (7.5, 0.2, 4.2), (0, 3.8, 3.4), E.mat(p.get("fond", "#0E2A88"), 0.3, 1.2), r)
    E.box(pid + "_cadre", (7.8, 0.15, 4.5), (0, 3.92, 3.4), E.mat("#111827", 0.4), r)
    E.text(pid + "_txt", str(p.get("texte", "FLASH SPÉCIAL")).upper()[:28], 0.55, (0, 3.65, 3.4),
           E.mat("#FFFDF7", 0.3, 2.5), r, max_width=7.0)
    E.box(pid + "_bandeau", (7.5, 0.22, 0.7), (0, 3.62, 1.65), E.mat("#EF233C", 0.4, 0.6), r)
    for x in (-5.5, 5.5):
        E.cyl(f"{pid}_spot{x}", 0.08, 5.0, (x, 0.5, 2.5), E.mat("#2B2F36", 0.5, metal=0.6), r)
        E.cyl(f"{pid}_tete{x}", 0.4, 0.7, (x, 0.2, 5.0), E.mat("#111827", 0.4), r, rot=(75, 0, 0))


def o_tableau(p, E):
    """Tableau d'école (craie) : lignes de texte."""
    pid, r = E.root(p, "tableau")
    z = 2.6
    E.box(pid + "_cadre", (4.6, 0.2, 2.8), (0, 0.05, z), E.mat("#8B5A2B", 0.6), r)
    E.box(pid + "_ardoise", (4.3, 0.22, 2.5), (0, 0, z), E.mat("#2F5D46", 0.95), r)
    lignes = [str(x)[:22] for x in (p.get("lignes") or [p.get("texte", "2 + 2 = 4")])][:3]
    for i, ln in enumerate(lignes):
        E.text(f"{pid}_l{i}", ln, min(0.62, 3.9 / (0.55 * max(1, len(ln)))) if len(lignes) == 1 else 0.36, (0, -0.13, z + 0.6 - i * 0.6), E.mat("#F4F1E8", 0.9, 0.3), r,
               fontname="Anton-Regular.ttf")
    E.box(pid + "_rebord", (4.4, 0.3, 0.08), (0, -0.2, z - 1.3), E.mat("#8B5A2B", 0.6), r)
    for x in (-1.9, 1.9):
        E.box(f"{pid}_pied{x}", (0.12, 0.12, z - 1.2), (x, 0.15, (z - 1.2) / 2), E.mat("#8B5A2B", 0.6), r)


def o_telephone(p, E):
    """Smartphone géant debout : écran allumé (texte, likes, vues…)."""
    pid, r = E.root(p, "telephone")
    z = 2.4
    E.box(pid + "_coque", (1.7, 0.22, 3.3), (0, 0, z), E.mat("#111827", 0.3), r, bevel=0.18)
    E.box(pid + "_ecran", (1.5, 0.05, 3.0), (0, -0.12, z), E.mat(p.get("fond", "#1E2A44"), 0.2, 1.4), r)
    E.box(pid + "_encoche", (0.5, 0.06, 0.12), (0, -0.15, z + 1.38), E.mat("#111827", 0.3), r)
    lignes = [str(x)[:12] for x in (p.get("lignes") or [p.get("texte", "0 VUE")])][:3]
    for i, ln in enumerate(lignes):
        E.text(f"{pid}_l{i}", ln, 0.24 if i else 0.3, (0, -0.16, z + 0.5 - i * 0.55),
               E.mat("#FFFDF7" if i else "#F2B134", 0.3, 2.0), r)
    E.box(pid + "_support", (0.8, 0.6, 0.12), (0, 0.15, 0.06), E.mat("#2B2F36", 0.5), r)


def o_caddie(p, E):
    pid, r = E.root(p, "caddie")
    m = E.mat("#B8C0CC", 0.3, metal=0.9)
    for (sx, sy, sz, x, y, z) in ((1.6, 0.06, 1.0, 0, -0.5, 1.4), (1.6, 0.06, 1.0, 0, 0.5, 1.4),
                                  (0.06, 1.0, 1.0, -0.8, 0, 1.4), (0.06, 1.0, 1.0, 0.8, 0, 1.4),
                                  (1.6, 1.0, 0.06, 0, 0, 0.9)):
        E.box(f"{pid}_g{x}{y}{z}{sx}", (sx, sy, sz), (x, y, z), m, r)
    E.cyl(pid + "_poignee", 0.05, 1.3, (1.05, 0, 2.0), E.mat("#EF233C", 0.4), r, rot=(90, 0, 0))
    for x in (-0.7, 0.7):
        for y in (-0.4, 0.4):
            E.cyl(f"{pid}_r{x}{y}", 0.12, 0.08, (x, y, 0.14), E.mat("#111827", 0.6), r, rot=(0, 90, 0))
            E.box(f"{pid}_m{x}{y}", (0.05, 0.05, 0.75), (x, y, 0.55), m, r)
    rnd = random.Random(pid)
    for i in range(int(p.get("articles", 5))):
        col = rnd.choice(["#EF233C", "#F2B134", "#2ECC71", "#1649FF", "#FFFDF7", "#F78FB3"])
        E.box(f"{pid}_a{i}", (rnd.uniform(0.3, 0.5), rnd.uniform(0.25, 0.4), rnd.uniform(0.3, 0.7)),
              (rnd.uniform(-0.55, 0.55), rnd.uniform(-0.3, 0.3), 1.2 + rnd.uniform(0, 0.25)), E.mat(col, 0.5), r)
    if p.get("prix"):
        E.box(pid + "_etiq", (1.3, 0.05, 0.55), (0, -0.56, 2.25), E.mat("#FFFDF7", 0.6), r)
        E.text(pid + "_prix", str(p["prix"])[:10], 0.32, (0, -0.6, 2.25), E.mat("#C8102E", 0.5), r)


def o_trophee(p, E):
    pid, r = E.root(p, "trophee")
    o = E.mat("#E8B923", 0.25, metal=0.95)
    E.box(pid + "_socle", (1.4, 1.4, 0.8), (0, 0, 0.4), E.mat("#2B2F36", 0.4), r)
    E.cyl(pid + "_tige", 0.15, 0.9, (0, 0, 1.25), o, r)
    E.cyl(pid + "_coupe", 0.25, 1.4, (0, 0, 2.4), o, r, r2=0.95)
    for x in (-1, 1):
        E.torus(f"{pid}_anse{x}", 0.35, 0.08, (x * 0.95, 0, 2.4), o, r, rot=(90, 0, 0), ring=8)
    if p.get("texte"):
        t = str(p["texte"]).upper()[:16]
        E.text(pid + "_t", t, min(0.2, 1.25 / (0.7 * max(1, len(t)))), (0, -0.72, 0.4), E.mat("#E8B923", 0.3, metal=0.9), r)


def o_micro(p, E):
    pid, r = E.root(p, "micro")
    E.cyl(pid + "_pied", 0.05, 2.2, (0, 0, 1.1), E.mat("#2B2F36", 0.4, metal=0.7), r)
    E.cyl(pid + "_base", 0.45, 0.06, (0, 0, 0.03), E.mat("#2B2F36", 0.4, metal=0.7), r)
    m = E.empty(pid + "_tete", (0, -0.15, 2.3), 0, r)
    m.rotation_euler = (_rad(-30), 0, 0)
    E.cyl(pid + "_corps", 0.1, 0.55, (0, 0, 0), E.mat("#111827", 0.3), m)
    E.sphere(pid + "_grille", 0.2, (0, 0, 0.38), E.mat("#9AA3AF", 0.4, metal=0.8), m)


def o_travaux(p, E):
    """Chantier : barrière rouge et blanche, cônes, panneau (texte)."""
    pid, r = E.root(p, "travaux")
    for i, x in enumerate((-1.6, -0.8, 0.0, 0.8, 1.6)):
        E.box(f"{pid}_b{i}", (0.8, 0.1, 0.35), (x, 0, 1.0), E.mat("#EF233C" if i % 2 else "#FFFDF7", 0.5), r)
    for x in (-2.0, 2.0):
        E.box(f"{pid}_pied{x}", (0.1, 0.5, 1.2), (x, 0, 0.6), E.mat("#2B2F36", 0.5), r)
    for i, (x, y) in enumerate(((-2.8, -1.0), (2.8, -0.8), (-1.2, -1.6), (1.4, -1.8))):
        E.cyl(f"{pid}_cone{i}", 0.3, 0.8, (x, y, 0.4), E.mat("#FF6A13", 0.5), r, r2=0.04)
        E.torus(f"{pid}_bande{i}", 0.2, 0.04, (x, y, 0.45), E.mat("#FFFDF7", 0.5), r, ring=6)
    E.cyl(pid + "_mat", 0.06, 2.2, (0, 0.4, 1.1), E.mat("#5B6068", 0.5, metal=0.5), r)
    E.prism(pid + "_pan", 1.6, 1.4, 0.08, (0, 0.35, 2.0), E.mat("#F2B134", 0.5), r)
    E.text(pid + "_t", str(p.get("texte", "TRAVAUX")).upper()[:10], 0.22, (0, 0.29, 2.4), E.mat("#111827", 0.5), r)


def _taille(txt, base, largeur):
    """Taille de police qui fait tenir la ligne dans la largeur (≈ 0,7 × taille par signe, police grasse)."""
    return min(base, (largeur - 0.5) / max(1, 0.7 * len(txt)))


def o_fait(p, E):
    """Grand panneau « c'est arrivé en vrai » : titre, lignes, chiffre, source (vrais repères datés et sourcés).
    Lignes empilées de haut en bas, chacune réduite pour tenir dans le panneau (jamais coupée)."""
    pid, r = E.root(p, "fait")
    w = float(p.get("w", 5.2))   # image verticale : panneau plus étroit, cadré en entier
    bg = p.get("bg", "#0E2A5C")
    acc = p.get("accent", "#F2B134")
    rows = []
    if p.get("titre"):
        rows.append((str(p["titre"]).upper()[:34], 0.62, acc, 1.0))
    for ln in (p.get("lignes") or [])[:3]:
        rows.append((str(ln).upper()[:34], 0.42, "#FFFDF7", 0.8))
    if p.get("chiffre"):
        rows.append((str(p["chiffre"]).upper()[:20], 1.05, "#FFFDF7", 1.4))
    if p.get("detail"):
        rows.append((str(p["detail"]).upper()[:40], 0.36, acc, 0.8))
    if p.get("source"):
        rows.append((str(p["source"])[:40], 0.26, "#B8C4D6", 0.4))
    sizes = [_taille(t, b, w) for t, b, _, _ in rows]
    gaps = [s * 1.45 for s in sizes]
    h = max(2.6, sum(gaps) + 0.9)
    z0 = float(p.get("z", 1.6))
    for x in (-w / 2 + 0.5, w / 2 - 0.5):
        E.cyl(f"{pid}_post{x}", 0.12, z0 + 0.2, (x, 0.25, (z0 + 0.2) / 2), E.mat("#5B6068", 0.5, metal=0.5), r)
    E.box(pid + "_cadre", (w + 0.3, 0.18, h + 0.3), (0, 0.06, z0 + h / 2), E.mat("#FFFDF7", 0.5), r)
    E.box(pid + "_fond", (w, 0.24, h), (0, 0, z0 + h / 2), E.mat(bg, 0.55, 0.15), r)
    z = z0 + h - 0.45
    for i, ((t, _, col, em), s) in enumerate(zip(rows, sizes)):
        z -= s * 0.55
        E.text(f"{pid}_l{i}", t, s, (0, -0.17, z), E.mat(col, 0.4, em), r, extrude=0.01)
        z -= s * 0.9


OBJETS = {k[2:]: v for k, v in globals().items() if k.startswith("o_")}
