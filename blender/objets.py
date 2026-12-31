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
    tx = str(p.get("texte", "€"))
    E.text(pid + "_eur", tx, _tient(tx, 0.8, 3.1), (0, -0.6, 2.3), E.mat("#F2B134", 0.3, 0.8), r)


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
        an = str(p["annee"])[:12]         # l'année, ou l'événement du jour (« FIN DU MONDE »), alors en rouge
        long = len(an) > 6
        E.text(pid + "_an", an.upper(), 0.27 if long else 0.3, (0, -0.1, z - 1.2), E.mat("#D11A2F" if long else "#5B6068", 0.5), r)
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
    E.box(pid + "_ecran", (7.5, 0.2, 5.1), (0, 3.8, 3.85), E.mat(p.get("fond", "#0E2A88"), 0.3, 1.2), r)
    E.box(pid + "_cadre", (7.8, 0.15, 5.4), (0, 3.92, 3.85), E.mat("#111827", 0.4), r)
    # Titre sur 1 ou 2 lignes, centré, au-dessus de la tête : le cadre ne montre que ≈ 3,2 de large à cette distance
    # (23/12 : l'ancien titre partait du centre et sortait de l'image).
    mots, lignes = [m.replace("\u00a0", " ") for m in E.insecable(str(p.get("texte", "FLASH SPÉCIAL")).upper()[:28]).split(" ") if m], []
    if len(" ".join(mots)) > 12 and len(mots) > 1:
        c = min(range(1, len(mots)), key=lambda i: max(len(" ".join(mots[:i])), len(" ".join(mots[i:]))))
        lignes = [" ".join(mots[:c]), " ".join(mots[c:])]
    else:
        lignes = [" ".join(mots)]
    t = min(_tient(ln, 0.5, 2.9) for ln in lignes)
    for i, ln in enumerate(lignes):
        E.text(f"{pid}_txt{i}", ln, t, (0, 3.65, 5.4 + (len(lignes) - 1) * 0.29 - i * 0.58),
               E.mat("#FFFDF7", 0.3, 2.5), r)
    E.box(pid + "_bandeau", (7.5, 0.22, 0.7), (0, 3.62, 1.65), E.mat("#EF233C", 0.4, 0.6), r)
    for x in (-5.5, 5.5):
        E.cyl(f"{pid}_spot{x}", 0.08, 5.0, (x, 0.5, 2.5), E.mat("#2B2F36", 0.5, metal=0.6), r)
        E.cyl(f"{pid}_tete{x}", 0.4, 0.7, (x, 0.2, 5.0), E.mat("#111827", 0.4), r, rot=(75, 0, 0))


def o_tableau(p, E):
    """Tableau d'école (craie) : lignes de texte."""
    pid, r = E.root(p, "tableau")
    z = float(p.get("z", 2.6))
    E.box(pid + "_cadre", (4.6, 0.2, 2.8), (0, 0.05, z), E.mat("#8B5A2B", 0.6), r)
    E.box(pid + "_ardoise", (4.3, 0.22, 2.5), (0, 0, z), E.mat("#2F5D46", 0.95), r)
    lignes = [str(x)[:22] for x in (p.get("lignes") or [p.get("texte", "2 + 2 = 4")])][:3]
    for i, ln in enumerate(lignes):
        n = len(lignes)
        E.text(f"{pid}_l{i}", ln, _tient(ln, {1: 1.0, 2: 0.95}.get(n, 0.62), 4.0), (0, -0.13, z + (n - 1) * 1.1 / n - i * 2.2 / n),
               E.mat("#F4F1E8", 0.9, 0.3), r)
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
    lignes = [str(x)[:16] for x in (p.get("lignes") or [p.get("texte", "0 VUE")])][:3]
    for i, ln in enumerate(lignes):
        E.text(f"{pid}_l{i}", ln, _tient(ln, 0.24 if i else 0.3, 1.34), (0, -0.16, z + 0.5 - i * 0.55),
               E.mat("#FFFDF7" if i else "#F2B134", 0.3, 2.0), r)
    E.box(pid + "_support", (0.8, 0.6, 0.12), (0, 0.15, 0.06), E.mat("#2B2F36", 0.5), r)


def o_caddie(p, E):
    pid, r = E.root(p, "caddie")
    m = E.mat("#B8C0CC", 0.3, metal=0.9)
    E.box(pid + "_fond", (1.6, 1.0, 0.05), (0, 0, 0.9), m, r)
    for k_ in range(5):                                     # le panier : un vrai grillage, on voit les courses à travers
        zz, e_ = 0.92 + 0.245 * k_, 0.07 if k_ == 4 else 0.035
        for s_ in (-1, 1):
            E.box(f"{pid}_gx{k_}{s_}", (1.64, e_, e_), (0, 0.5 * s_, zz), m, r)
            E.box(f"{pid}_gy{k_}{s_}", (e_, 1.04, e_), (0.8 * s_, 0, zz), m, r)
    for k_ in range(9):
        for s_ in (-1, 1):
            E.box(f"{pid}_gz{k_}{s_}", (0.035, 0.035, 1.0), (-0.8 + 0.2 * k_, 0.5 * s_, 1.4), m, r)
            if k_ < 6:
                E.box(f"{pid}_gw{k_}{s_}", (0.035, 0.035, 1.0), (0.8 * s_, -0.5 + 0.2 * k_, 1.4), m, r)
    E.cyl(pid + "_poignee", 0.05, 1.3, (1.05, 0, 2.0), E.mat("#EF233C", 0.4), r, rot=(90, 0, 0))
    for x in (-0.7, 0.7):
        for y in (-0.4, 0.4):
            E.cyl(f"{pid}_r{x}{y}", 0.12, 0.08, (x, y, 0.14), E.mat("#111827", 0.6), r, rot=(0, 90, 0))
            E.box(f"{pid}_m{x}{y}", (0.05, 0.05, 0.75), (x, y, 0.55), m, r)
    rnd = random.Random(pid)
    plein = 0 if p.get("voisins") else int(p.get("articles", 9))      # ça déborde : rouleaux, fromages, bouteilles, saucissons, boîtes
    for i in range(plein):
        x, y = (-0.52, 0.02, 0.54, -0.28, 0.3)[i % 5] + rnd.uniform(-0.05, 0.05), (-0.2, 0.18)[i // 5 % 2] + rnd.uniform(-0.05, 0.05)
        zz = 1.18 + 0.44 * (i // 5) + (0.2 if i % 5 > 2 else 0.0)
        g = E.empty(f"{pid}_ag{i}", (x, y, zz), rnd.uniform(-18, 18), r)
        k_ = i * 3 % 5
        if k_ == 0:                                         # papier toilette
            E.cyl(f"{pid}_a{i}", 0.25, 0.36, (0, 0, 0), E.mat("#FFFDF7", 0.7), g, rot=(90, 0, 0), seg=32)
            E.cyl(f"{pid}_t{i}", 0.09, 0.38, (0, 0, 0), E.mat("#8A6240", 0.8), g, rot=(90, 0, 0), seg=20)
        elif k_ == 1:                                       # part de fromage
            E.prism(f"{pid}_a{i}", 0.52, 0.42, 0.34, (0, 0, -0.18), E.mat("#F9C74F", 0.4), g)
            for q, (dx, dz) in enumerate(((-0.08, -0.07), (0.1, -0.09), (0.0, 0.07))):
                E.sphere(f"{pid}_t{i}{q}", 0.045, (dx, -0.17, dz), E.mat("#E09F1F", 0.5), g)
        elif k_ == 2:                                       # bouteille
            E.cyl(f"{pid}_a{i}", 0.13, 0.5, (0, 0, 0.05), E.mat("#2E8B57", 0.15), g, seg=24)
            E.cyl(f"{pid}_t{i}", 0.05, 0.26, (0, 0, 0.42), E.mat("#2E8B57", 0.15), g, seg=16)
            E.cyl(f"{pid}_u{i}", 0.135, 0.18, (0, 0, 0.05), E.mat("#FFFDF7", 0.5), g, seg=24)
        elif k_ == 3:                                       # saucisson
            E.cyl(f"{pid}_a{i}", 0.12, 0.6, (0, 0, 0.08), E.mat("#A23B2A", 0.5), g, rot=(0, 24, 0), seg=20)
            E.sphere(f"{pid}_t{i}", 0.12, (0.12, 0, 0.35), E.mat("#A23B2A", 0.5), g)
        else:                                               # boîte
            E.box(f"{pid}_a{i}", (0.36, 0.28, 0.46), (0, 0, 0), E.mat(rnd.choice(["#EF233C", "#1649FF", "#F78FB3"]), 0.4), g, bevel=0.02)
    for i in range(min(3, int(p.get("voisins", 0)))):       # des voisins neufs, livrés debout dans le caddie
        x, c = (-0.5, 0.02, 0.52)[i], ("#F1C9A5", "#F6D7B0", "#F1C9A5")[i]     # rôle ridicule : peaux unies
        zt = 2.3 + (0.0, 0.32, 0.1)[i]
        E.box(f"{pid}_vc{i}", (0.5, 0.4, 0.8), (x, 0.05, zt - 0.72), E.mat(("#EF233C", "#1649FF", "#F2B134")[i], 0.5), r)
        E.box(f"{pid}_vt{i}", (0.5, 0.5, 0.5), (x, 0.05, zt), E.mat(c, 0.5), r, bevel=0.05)
        E.box(f"{pid}_vh{i}", (0.54, 0.54, 0.14), (x, 0.05, zt + 0.28), E.mat(("#3A2A1F", "#111827", "#B5542C")[i], 0.6), r)
        for s_ in (-0.12, 0.12):
            E.sphere(f"{pid}_vy{i}{s_}", 0.055, (x + s_, -0.2, zt + 0.05), E.mat("#111827", 0.3), r)
        E.box(f"{pid}_vb{i}", (0.2, 0.03, 0.05), (x, -0.21, zt - 0.13), E.mat("#5A1E2C", 0.5), r)
    if p.get("prix"):
        E.box(pid + "_etiq", (1.3, 0.05, 0.55), (0, -0.56, 1.45), E.mat("#FFFDF7", 0.6), r)
        E.text(pid + "_prix", str(p["prix"])[:10], _tient(str(p["prix"])[:10], 0.32, 1.2), (0, -0.6, 1.45), E.mat("#C8102E", 0.5), r)


def o_bureau(p, E):
    """Bureau du maire bancal. cale : un bulletin plié sous le pied trop court ; sinon il penche et tout glisse."""
    pid, r = E.root(p, "bureau")
    cale = bool(p.get("cale"))
    b = E.empty(pid + "_pivot", (-1.7, 0, 0), 0, r)
    b.rotation_euler = (0, 0 if cale else _rad(7), 0)
    bois, fonce = E.mat("#9A5B2C", 0.45), E.mat("#5E3517", 0.5)
    E.box(pid + "_plateau", (3.8, 1.7, 0.2), (1.7, 0, 2.0), bois, b, bevel=0.04)
    E.box(pid + "_face", (3.3, 0.1, 0.75), (1.7, -0.62, 1.55), fonce, b, bevel=0.03)
    E.box(pid + "_plaque", (1.7, 0.06, 0.42), (1.7, -0.7, 1.55), E.mat("#F2B134", 0.3, metal=0.4), b)
    t = str(p.get("texte") or "Maire").upper()[:12]
    E.text(pid + "_t", t, _tient(t, 0.3, 1.5), (1.7, -0.75, 1.55), E.mat("#111827", 0.5), b)
    for i, (x, y) in enumerate(((0.05, -0.65), (0.05, 0.65), (3.35, -0.65), (3.35, 0.65))):
        court = 0.4 if x > 1 else 0.0
        E.box(f"{pid}_pied{i}", (0.24, 0.24, 1.9 - court), (x, y, 0.95 + court / 2), fonce, b)
    E.cyl(pid + "_mug", 0.17, 0.36, (2.9, -0.35, 2.28), E.mat("#EF233C", 0.35), b)
    E.cyl(pid + "_lampe", 0.05, 0.9, (0.45, 0.2, 2.55), E.mat("#2B2F36", 0.4, metal=0.5), b)
    E.cyl(pid + "_abat", 0.38, 0.4, (0.45, 0.2, 3.05), E.mat("#2ECC71", 0.35, 0.6), b, r2=0.2)
    for i in range(5):
        f = E.box(f"{pid}_f{i}", (0.6, 0.45, 0.03), (1.3 + i * 0.09, -0.15 + 0.05 * i, 2.12 + i * 0.035), E.mat("#FFFDF7", 0.7), b)
        f.rotation_euler = (0, 0, _rad((-9, 5, 14, -4, 8)[i]))
    if cale:                        # LE bulletin, plié en huit, sous le pied trop court
        for i in range(3):
            E.box(f"{pid}_bul{i}", (0.9, 0.7, 0.12), (1.65, -0.72, 0.07 + i * 0.13), E.mat(("#FFFDF7", "#DDE6F0", "#FFFDF7")[i], 0.6), r)
        E.cyl(pid + "_fl", 0.3, 0.55, (1.65, -1.0, 1.0), E.mat("#EF233C", 0.4, 0.8), r, rot=(180, 0, 0), r2=0.02)


def _ecriteau(E, pid, r, texte, z, y=0.0):
    """Écriteau rouge planté au-dessus d'un objet (texte lisible de face)."""
    t = str(texte).upper()[:18]
    E.cyl(pid + "_em", 0.05, 1.0, (0, y + 0.1, z - 0.5), E.mat("#5B6068", 0.4, metal=0.5), r)
    E.box(pid + "_ec", (2.7, 0.12, 0.8), (0, y, z + 0.2), E.mat("#C8102E", 0.4), r, bevel=0.05)
    E.text(pid + "_et", t, _tient(t, 0.52, 2.4), (0, y - 0.09, z + 0.2), E.mat("#FFFDF7", 0.4, 1.0), r)


def o_viennoiserie(p, E):
    """Pain au chocolat géant (ou chocolatine…), les deux barres face caméra ; « texte » sur l'écriteau."""
    pid, r = E.root(p, "viennoiserie")
    dore, cuit, choco = E.mat("#D98E3F", 0.35), E.mat("#A85F22", 0.4), E.mat("#2E150B", 0.25)
    E.cyl(pid + "_ass", 2.1, 0.1, (0, 0, 0.05), E.mat("#FFFDF7", 0.2), r, seg=48)
    g = E.empty(pid + "_g", (0.1, 0, 0), 0, r)
    g.rotation_euler = (0, 0, _rad(34))             # de trois quarts : le feuilletage ET les deux barres se voient
    c = E.cyl(pid + "_corps", 1.0, 3.0, (0, 0, 0.8), dore, g, rot=(0, 90, 0), seg=40)
    c.scale = (0.7, 1, 1)
    for i in range(8):                              # feuilletage : bandes alternées, à peine en relief
        k = 1.0 - 0.02 * abs(i - 3.5)
        c = E.cyl(f"{pid}_f{i}", 1.05 * k, 0.17, (-1.2 + i * 0.345, 0, 0.8), cuit, g, rot=(0, 90, 0), seg=40)
        c.scale = (0.7, 1, 1)
    for j, y in enumerate((-0.42, 0.42)):
        E.cyl(f"{pid}_sp{j}", 0.4, 0.08, (-1.56, y, 0.8), cuit, g, rot=(0, 90, 0))
        E.cyl(f"{pid}_sq{j}", 0.31, 0.1, (-1.58, y, 0.8), dore, g, rot=(0, 90, 0))
        E.box(f"{pid}_c{j}", (0.34, 0.34, 0.3), (-1.55, y, 0.8), choco, g, bevel=0.05)
    if p.get("texte"):
        _ecriteau(E, pid, r, p["texte"], 2.6)


def o_fromage(p, E):
    """Demi-meule à raclette qui coule ; « texte » sur l'écriteau ; barbele : clôture tout autour."""
    pid, r = E.root(p, "fromage")
    jaune, croute, fondu = E.mat("#F6C443", 0.35), E.mat("#B9722B", 0.5), E.mat("#FFD966", 0.15)
    E.box(pid + "_pl", (4.0, 2.2, 0.16), (0, 0, 0.08), E.mat("#8B5A2B", 0.6), r, bevel=0.04)
    E.cyl(pid + "_cr", 1.55, 1.3, (0, 0.15, 0.82), croute, r, seg=48)
    E.cyl(pid + "_co", 1.47, 1.34, (0, 0.1, 0.83), jaune, r, seg=48)
    for i, (x, z, k) in enumerate(((-0.75, 0.95, 0.2), (0.15, 0.62, 0.15), (0.7, 1.1, 0.23), (-0.2, 1.2, 0.13), (1.0, 0.6, 0.12))):
        E.sphere(f"{pid}_t{i}", k, (x, 0.1 - math.sqrt(max(0.0, 1.47 ** 2 - x * x)), z), E.mat("#C98F1E", 0.5), r)
    for i, (x, h) in enumerate(((-1.0, 0.7), (-0.45, 1.05), (0.4, 0.85), (0.95, 0.5))):
        E.cyl(f"{pid}_g{i}", 0.13, h, (x, 0.02 - math.sqrt(max(0.0, 1.5 ** 2 - x * x)), 1.5 - h / 2), fondu, r)
    E.cyl(pid + "_top", 1.5, 0.1, (0, 0.1, 1.53), fondu, r, seg=48)
    if p.get("barbele"):
        for i, x in enumerate((-2.0, -0.67, 0.67, 2.0)):
            E.box(f"{pid}_b{i}", (0.12, 0.12, 1.5), (x, -1.9, 0.75), E.mat("#5E3517", 0.6), r)
        for z in (0.45, 0.85, 1.25):
            E.cyl(f"{pid}_f{z}", 0.025, 4.0, (0, -1.97, z), E.mat("#9AA3AF", 0.3, metal=0.9), r, rot=(0, 90, 0))
            for i in range(9):
                E.box(f"{pid}_x{z}{i}", (0.03, 0.03, 0.2), (-1.8 + i * 0.45, -1.97, z), E.mat("#9AA3AF", 0.3, metal=0.9), r, rot=(0, 45, 0))
    if p.get("texte"):
        _ecriteau(E, pid, r, p["texte"], 2.6)


def o_trophee(p, E):
    pid, r = E.root(p, "trophee")
    o = E.mat("#E8B923", 0.25, metal=0.95)
    E.box(pid + "_socle", (1.4, 1.4, 1.5), (0, 0, 0.75), E.mat("#2B2F36", 0.4), r)
    E.cyl(pid + "_tige", 0.15, 0.3, (0, 0, 1.6), o, r)
    E.cyl(pid + "_coupe", 0.25, 1.4, (0, 0, 2.4), o, r, r2=0.95)
    for x in (-1, 1):
        E.torus(f"{pid}_anse{x}", 0.35, 0.08, (x * 0.95, 0, 2.4), o, r, rot=(90, 0, 0), ring=8)
    if p.get("texte"):
        t = str(p["texte"]).upper()[:18]          # plaque plus large que le socle : lisible sur un téléphone
        E.box(pid + "_plaque", (2.3, 0.1, 0.62), (0, -0.76, 1.12), E.mat("#111827", 0.4), r, bevel=0.03)   # haute : au-dessus des sous-titres
        E.text(pid + "_t", t, _tient(t, 0.4, 2.1), (0, -0.83, 1.12), E.mat("#F2B134", 0.4, 1.2), r)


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
    E.prism(pid + "_pan", 1.6, 1.4, 0.08, (0, 0.35, 2.75), E.mat("#F2B134", 0.5), r)
    E.text(pid + "_ex", "!", 0.8, (0, 0.29, 3.2), E.mat("#111827", 0.5), r)
    t = str(p.get("texte", "TRAVAUX")).upper()[:18]            # le texte sur une vraie plaque, sous le triangle
    E.box(pid + "_plaque", (2.9, 0.1, 0.66), (0, 0.33, 2.3), E.mat("#F2B134", 0.5), r, bevel=0.04)
    E.text(pid + "_t", t, _tient(t, 0.42, 2.65), (0, 0.26, 2.3), E.mat("#111827", 0.5), r)


def _tient(txt, base, largeur):
    """Taille de police (Archivo Black, ≈ 0,72 × taille par signe) qui fait tenir le texte dans la largeur utile."""
    return min(base, largeur / max(1, 0.72 * len(txt)))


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


def o_gateau(p, E):
    """Pièce montée géante ; « texte » sur la plaque de devant."""
    pid, r = E.root(p, "gateau")
    creme, rose = E.mat("#FFF4E0", 0.45), E.mat("#F78FB3", 0.4)
    z = 0.0
    E.cyl(pid + "_plat", 1.95, 0.1, (0, 0, 0.05), E.mat("#B8C0CC", 0.25, metal=0.9), r)
    for i, (R, h) in enumerate(((1.7, 1.05), (1.25, 0.9), (0.8, 0.75))):
        E.cyl(f"{pid}_et{i}", R, h, (0, 0, 0.1 + z + h / 2), creme, r, seg=48)
        E.torus(f"{pid}_gl{i}", R, 0.11, (0, 0, 0.1 + z + h), rose, r, ring=8, seg=40)
        z += h
    for i in range(5):
        a = 2 * math.pi * i / 5
        x, y = 0.5 * math.cos(a), 0.5 * math.sin(a)
        E.cyl(f"{pid}_bg{i}", 0.05, 0.5, (x, y, 0.35 + z), E.mat(("#1649FF", "#FFFDF7", "#EF233C")[i % 3], 0.5), r)
        fl = E.sphere(f"{pid}_fl{i}", 0.07, (x, y, 0.68 + z), E.mat("#FFB347", 0.3, 10.0), r, scale=(1, 1, 1.8))
        _flotte(E, fl, amp=0.02, periode_f=11 + i * 2)
    if p.get("texte"):
        t = str(p["texte"]).upper()[:18]
        # à l'étage du milieu : jamais sous les sous-titres ni sous le bandeau de la couverture
        E.box(pid + "_plaque", (2.9, 0.12, 0.8), (0, -1.36, 1.68), E.mat("#5A2E1E", 0.35), r, bevel=0.06)
        E.text(pid + "_t", t, _tient(t, 0.56, 2.65), (0, -1.44, 1.68), E.mat("#FFFDF7", 0.4, 1.0), r)


def _dinde(E, pid, z, r, k=1.0):
    """Dinde rôtie posée sur son plat (k : échelle)."""
    peau, os_ = E.mat("#B5651D", 0.25), E.mat("#FFF4E0", 0.5)
    b = E.empty(pid + "_d", (0, 0, z), 0, r)
    b.scale = (k, k, k)
    E.cyl(pid + "_plat", 1.9, 0.12, (0, 0, 0.06), E.mat("#B8C0CC", 0.2, metal=0.9), b, seg=48)
    E.sphere(pid + "_corps", 1.0, (0, 0, 0.95), peau, b, scale=(1.35, 1.1, 0.88))
    for x in (-1, 1):
        cu = E.sphere(f"{pid}_cuisse{x}", 0.55, (x * 0.85, -0.75, 1.0), peau, b, scale=(0.72, 1.25, 0.72))
        cu.rotation_euler = (_rad(-28), 0, _rad(x * 14))
        o = E.cyl(f"{pid}_os{x}", 0.11, 0.7, (x * 0.98, -1.45, 1.36), os_, b, rot=(62, 0, 0))
        o.rotation_euler.z = _rad(x * 14)
        E.sphere(f"{pid}_bout{x}", 0.19, (x * 1.05, -1.78, 1.52), os_, b)
        E.sphere(f"{pid}_aile{x}", 0.42, (x * 1.28, 0.1, 0.95), peau, b, scale=(0.5, 1.2, 0.7))
    rnd = random.Random(pid)
    for i in range(12):
        a = 2 * math.pi * i / 12
        E.sphere(f"{pid}_g{i}", rnd.uniform(0.16, 0.24), (1.62 * math.cos(a), 1.5 * math.sin(a), 0.22),
                 E.mat(rnd.choice(["#D7263D", "#4FA35A", "#F2B134"]), 0.4), b)
    return b


def o_dinde(p, E):
    """Dinde géante ; « texte » sur un petit drapeau planté dedans."""
    pid, r = E.root(p, "dinde")
    _dinde(E, pid, 0.0, r, 1.25)
    if p.get("texte"):
        t = str(p["texte"]).upper()[:16]
        E.cyl(pid + "_mat", 0.05, 2.0, (0, -0.1, 2.9), E.mat("#5B6068", 0.4, metal=0.6), r)
        E.box(pid + "_drap", (2.9, 0.08, 0.85), (0, -0.12, 3.6), E.mat("#EF233C", 0.5), r, bevel=0.03)
        E.text(pid + "_t", t, _tient(t, 0.55, 2.65), (0, -0.18, 3.6), E.mat("#FFFDF7", 0.4, 0.8), r)


def o_cartes(p, E):
    """Éventail de cartes d'un jeu des familles : « titre » (bandeau) et « nom » sur la carte du milieu."""
    pid, r = E.root(p, "cartes")
    z = 2.3
    cols = ("#1649FF", "#2ECC71", "#EF233C", "#F2B134", "#8E44AD")
    for i, a in enumerate((-34, 34, -17, 17, 0)):
        piv = E.empty(f"{pid}_piv{i}", (0, 0.10 * (4 - i) * 0.5, z - 1.9), 0, r)
        piv.rotation_euler = (0, _rad(a), 0)
        E.box(f"{pid}_c{i}", (1.9, 0.05, 2.8), (0, 0, 1.9), E.mat("#FFFDF7", 0.4), piv, bevel=0.05)
        E.box(f"{pid}_b{i}", (1.66, 0.06, 0.56), (0, -0.01, 2.86), E.mat(cols[(i + 2) % 5], 0.4), piv)
        E.quad(f"{pid}_v{i}", 1.0, 1.0, (0, -0.045, 1.95), E.face_mat(("blase", "colere", "fier", "choque",
               p.get("visage") or "blase")[i], "brun"), piv)
    t, n = str(p.get("titre", "FAMILLE")).upper()[:14], str(p.get("nom", "OUI MAIS…")).upper()[:16]
    E.text(pid + "_t", t, _tient(t, 0.34, 1.5), (0, -0.09, z + 0.96), E.mat("#FFFDF7", 0.4, 0.8), r)
    E.text(pid + "_n", n, _tient(n, 0.4, 1.7), (0, -0.09, z - 0.9), E.mat("#111827", 0.5), r)


def o_vaisselle(p, E):
    """La montagne d'assiettes sales."""
    pid, r = E.root(p, "vaisselle")
    rnd = random.Random(pid)
    E.box(pid + "_evier", (3.6, 1.5, 1.0), (0, 0, 0.5), E.mat("#9AA3AF", 0.25, metal=0.8), r, bevel=0.04)
    for k, (x, n) in enumerate(((-1.1, 17), (0.0, 26), (1.1, 13))):
        for i in range(n):
            E.cyl(f"{pid}_a{k}_{i}", 0.52, 0.05, (x + rnd.uniform(-0.05, 0.05) + 0.05 * math.sin(i * 0.5),
                  rnd.uniform(-0.04, 0.04), 1.05 + i * 0.085), E.mat(("#FFFDF7", "#DDE6F0", "#F7E3C5")[i % 3], 0.2), r, r2=0.6)
    for i in range(26):
        E.sphere(f"{pid}_m{i}", rnd.uniform(0.08, 0.2), (rnd.uniform(-1.6, 1.6), rnd.uniform(-0.75, -0.3), 1.05),
                 E.mat("#FFFFFF", 0.1), r)


def o_feu(p, E):
    """Feu tricolore. etat : rouge, vert, eteint."""
    pid, r = E.root(p, "feu")
    E.cyl(pid + "_mat", 0.12, 2.6, (0, 0, 1.3), E.mat("#3B3F46", 0.4, metal=0.5), r)
    E.box(pid + "_boite", (1.0, 0.6, 2.5), (0, 0, 3.5), E.mat("#1F2329", 0.4), r, bevel=0.08)
    et = p.get("etat", "rouge")
    for i, (nom, col) in enumerate((("rouge", "#EF233C"), ("orange", "#F2B134"), ("vert", "#2ECC71"))):
        on = nom == et
        E.sphere(f"{pid}_l{i}", 0.32, (0, -0.24, 4.28 - i * 0.78), E.mat(col if on else "#4A4F57", 0.3, 5.0 if on else 0.0), r)
        E.cyl(f"{pid}_v{i}", 0.4, 0.24, (0, -0.36, 4.28 - i * 0.78), E.mat("#111827", 0.5), r, rot=(90, 0, 0), r2=0.36)


def o_panneaux(p, E):
    """Trois panneaux de règles plantés dans le trottoir : « textes » (une règle par panneau, lisible)."""
    pid, r = E.root(p, "panneaux")
    tx = [str(x).upper() for x in (p.get("textes") or ["INTERDIT"])][:3]
    cols = ("#EF233C", "#1649FF", "#F2B134")
    for i, t in enumerate(tx):
        g = E.empty(f"{pid}_g{i}", (0, -0.25 * i, 0), 0, r)     # le plus bas devant : aucun poteau sur un texte
        z = 3.9 - i * 1.25
        E.cyl(f"{pid}_mat{i}", 0.07, z, ((-1) ** i * 1.05, 0.1, z / 2), E.mat("#9AA3AF", 0.4, metal=0.6), g)
        b = E.empty(f"{pid}_rot{i}", (0, 0, z), 0, g)
        b.rotation_euler = (0, _rad((-3, 4, -2)[i]), 0)
        E.box(f"{pid}_pan{i}", (3.1, 0.1, 1.05), (0, 0, 0), E.mat("#FFFDF7", 0.4), b, bevel=0.05)
        E.box(f"{pid}_fond{i}", (2.94, 0.12, 0.89), (0, -0.005, 0), E.mat(cols[i % 3], 0.4), b, bevel=0.04)
        ws, l1, l2 = t.split(), t, ""
        if len(t) > 13 and len(ws) > 1:
            c = min(range(1, len(ws)), key=lambda j: abs(len(" ".join(ws[:j])) - len(" ".join(ws[j:]))))
            l1, l2 = " ".join(ws[:c]), " ".join(ws[c:])
        for j, ln in enumerate([x for x in (l1, l2) if x]):
            E.text(f"{pid}_t{i}_{j}", ln, _tient(ln, 0.34 if l2 else 0.46, 2.7), (0, -0.09, (0.2 - 0.4 * j) if l2 else 0),
                   E.mat("#111827" if i % 3 == 2 else "#FFFDF7", 0.4, 0.0 if i % 3 == 2 else 0.7), b)


def o_addition(p, E):
    """La note : un ticket de caisse géant qui se déroule. « lignes » [libellé, …] et « total »."""
    pid, r = E.root(p, "addition")
    pap = E.mat("#FFFDF7", 0.7)
    E.box(pid + "_pap", (2.6, 0.05, 4.6), (0, 0, 2.4), pap, r)
    for i in range(9):          # bas du ticket qui traîne par terre vers la caméra
        E.box(f"{pid}_v{i}", (2.6, 0.5, 0.05), (0, -0.25 - i * 0.48, 0.1 + 0.09 * math.sin(i * 1.3)), pap, r)
    enc = E.mat("#111827", 0.6)
    t = str(p.get("titre", "ADDITION")).upper()[:18]
    E.text(pid + "_ti", t, _tient(t, 0.42, 2.3), (0, -0.06, 4.3), enc, r)
    for i, ln in enumerate([str(x).upper()[:20] for x in (p.get("lignes") or [])][:4]):
        E.text(f"{pid}_l{i}", ln, _tient(ln, 0.25, 2.3), (0, -0.06, 3.65 - i * 0.42), enc, r)
    E.box(pid + "_trait", (2.2, 0.06, 0.04), (0, -0.01, 1.98), enc, r)
    tot = str(p.get("total", "")).upper()[:16]
    if tot:
        E.text(pid + "_tt", str(p.get("libelle") or "TOTAL").upper()[:12], 0.3, (0, -0.06, 1.68), enc, r)
        E.text(pid + "_to", tot, _tient(tot, 0.6, 2.35), (0, -0.06, 1.2), E.mat("#D7263D", 0.4, 0.6), r)


def _sapin(E, pid, x, y, r, k=1.0):
    g = E.empty(pid, (x, y, 0), 0, r)
    g.scale = (k, k, k)
    E.cyl(pid + "_tr", 0.18, 0.6, (0, 0, 0.3), E.mat("#6B4423", 0.7), g)
    rnd = random.Random(pid)
    for i, (R, h, z) in enumerate(((1.35, 1.7, 1.3), (1.05, 1.5, 2.3), (0.72, 1.3, 3.2))):
        E.cyl(f"{pid}_c{i}", R, h, (0, 0, z), E.mat("#1E7A46", 0.6), g, r2=0.08, seg=10)
        for j in range(6):
            a = 2 * math.pi * j / 6 + i
            E.sphere(f"{pid}_b{i}{j}", 0.1, (R * 0.72 * math.cos(a), R * 0.72 * math.sin(a), z - h * 0.24),
                     E.mat(rnd.choice(["#EF233C", "#F2B134", "#1649FF", "#FFFDF7"]), 0.2, 2.2), g)
    E.sphere(pid + "_et", 0.17, (0, 0, 3.95), E.mat("#FFD166", 0.2, 6.0), g)


def o_salon(p, E):
    """Fond de pièce (plancher, mur, et selon « piece » : noel = sapin, guirlande ; mairie = drapeaux, cadre).
    Remplace la rue derrière les personnages : toute la scène se passe dedans, sans trou vide."""
    pid, r = E.root(p, "salon")
    noel = p.get("piece", "noel") == "noel"
    y = 3.4
    if p.get("piece") == "resto":                       # le bistrot : carrelage, lambris, ardoise, lampes
        E.box(pid + "_sol", (15, 17, 0.2), (0, -4.0, 0.04), E.mat("#EAD9BC", 0.5), r)
        for i in range(12):
            for j in range(14):
                if (i + j) % 2:
                    E.box(f"{pid}_ca{i}_{j}", (1.2, 1.2, 0.02), (-6.6 + i * 1.2, -11.8 + j * 1.2, 0.142), E.mat("#A8452F", 0.45), r)
        E.box(pid + "_mur", (17, 0.2, 13.0), (0, y, 6.5), E.mat("#1F6F63", 1.0), r)
        E.box(pid + "_lam", (15, 0.26, 2.0), (0, y - 0.03, 1.0), E.mat("#7A4A26", 0.5), r)
        E.box(pid + "_lis", (15, 0.34, 0.14), (0, y - 0.05, 2.05), E.mat("#C9A227", 0.3, metal=0.6), r)
        for i in range(13):
            E.box(f"{pid}_ln{i}", (0.05, 0.28, 1.8), (-6.6 + i * 1.1, y - 0.05, 1.0), E.mat("#5A3A22", 0.6), r)
        x = float(p.get("ardoise", -2.1))
        E.box(pid + "_ac", (2.5, 0.12, 2.5), (x, y - 0.14, 3.95), E.mat("#C9A06A", 0.5), r, bevel=0.05)
        E.box(pid + "_ar", (2.2, 0.14, 2.2), (x, y - 0.16, 3.95), E.mat("#22302C", 0.8), r)
        for i, (t, h, c) in enumerate((("MENU", 0.36, "#FFFDF7"), ("25 €", 0.44, "#FFD166"), ("HOMARD", 0.36, "#FFFDF7"), ("80 €", 0.44, "#FFD166"))):
            E.text(f"{pid}_at{i}", t, h, (x, y - 0.25, 4.72 - 0.5 * i), E.mat(c, 0.6, 0.7), r)
        for i, xl in enumerate((-2.6, 0.2, 3.0)):
            E.cyl(f"{pid}_fi{i}", 0.02, 4.0, (xl, y - 1.5, 8.0), E.mat("#20242E", 0.5), r)
            E.cyl(f"{pid}_ab{i}", 0.62, 0.46, (xl, y - 1.5, 5.95), E.mat("#EF233C", 0.35), r, r2=0.12, seg=32)
            E.sphere(f"{pid}_am{i}", 0.2, (xl, y - 1.5, 5.75), E.mat("#FFE3A0", 0.3, 9.0), r)
        E.box(pid + "_mi", (2.2, 0.08, 1.5), (2.6, y - 0.14, 4.0), E.mat("#C9A227", 0.3, metal=0.8), r, bevel=0.05)
        E.box(pid + "_mj", (1.95, 0.1, 1.25), (2.6, y - 0.15, 4.0), E.mat("#BFD8DC", 0.1, metal=0.6), r)
        E.point_light(pid + "_lum", 420, (0, -1.6, 6.4), color="#FFD9A0", radius=0.3, parent=r)
        return
    if p.get("piece") in ("chambre", "toit", "hall"):
        {"chambre": _chambre, "toit": _sur_le_toit, "hall": _hall}[p["piece"]](E, pid, r, y, p)
        return
    E.box(pid + "_sol", (13, 15, 0.2), (0, -3.0, 0.04), E.mat("#9C6B3F" if noel else "#C9B38C", 0.5), r)
    for i in range(12):
        E.box(f"{pid}_lat{i}", (0.03, 15, 0.21), (-6 + i * 1.09, -3.0, 0.04), E.mat("#7A4E2D" if noel else "#A8926B", 0.6), r)
    E.box(pid + "_mur", (15, 0.2, 12.0), (0, y, 6.0), E.mat("#A83244" if noel else "#DDE3EA", 0.8), r)
    E.box(pid + "_plinthe", (13, 0.26, 0.9), (0, y - 0.03, 0.45), E.mat("#FFF4E0" if noel else "#3A4A68", 0.6), r)
    if noel:
        _sapin(E, pid + "_sapin", 2.75, y - 1.35, r, 1.1)
        cols = ("#FFD166", "#EF233C", "#2ECC71", "#4DA3FF")
        for i in range(19):
            x = -4.5 + i * 0.5
            E.sphere(f"{pid}_g{i}", 0.08, (x, y - 0.2, 4.55 - 0.32 * abs(math.sin(i * math.pi / 6))), E.mat(cols[i % 4], 0.3, 6.0), r)
        E.box(pid + "_fen", (1.9, 0.08, 2.1), (-2.5, y - 0.12, 3.0), E.mat("#16305C", 0.3, 0.35), r)
        for (sx, sz, dx, dz) in ((2.1, 0.12, 0, 1.05), (2.1, 0.12, 0, -1.05), (0.12, 2.1, -1.0, 0), (0.12, 2.1, 1.0, 0),
                                 (0.08, 2.1, 0, 0), (1.9, 0.08, 0, 0)):
            E.box(f"{pid}_mt{dx}{dz}{sx}", (sx, 0.12, sz), (-2.5 + dx, y - 0.16, 3.0 + dz), E.mat("#FFF4E0", 0.5), r)
        E.point_light(pid + "_lum", 420, (0, -0.6, 4.6), color="#FFC98A", radius=0.8, parent=r)
    else:
        for i, x in enumerate((-2.9, 2.9)):
            E.cyl(f"{pid}_hp{i}", 0.05, 4.2, (x, y - 0.5, 2.1), E.mat("#C9A227", 0.3, metal=0.9), r)
            for j, c in enumerate(("#1649FF", "#FFFDF7", "#EF233C")):
                E.box(f"{pid}_dr{i}{j}", (0.34, 0.05, 1.7), (x + 0.24 + j * 0.34, y - 0.5, 3.2), E.mat(c, 0.6), r)
        E.box(pid + "_cadre", (1.7, 0.08, 2.0), (0, y - 0.14, 4.4), E.mat("#C9A227", 0.3, metal=0.8), r)
        E.box(pid + "_toile", (1.45, 0.1, 1.75), (0, y - 0.15, 4.4), E.mat("#24406E", 0.6), r)
        E.point_light(pid + "_lum", 300, (0, -0.8, 4.8), color="#FFF1DA", radius=0.8, parent=r)


def o_table_noel(p, E):
    """Table du réveillon : nappe, dinde, bougies, assiettes, verres (les convives sont posés derrière)."""
    pid, r = E.root(p, "table_noel")
    E.box(pid + "_nappe", (5.6, 1.7, 1.02), (0, 0, 0.51), E.mat("#FFFDF7", 0.7), r, bevel=0.04)
    E.box(pid + "_chemin", (5.62, 0.6, 1.03), (0, 0, 0.515), E.mat("#C8102E", 0.6), r)
    galette = p.get("plat") == "galette"
    if galette:                                     # la galette des rois, inclinée vers la caméra, et sa couronne
        g = E.empty(pid + "_gg", (0, -0.05, 1.5), 0, r)
        g.rotation_euler = (_rad(-38), 0, 0)
        _galette(E, pid, g, 0.72)
        _couronne(E, pid, r, 1.0, -0.45, 1.05, 0.55)
    elif p.get("plat") == "jeu":                    # le jeu de société, relevé vers la caméra
        galette = True
        g = E.empty(pid + "_gj", (0, -0.1, 1.42), 0, r)
        g.rotation_euler = (_rad(28), 0, 0)
        _jeu(E, pid, g, 1.75, p.get("texte", ""))
        E.box(pid + "_gk", (1.3, 0.5, 0.36), (0, 0.35, 1.2), E.mat("#7A4A26", 0.6), r)
    else:
        _dinde(E, pid, 1.03, r, 0.42)
    for i, x in enumerate((-1.35, 1.35)):
        E.cyl(f"{pid}_bg{i}", 0.06, 0.62, (x, 0.05, 1.34), E.mat("#FFF4E0", 0.6), r)
        fl = E.sphere(f"{pid}_fl{i}", 0.06, (x, 0.05, 1.72), E.mat("#FFB347", 0.3, 12.0), r, scale=(1, 1, 1.9))
        _flotte(E, fl, amp=0.02, periode_f=12 + i * 3)
    for i, (x, y, s_, c, c2) in enumerate(((-1.35, -1.5, 0.8, "#1649FF", "#F2B134"), (-0.35, -1.85, 0.62, "#2ECC71", "#EF233C"),
                                           (0.62, -1.6, 0.9, "#EF233C", "#FFFDF7"), (1.6, -1.8, 0.66, "#8E44AD", "#F2B134"))[:0 if galette else 4]):
        g = E.box(f"{pid}_ca{i}", (s_, s_ * 0.9, s_ * 0.8), (x, y, 0.12 + s_ * 0.4), E.mat(c, 0.35), r, bevel=0.03)
        E.box(f"{pid}_ru{i}", (s_ * 0.16, s_ * 0.92, s_ * 0.82), (0, 0, 0), E.mat(c2, 0.35), g)
        E.box(f"{pid}_rv{i}", (s_ * 1.02, s_ * 0.16, s_ * 0.82), (0, 0, 0), E.mat(c2, 0.35), g)
    for i, x in enumerate((-2.2, -0.95, 0.95, 2.2)):
        E.cyl(f"{pid}_as{i}", 0.36, 0.04, (x, -0.45, 1.06), E.mat("#DDE6F0", 0.2), r)
        E.cyl(f"{pid}_ve{i}", 0.09, 0.3, (x + 0.42, -0.3, 1.2), E.mat("#8E1B32", 0.1), r, r2=0.12)


def _galette(E, pid, r, R=1.55, part=0.0):
    """Galette des rois vue de face (plan XZ) : bord cannelé, rosace, et la part retirée (« part » en %)."""
    dore, cuit, clair = E.mat("#E0A03C", 0.35), E.mat("#A8641F", 0.45), E.mat("#F0BE62", 0.35)
    E.cyl(pid + "_ga", R, 0.26, (0, 0, 0), dore, r, rot=(90, 0, 0), seg=64)
    n = 26
    for i in range(n):                              # bord cannelé
        a = 2 * math.pi * i / n
        E.sphere(f"{pid}_gb{i}", 0.17 * R / 1.55, (R * math.cos(a), 0, R * math.sin(a)), dore if i % 2 else clair, r, scale=(1, 0.85, 1))
    E.torus(pid + "_gt", R * 0.86, 0.035, (0, -0.13, 0), cuit, r, rot=(90, 0, 0), ring=8)
    for i in range(12):                             # rosace : traits courbes, en deux segments
        a = 360 * i / 12
        for j, (d, da, inc) in enumerate(((0.32, 0, 24), (0.62, 17, 46))):
            b = _rad(a + da)
            E.box(f"{pid}_gr{i}{j}", (R * 0.36, 0.03, 0.055), (R * d * math.cos(b), -0.14, R * d * math.sin(b)), cuit, r,
                  rot=(0, -(a + da + inc), 0))
    E.sphere(pid + "_gc", 0.1, (0, -0.13, 0), cuit, r)
    if part:                                        # le trou laissé par la part, pointe au centre
        t = math.tan(math.pi * min(float(part), 45) / 100)
        E.prism(pid + "_trou", 2 * (R + 0.12) * t, R + 0.12, 0.34, (0, -0.02, R + 0.12), E.mat("#3A2416", 0.8), r, rot=(0, 180, 0))


def _couronne(E, pid, r, x, y, z, k=1.0):
    """Couronne en carton doré, posée."""
    o = E.mat("#F2B134", 0.35, metal=0.4)
    for i in range(12):
        a = 2 * math.pi * i / 12
        b = E.empty(f"{pid}_co{i}", (x + 0.5 * k * math.cos(a), y + 0.5 * k * math.sin(a), z), 0, r)
        b.rotation_euler = (0, 0, a + math.pi / 2)
        E.box(f"{pid}_cb{i}", (0.28 * k, 0.04, 0.24 * k), (0, 0, 0.12 * k), o, b)
        E.prism(f"{pid}_cp{i}", 0.28 * k, 0.26 * k, 0.04, (0, 0, 0.24 * k), o, b)


def o_galette(p, E):
    """Galette des rois géante sur son présentoir ; « part » (en %) : une part de cette taille sort de la galette ;
    « texte » sur l'écriteau."""
    pid, r = E.root(p, "galette")
    part = float(p.get("part") or 0)
    E.cyl(pid + "_pied", 0.95, 0.12, (0, 0.2, 0.06), E.mat("#2B2F36", 0.4), r, seg=40)
    g = E.empty(pid + "_g", (-0.5 if part else 0, 0, 1.95), 0, r)
    g.rotation_euler = (_rad(-14), 0, 0)
    E.cyl(pid + "_carton", 1.85, 0.08, (0, 0.2, 0), E.mat("#F2D27A", 0.3, metal=0.5), g, rot=(90, 0, 0), seg=48)
    _galette(E, pid, g, 1.55, part)
    if part:                                        # la part, sortie, grandeur nature… et sa minuscule assiette
        t = math.tan(math.pi * min(part, 45) / 100)
        s = E.empty(pid + "_s", (1.0, -1.35, 0.35), 0, r)
        E.cyl(pid + "_as", 0.62, 0.07, (0, 0, 0.0), E.mat("#FFFDF7", 0.2), s, seg=40)
        E.prism(pid + "_pa", 2 * 1.55 * t, 1.55, 0.26, (0, 0, 1.62), E.mat("#F0BE62", 0.35), s, rot=(0, 180, 0))
        E.box(pid + "_pb", (2 * 1.55 * t + 0.03, 0.3, 0.12), (0, 0, 1.62), E.mat("#A8641F", 0.45), s, bevel=0.02)
    else:
        _couronne(E, pid, r, 1.35, -0.7, 0.02, 1.15)
    if p.get("texte"):
        _ecriteau(E, pid, r, p["texte"], 4.05)


def o_dessous_table(p, E):
    """Sous la table : le plateau et la nappe au-dessus de la tête, les pieds de table, et les jambes des convives derrière."""
    pid, r = E.root(p, "dessous_table")
    nappe, bord, bois = E.mat("#FFFDF7", 0.7), E.mat("#C8102E", 0.6), E.mat("#7A4A26", 0.6)
    z = float(p.get("z", 3.5))
    E.box(pid + "_pl", (3.3, 2.6, 0.14), (0, 0.3, z), bois, r)
    E.box(pid + "_na", (3.5, 2.8, 0.05), (0, 0.3, z + 0.1), nappe, r)
    E.box(pid + "_av", (3.5, 0.05, 0.4), (0, -1.1, z - 0.08), nappe, r)
    E.box(pid + "_bo", (3.5, 0.06, 0.09), (0, -1.11, z - 0.25), bord, r)
    for i, x in enumerate((-1.4, 1.4)):
        for j, y in enumerate((-0.75, 1.4)):
            E.box(f"{pid}_p{i}{j}", (0.2, 0.2, z), (x, y, z / 2), bois, r)
    for i, (x, c) in enumerate(((-0.95, "#9B72CF"), (0.0, "#22306B"), (0.95, "#C8102E"))):      # les convives, assis derrière
        for k in (-0.2, 0.2):
            E.box(f"{pid}_j{i}{k}", (0.34, 0.36, 1.9), (x + k, 2.0, 1.15), E.mat(c, 0.6), r, bevel=0.03)
            E.box(f"{pid}_c{i}{k}", (0.36, 0.62, 0.2), (x + k, 1.86, 0.1), E.mat("#1C1C22", 0.4), r, bevel=0.03)
    E.point_light(pid + "_l", 130, (0, -1.7, z - 0.6), color="#FFE3B8", radius=0.6, parent=r, shadow=False)
    if p.get("butin"):                              # la fraude : quatre hôtels rouges et les liasses, à ses pieds
        rouge = E.mat("#EF233C", 0.35)
        for i, (x, y, s_) in enumerate(((-1.28, -1.15, 0.72), (1.3, -1.1, 0.78), (-1.5, -2.0, 0.6), (1.42, -2.0, 0.64))):
            E.box(f"{pid}_ho{i}", (s_, s_ * 1.1, s_ * 1.25), (x, y, 0.62 * s_ + 0.12), rouge, r, bevel=0.02)
            E.prism(f"{pid}_ht{i}", s_ * 1.3, s_ * 0.55, s_ * 1.2, (x, y, 1.24 * s_ + 0.12), rouge, r)
            for q in (-0.2, 0.2):
                E.box(f"{pid}_hf{i}{q}", (0.2 * s_, 0.03, 0.26 * s_), (x + q * s_, y - 0.56 * s_, 0.8 * s_ + 0.12), E.mat("#FFE08A", 0.3, 1.6), r)
        for i, (x, y, c, n_) in enumerate(((-0.5, -1.75, "#8CD0FF", 7), (0.2, -1.95, "#F9C74F", 10), (0.72, -1.55, "#F78FB3", 5))):
            for j in range(n_):
                E.box(f"{pid}_bi{i}{j}", (0.62, 0.36, 0.06), (x + 0.03 * ((j * 7) % 3 - 1), y, 0.16 + 0.07 * j), E.mat(c, 0.6), r,
                      rot=(0, 0, ((j * 13) % 9) - 4))


SORTIE = ((-2.44, -2.44, -45), (-0.9, -3.9, -52), (-0.45, -6.1, -82), (-0.9, -10.4, -95))      # x, y, cap (degrés)


def sortie_rond_point(cible, E, f0, f1, f2):
    """La voiture qui sort : clignotant dès l'image f0 (10 images allumé, 10 éteint), départ à f1, hors champ à f2."""
    import math
    for k in range(2):
        for nom in (f"{cible}_cl{k}", f"{cible}_ch{k}"):
            o = E.bpy.data.objects[nom]
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=1)
            for j, f in enumerate(range(f0, f2 + 1, 10)):
                if f > 1:
                    o.keyframe_insert("hide_render", frame=f - 1)
                o.hide_render = j % 2 == 1
                o.keyframe_insert("hide_render", frame=f)
    v = E.OBJ[cible + "_sort"]
    z = v.location.z
    E.set_interp("BEZIER")
    v.keyframe_insert("location", frame=1)
    v.keyframe_insert("rotation_euler", frame=1)
    for u, (x, y, h) in zip((0.0, 0.38, 0.66, 1.0), SORTIE):
        f = round(f1 + u * (f2 - f1))
        v.location = (x, y, z)
        v.rotation_euler.z = math.radians(h)
        v.keyframe_insert("location", frame=f)
        v.keyframe_insert("rotation_euler", frame=f)


def o_rond_point(p, E):
    """Rond-point plein à ras bord : les voitures tournent sans fin autour d'un îlot. « texte » : le panneau au milieu
    (≤ 14 signes) ; « voitures » : combien ; « habitants » : combien de gens vivent sur l'îlot (4 au plus) ;
    « sortie » : tout le monde s'arrête, une seule voiture met son clignotant et s'en va (événement « sortie »)."""
    pid, r = E.root(p, "rond_point")
    E.cyl(pid + "_route", 5.0, 0.08, (0, 0, 0.05), E.mat("#4A4E57", 0.7), r, seg=72)
    E.cyl(pid + "_ilot", 2.0, 0.36, (0, 0, 0.2), E.mat("#5FBF4F", 0.6), r, seg=56)
    E.torus(pid + "_bord", 2.02, 0.11, (0, 0, 0.3), E.mat("#FFFDF7", 0.5), r, seg=56, ring=8)
    n = max(2, min(8, int(p.get("voitures", 8))))
    cols = ["#EF233C", "#FFFDF7", "#1649FF", "#F2B134", "#2E8B57", "#8E9AAF", "#FF6A13", "#B983FF"]
    peaux = ["#F1C9A5", "#8D5524", "#E0AC7E", "#F6D7B0", "#C68642"]
    sortie = bool(p.get("sortie"))
    for i in range(n):
        if sortie and 200 < 360.0 * i / n < 300:       # la place devant : c'est par là qu'elle sort
            continue
        pv = E.empty(f"{pid}_pv{i}", (0, 0, 0.09), 360.0 * i / n, r)
        E.OBJ[f"{pid}_pv{i}"] = pv
        if not sortie:
            pv["orbit_period"] = float(p.get("periode", 11.0))
        c = {"id": f"{pid}_car{i}", "at": [3.45, 0, 0], "rot": 90, "color": cols[i % len(cols)]}
        if i % 2 == 0 or sortie:    # une voiture sur deux est décapotée : on voit le conducteur
            c["driver"] = {"skin": peaux[i % 5], "shirt": cols[(i + 3) % 8], "hair": ("court", "long", "herisse", "plaque")[i // 2 % 4],
                           "hair_color": "#2B1D14", "scale": 0.8,
                           "faces": ["choque" if sortie else ("fatigue", "colere", "blase", "choque")[i // 2 % 4]]}
        o = E.p_car(c, parent=pv)
        o.scale = (0.6, 0.6, 0.6)
    if sortie:
        E.box(pid + "_voie", (2.7, 9.0, 0.1), (-0.75, -8.9, 0.13), E.mat("#4A4E57", 0.7), r)       # la voie de sortie
        for j in range(4):
            E.box(f"{pid}_tiret{j}", (0.14, 1.0, 0.02), (-0.75, -6.0 - 2.0 * j, 0.19), E.mat("#FFFDF7", 0.5), r)
        x, y, h = SORTIE[0]
        o = E.p_car({"id": pid + "_sort", "at": [x, y, 0.09], "rot": h, "color": "#FF4FA3",
                     "driver": {"skin": "#E0AC7E", "shirt": "#F2B134", "hair": "long", "hair_color": "#6B2A16",
                                "faces": ["fier"], "tenue": "lunettes_soleil", "scale": 0.8}}, parent=r)
        o.scale = (0.72, 0.72, 0.72)
        for k, cx in enumerate((1.72, -1.78)):      # clignotants gauches (avant, arrière), énormes
            E.sphere(f"{pid}_cl{k}", 0.27, (cx, 0.92, 1.08), E.mat("#FF9A1F", 0.3, 9.0), o)
            E.sphere(f"{pid}_ch{k}", 0.55, (cx, 0.92, 1.08), E.mat("#FFB347", 0.4, 2.5, alpha=0.28), o)
    t = str(p.get("texte", "")).upper()[:14]
    if t:
        for x in (-1.2, 1.2):
            E.cyl(f"{pid}_mat{x}", 0.06, 2.9, (x, 0.12, 1.8), E.mat("#9AA3AF", 0.4, metal=0.6), r)
        E.box(pid + "_pan", (3.5, 0.1, 1.1), (0, 0.05, 3.1), E.mat("#FFFDF7", 0.4), r, bevel=0.05)
        E.box(pid + "_fond", (3.34, 0.12, 0.94), (0, 0.045, 3.1), E.mat("#1649FF", 0.4), r, bevel=0.04)
        E.text(pid + "_t", t, _tient(t, 0.5, 3.05), (0, -0.03, 3.1), E.mat("#FFFDF7", 0.4, 0.7), r)
    for i in range(min(4, int(p.get("habitants", 0)))):
        E.p_char({"id": f"{pid}_hab{i}", "at": [(-1.25, 1.25, -0.45, 0.45)[i], (-0.55, -0.55, -1.15, -1.15)[i], 0.38], "scale": 0.5,
                  "rot": (12, -12, 6, -6)[i], "shirt": cols[(i * 3 + 2) % 8], "skin": peaux[i], "hair_color": "#6B4423",
                  "hair": ("long", "court", "chignon", "casquette")[i], "faces": [p.get("humeur", "content")]}, parent=r)


def o_thermostat(p, E):
    """Thermostat géant sur son mur : cadran bleu (froid) → rouge (chaud), aiguille, température en énorme.
    « temp » : 19, 24… (le cadran va de 14 à 26)."""
    pid, r = E.root(p, "thermostat")
    temp = float(p.get("temp", 19))
    z = 2.45
    chaud = temp >= 20.5
    E.box(pid + "_mur", (3.7, 0.3, 4.5), (0, 0.32, 2.25), E.mat("#F3E4C8" if chaud else "#CFE3F5", 0.7), r, bevel=0.06)
    E.box(pid + "_plinthe", (3.76, 0.4, 0.4), (0, 0.3, 0.2), E.mat("#FFFDF7", 0.6), r)
    E.box(pid + "_boite", (3.3, 0.4, 3.5), (0, 0, z), E.mat("#FFFDF7", 0.35), r, bevel=0.28)
    E.cyl(pid + "_cad", 1.42, 0.1, (0, -0.22, z + 0.12), E.mat("#111827", 0.35), r, rot=(90, 0, 0), seg=64)
    n = 25
    for i in range(n):                              # la couronne graduée, bleue puis orange puis rouge
        k = i / (n - 1)
        a = _rad(-130 + 260 * k)
        froid = 14 + 12 * k <= temp + 0.01
        c = "#38A3FF" if k < 0.45 else ("#FFB02E" if k < 0.62 else "#FF3B30")
        b = E.box(f"{pid}_g{i}", (0.1, 0.06, 0.3), (1.18 * math.sin(a), -0.3, z + 0.12 + 1.18 * math.cos(a)),
                  E.mat(c if froid else "#3B4252", 0.4, 2.2 if froid else 0.0), r)
        b.rotation_euler = (0, a, 0)
    a = _rad(-130 + 260 * (min(26, max(14, temp)) - 14) / 12)      # le repère blanc, sur la couronne
    b = E.box(pid + "_ai", (0.17, 0.12, 0.52), (1.16 * math.sin(a), -0.36, z + 0.12 + 1.16 * math.cos(a)), E.mat("#FFFDF7", 0.3, 1.4), r,
              bevel=0.03)
    b.rotation_euler = (0, a, 0)
    t = f"{temp:g}".replace(".", ",") + "°"
    E.text(pid + "_t", t, 1.02 if len(t) <= 3 else 0.7, (0.06, -0.3, z + 0.1), E.mat("#FF5A3C" if chaud else "#8CD0FF", 0.3, 2.4), r)
    for s_, x in (("-", -0.55), ("+", 0.55)):       # les deux boutons de la discorde
        E.cyl(f"{pid}_b{x}", 0.24, 0.16, (x, -0.24, z - 1.42), E.mat("#38A3FF" if s_ == "-" else "#FF3B30", 0.35), r, rot=(90, 0, 0), seg=32)
        E.text(f"{pid}_s{x}", s_, 0.42, (x, -0.34, z - 1.43), E.mat("#FFFDF7", 0.4, 0.8), r)


def _jeu(E, pid, r, L=3.7, texte="", jardin=False):
    """Plateau de jeu de société (dessin original), à plat dans le plan XY de « r », bas vers -Y : parcours de cases de couleur,
    maisons, pions, dés, liasses ; « jardin » : les maisons sont remplacées par des choux et une pancarte verte."""
    cols = ("#EF233C", "#F2B134", "#2ECC71", "#1649FF", "#F78FB3", "#FF7A1A", "#8E44AD", "#38C6D9")
    E.box(pid + "_pl", (L, L, 0.14), (0, 0, 0), E.mat("#7A4A26", 0.5), r, bevel=0.03)
    E.box(pid + "_ta", (L * 0.96, L * 0.96, 0.15), (0, 0, 0.01), E.mat("#CFEBD9", 0.6), r)
    m, c = 7, L * 0.96 / 7
    k = 0
    for i in range(m):
        for j in range(m):
            if i not in (0, m - 1) and j not in (0, m - 1):
                continue
            coin = i in (0, m - 1) and j in (0, m - 1)
            x, y = (i - (m - 1) / 2) * c, (j - (m - 1) / 2) * c
            E.box(f"{pid}_c{i}{j}", (c * 0.92, c * 0.92, 0.17), (x, y, 0.012), E.mat("#FFFDF7", 0.5), r, bevel=0.01)
            E.box(f"{pid}_k{i}{j}", (c * (0.72 if coin else 0.8), c * (0.72 if coin else 0.42), 0.18), (x, y, 0.016),
                  E.mat("#111827" if coin else cols[k % 8], 0.4), r, bevel=0.01)
            k += 1
    E.box(pid + "_ce", (L * 0.56, L * 0.2, 0.18), (0, 0.02 * L, 0.012), E.mat("#2E8B57" if jardin else "#C8102E", 0.4), r, bevel=0.03)
    t = str(texte or "Partage").upper()[:14]
    E.text(pid + "_tx", t, _tient(t, L * 0.13, L * 0.5), (0, 0.02 * L - 0.012 * L, 0.115), E.mat("#FFFDF7", 0.4, 0.9), r, rot=(0, 0, 0))
    u = L / 3.7
    for i, (x, y) in enumerate(((-0.75, 0.85), (-0.2, 0.95), (0.4, 0.85), (0.95, 0.95), (-0.95, -0.55), (0.95, -0.6))):
        if jardin:                                  # le jardin partagé : rangs de choux
            E.sphere(f"{pid}_ch{i}", 0.21 * u, (x * u, y * u, 0.2 * u), E.mat("#6BBF59", 0.6), r, scale=(1, 1, 0.75))
            E.sphere(f"{pid}_ci{i}", 0.12 * u, (x * u, y * u, 0.33 * u), E.mat("#B7E48B", 0.6), r)
        else:
            s_ = (0.34 if i in (1, 3) else 0.26) * u
            cm = E.mat("#EF233C" if i in (1, 3) else "#2E9E57", 0.4)
            E.box(f"{pid}_ma{i}", (s_, s_ * 1.2, s_), (x * u, y * u, 0.08 + s_ / 2), cm, r, bevel=0.01)
            E.prism(f"{pid}_to{i}", s_ * 1.3, s_ * 0.6, s_ * 1.3, (x * u, y * u, 0.08 + s_), cm, r)
    for i, (x, y, c_) in enumerate(((-1.5, -1.52, "#1649FF"), (-0.95, -1.5, "#EF233C"), (0.55, -1.52, "#F2B134"))):      # les pions
        E.cyl(f"{pid}_pb{i}", 0.17 * u, 0.5 * u, (x * u, y * u, 0.33 * u), E.mat(c_, 0.3), r, r2=0.07 * u)
        E.sphere(f"{pid}_pt{i}", 0.15 * u, (x * u, y * u, 0.66 * u), E.mat(c_, 0.3), r)
    for i, (x, y, a) in enumerate(((0.12, -0.75, 24), (0.5, -0.95, -18))):       # les dés
        d = E.box(f"{pid}_de{i}", (0.3 * u,) * 3, (x * u, y * u, 0.23 * u), E.mat("#FFFDF7", 0.3), r, rot=(0, 0, a), bevel=0.05 * u)
        for q, (dx, dy) in enumerate(((-0.07, -0.07), (0.07, 0.07), (0, 0))[:3 if i else 1] if i else ((0, 0),)):
            E.sphere(f"{pid}_dp{i}{q}", 0.032 * u, (dx * u, dy * u, 0.15 * u), E.mat("#111827", 0.4), d)


def o_jeu(p, E):
    """Jeu de société géant, plateau incliné vers nous, et ses liasses de billets. « texte » (≤ 14 signes) au centre ;
    « jardin » : les immeubles deviennent un jardin partagé."""
    pid, r = E.root(p, "jeu")
    g = E.empty(pid + "_g", (0, 0.25, 1.75), 0, r)
    g.rotation_euler = (_rad(52), 0, 0)
    _jeu(E, pid, g, 3.9, p.get("texte", ""), bool(p.get("jardin")))
    E.box(pid + "_cale", (2.6, 0.9, 1.5), (0, 1.0, 0.75), E.mat("#7A4A26", 0.6), r, bevel=0.04)
    for i, (x, c) in enumerate(((-1.35, "#8CD0FF"), (0.0, "#F9C74F"), (1.35, "#F78FB3"))):
        for j in range(4):
            E.box(f"{pid}_li{i}{j}", (0.85, 0.46, 0.06), (x + 0.03 * (j % 2), -1.75 - 0.02 * j, 0.09 + 0.07 * j), E.mat(c, 0.6), r,
                  rot=(0, 0, (4, -5, 3, -2)[j]))
            E.cyl(f"{pid}_lr{i}{j}", 0.13, 0.065, (x + 0.03 * (j % 2), -1.75 - 0.02 * j, 0.092 + 0.07 * j), E.mat("#FFFDF7", 0.6), r, seg=20)


def o_papier_toilette(p, E):
    """Rouleau de papier toilette géant. Sans rien : il se déroule jusqu'à nous, « lignes » (≤ 3, ≤ 12 signes) imprimées dessus.
    « ecrin » : posé sur un coussin rouge, sous cloche, comme un bijou, avec son prix (« prix », ≤ 9 signes)."""
    pid, r = E.root(p, "papier_toilette")
    pap, carton = E.mat("#FFFDF7", 0.75), E.mat("#B98A5A", 0.8)
    if p.get("ecrin"):
        E.cyl(pid + "_socle", 1.35, 1.2, (0, 0, 0.6), E.mat("#1B1B2A", 0.3), r, seg=56, r2=1.2)
        E.torus(pid + "_filet", 1.22, 0.06, (0, 0, 1.2), E.mat("#D4AF37", 0.25, metal=0.9), r, seg=56, ring=8)
        E.box(pid + "_cous", (1.7, 1.5, 0.36), (0, 0, 1.4), E.mat("#B3122B", 0.6), r, bevel=0.16)
        g = E.empty(pid + "_g", (0, 0, 2.22), 24, r)          # couché, le trou en carton vers nous : on le reconnaît d'un coup d'œil
        E.cyl(pid + "_rl", 0.66, 0.95, (0, 0, 0), pap, g, rot=(90, 0, 0), seg=56)
        for k_ in range(3):
            E.torus(f"{pid}_sp{k_}", 0.34 + 0.11 * k_, 0.012, (0, -0.48, 0), E.mat("#C9CED6", 0.8), g, rot=(90, 0, 0), seg=48, ring=6)
        E.cyl(pid + "_ct", 0.27, 1.0, (0, 0, 0), carton, g, rot=(90, 0, 0), seg=32)
        E.cyl(pid + "_tr", 0.21, 1.03, (0, 0, 0), E.mat("#3A2618", 0.9), g, rot=(90, 0, 0), seg=32)
        E.box(pid + "_f", (0.04, 0.93, 0.62), (0.655, 0, -0.3), pap, g)
        E.cyl(pid + "_cl", 1.02, 1.7, (0, 0, 2.1), E.mat("#CFEFFF", 0.05, alpha=0.14), r, seg=56)
        E.sphere(pid + "_cd", 1.02, (0, 0, 2.95), E.mat("#CFEFFF", 0.05, alpha=0.14), r, scale=(1, 1, 0.45))
        E.sphere(pid + "_cb", 0.12, (0, 0, 3.5), E.mat("#D4AF37", 0.25, metal=0.9), r)
        E.point_light(pid + "_lu", 90, (0, -1.6, 3.4), color="#FFF1C9", radius=0.3, parent=r, shadow=False)
        t = str(p.get("prix", "249 €")).upper()[:9]
        E.box(pid + "_et", (1.7, 0.08, 0.66), (0, -1.36, 0.68), E.mat("#D4AF37", 0.3, metal=0.7), r, bevel=0.04, rot=(-8, 0, 0))
        E.text(pid + "_ep", t, _tient(t, 0.48, 1.5), (0, -1.43, 0.68), E.mat("#111827", 0.5), r, rot=(82, 0, 0))
        return
    r.rotation_euler = (0, 0, r.rotation_euler[2] + _rad(-20))      # de biais : on voit le bout du rouleau et son carton
    z, R, L = 3.35, 0.9, 2.5
    for x in (-1.62, 1.62):
        E.cyl(f"{pid}_pi{x}", 0.09, z + 0.1, (x, 0.35, z / 2), E.mat("#9AA3AF", 0.3, metal=0.8), r)
        E.sphere(f"{pid}_bo{x}", 0.17, (x, 0.35, z + 0.1), E.mat("#9AA3AF", 0.3, metal=0.8), r)
    E.cyl(pid + "_axe", 0.08, 3.3, (0, 0.35, z), E.mat("#9AA3AF", 0.3, metal=0.8), r, rot=(0, 90, 0))
    E.cyl(pid + "_rl", R, L, (0, 0.35, z), pap, r, rot=(0, 90, 0), seg=64)
    E.cyl(pid + "_ct", 0.36, L + 0.05, (0, 0.35, z), carton, r, rot=(0, 90, 0), seg=32)
    E.cyl(pid + "_tr", 0.29, L + 0.08, (0, 0.35, z), E.mat("#3A2618", 0.9), r, rot=(0, 90, 0), seg=32)
    yf = 0.35 - R
    E.box(pid + "_f", (L, 0.05, z), (0, yf, z / 2 + 0.02), pap, r)                   # la feuille qui pend devant
    for k in range(6):                                                            # puis traîne par terre vers la caméra
        E.box(f"{pid}_v{k}", (L, 0.5, 0.05), (0, yf - 0.24 - k * 0.46, 0.15 + 0.04 * math.sin(k * 1.4)), pap, r)
    for k in range(3):                                                            # les prédécoupes
        for j in range(16):
            E.box(f"{pid}_d{k}{j}", (0.08, 0.02, 0.025), (-1.15 + j * 0.153, yf - 0.03, 0.42 + k * 1.12), E.mat("#C9CED6", 0.8), r)
    for k, ln in enumerate([str(x).upper()[:12] for x in (p.get("lignes") or [])][:3]):
        E.text(f"{pid}_l{k}", ln, _tient(ln, 0.44, 2.2), (0, yf - 0.04, 2.0 - k * 0.52), E.mat("#C8102E" if k == 0 else "#111827", 0.6), r)


# --------------------------------------------------------------------------- feuilletons (28/12)

def _couche(E, nom, x0, x1, prof, z0, z1, mat, parent, biais=0.5):
    """Une couche de la part vue de face : rectangle en façade, qui se resserre vers le fond (part de gâteau)."""
    import bmesh
    bm = bmesh.new()
    pts = [(x0, 0.0), (x1, 0.0), (x1 - 0.1, prof), (x0 + min(biais, (x1 - x0) * 0.5), prof)]
    bas = [bm.verts.new((x, y, z0)) for x, y in pts]
    haut = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(bas[::-1])
    bm.faces.new(haut)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bas[i], bas[j], haut[j], haut[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return E._finish(nom, bm, mat, (0, 0, 0), (0, 0, 0), parent, False)


def _miettes(E, pid, r, n, x, y, z, seed=3, k=1.0):
    rnd = random.Random(seed)
    for i in range(n):
        s_ = rnd.uniform(0.05, 0.13) * k
        E.box(f"{pid}_mi{i}", (s_, s_ * rnd.uniform(0.7, 1.3), s_ * 0.8), (rnd.uniform(*x), rnd.uniform(*y), z + s_ * 0.4),
              E.mat(rnd.choice(["#E8B04A", "#F6D58A", "#FFF4E0", "#EF6F8C"]), 0.6), r, rot=(0, 0, rnd.uniform(0, 90)))


def _part(E, pid, r, taille, z, k=1.0):
    """La part : trois étages de génoise, deux de crème, glaçage rose, une fraise. « taille » 1 → 0,1 : elle raccourcit
    par la pointe (les « petits bouts »)."""
    g = E.empty(pid + "_g", (0, 0, z), 0, r)
    g.scale = (k, k, k)
    L = max(0.32, 3.0 * taille)
    x1 = 1.5
    x0 = x1 - L
    gen, creme, rose = E.mat("#F2C14E", 0.6), E.mat("#FFF8EC", 0.45), E.mat("#F2688F", 0.35)
    for i, (a, b, m) in enumerate(((0.0, 0.45, gen), (0.45, 0.62, creme), (0.62, 1.05, gen), (1.05, 1.22, creme), (1.22, 1.65, gen),
                                   (1.65, 1.86, rose))):
        _couche(E, f"{pid}_c{i}", x0, x1, 1.5, a, b, m, g, biais=0.9)
    for i in range(max(1, int(L / 0.36))):              # le glaçage qui coule en façade
        x = x1 - 0.2 - i * 0.36
        if x - 0.1 > x0:
            E.box(f"{pid}_co{i}", (0.22, 0.09, (0.3, 0.52, 0.38, 0.6)[i % 4]), (x, -0.03, 1.68 - (0.3, 0.52, 0.38, 0.6)[i % 4] / 2 + 0.08), rose, g, bevel=0.04)
    for i in range(3):                                  # la crème fouettée sur le bord
        E.sphere(f"{pid}_ch{i}", 0.3 - 0.07 * i, (x1 - 0.42, 0.5, 1.95 + i * 0.17), creme, g, scale=(1, 1, 0.75))
    if taille >= 0.3:                                   # la fraise : la dernière à partir
        fx, fy, fz = x1 - 0.46, 0.4, 2.62
        E.sphere(pid + "_fr", 0.4, (fx, fy, fz), E.mat("#E4152B", 0.22), g, scale=(1, 1, 1.12))
        for i in range(9):                              # les graines, en façade
            a, b = _rad(-60 + 30 * (i % 5) + (15 if i > 4 else 0)), (0.12 if i > 4 else -0.08)
            E.sphere(f"{pid}_gr{i}", 0.03, (fx + 0.39 * math.sin(a), fy - 0.39 * math.cos(a), fz + b), E.mat("#FFD98A", 0.5), g)
        for i in range(6):
            a = 2 * math.pi * i / 6
            E.box(f"{pid}_fe{i}", (0.3, 0.13, 0.05), (fx + 0.17 * math.cos(a), fy + 0.17 * math.sin(a), fz + 0.42), E.mat("#2E9E4F", 0.5), g,
                  rot=(0, 16, math.degrees(a)))
        E.cyl(pid + "_qu", 0.04, 0.2, (fx, fy, fz + 0.52), E.mat("#2E9E4F", 0.5), g)
    return g


def o_part(p, E):
    """La dernière part de gâteau, sur son assiette. « taille » (1 = entière, 0 = il ne reste que des miettes) ; « cloche » : sous
    verre avec un cadenas ; « piste » : les miettes s'éloignent sur la route ; « trio » : trois assiettes côte à côte
    [["Dimanche", 1], ["Lundi", 0.7], ["Jeudi", 0.4]] ; « texte » : l'étiquette du socle (≤ 14 signes)."""
    pid, r = E.root(p, "part")
    blanc, bord = E.mat("#FFFDF7", 0.25), E.mat("#1649FF", 0.35)

    def assiette(nom, x, z, R):
        E.cyl(nom + "_as", R, 0.12, (x, 0.45, z), blanc, r, seg=64, r2=R * 1.06)
        E.torus(nom + "_ab", R * 1.02, 0.06, (x, 0.45, z + 0.07), bord, r, ring=8, seg=64)

    if p.get("trio"):                                   # la preuve : elle rétrécissait
        for i, (nom, tl) in enumerate(p["trio"][:3]):
            x = (i - 1) * 1.72
            E.cyl(f"{pid}_so{i}", 0.62, 1.2, (x, 0.45, 0.6), E.mat("#22306B", 0.45), r, seg=48)
            assiette(f"{pid}{i}", x, 1.26, 0.8)
            g = _part(E, f"{pid}_p{i}", r, float(tl), 1.34, 0.42)
            g.location.x = x - 0.02
            g.location.y = 0.1
            E.box(f"{pid}_et{i}", (1.5, 0.1, 0.42), (x, -0.22, 0.86), E.mat("#EF233C", 0.4), r, bevel=0.04)
            t = str(nom).upper()[:9]
            E.text(f"{pid}_tx{i}", t, _tient(t, 0.3, 1.32), (x, -0.29, 0.86), E.mat("#FFFDF7", 0.4, 1.2), r)
        return
    E.cyl(pid + "_so", 1.25, 0.95, (0, 0.45, 0.48), E.mat("#22306B", 0.45), r, seg=64)
    E.torus(pid + "_sb", 1.25, 0.07, (0, 0.45, 0.95), E.mat("#F2B134", 0.3, metal=0.6), r, ring=8, seg=64)
    assiette(pid, 0, 1.03, 2.0)
    taille = float(p.get("taille", 1.0))
    if taille > 0.05:
        g = _part(E, pid + "_p", r, taille, 1.12, 0.86)
        g.location.y = -0.05
    if taille < 0.95:
        _miettes(E, pid, r, 16 if taille > 0.05 else 34, (-1.45, 1.0 if taille <= 0.05 else 1.45 - 2.6 * taille), (-0.6, 0.7), 1.12)
    if p.get("texte"):
        t = str(p["texte"]).upper()[:14]
        E.box(pid + "_et", (2.1, 0.1, 0.5), (0, -0.86, 0.5), E.mat("#EF233C", 0.4), r, bevel=0.05)
        E.text(pid + "_tx", t, _tient(t, 0.36, 1.9), (0, -0.93, 0.5), E.mat("#FFFDF7", 0.4, 1.2), r)
    if p.get("cloche"):
        verre = E.mat("#CFEBFF", 0.05, alpha=0.2)
        E.cyl(pid + "_cl", 1.75, 2.2, (0, 0.45, 2.24), verre, r, seg=64)
        E.sphere(pid + "_cd", 1.75, (0, 0.45, 3.34), verre, r, scale=(1, 1, 0.5))
        for i, x in enumerate((-1.2, -1.0)):            # deux reflets, pour qu'on voie le verre
            E.box(f"{pid}_rf{i}", (0.1 - 0.04 * i, 0.02, 1.5 - 0.5 * i), (x, -0.86, 2.5), E.mat("#FFFFFF", 0.2, 1.6, alpha=0.6), r)
        E.torus(pid + "_c1", 1.75, 0.07, (0, 0.45, 1.14), E.mat("#C9A227", 0.3, metal=0.9), r, ring=8, seg=64)
        E.sphere(pid + "_bo", 0.2, (0, 0.45, 4.32), E.mat("#C9A227", 0.3, metal=0.9), r)
        E.box(pid + "_ca", (0.5, 0.22, 0.42), (0, -1.36, 1.02), E.mat("#F2B134", 0.3, metal=0.7), r, bevel=0.05)      # le cadenas
        E.torus(pid + "_an", 0.17, 0.045, (0, -1.36, 1.26), E.mat("#9AA3AF", 0.25, metal=0.9), r, rot=(90, 0, 0), ring=8, seg=24)
    if p.get("piste"):                                  # les miettes quittent l'assiette et filent vers le fond
        rnd = random.Random(8)
        for i in range(46):
            k = i / 45
            x = 1.9 + 0.55 * math.sin(k * 3.6) - 1.5 * k + rnd.uniform(-0.2, 0.2)
            y = -1.9 + k * 13.0
            s_ = rnd.uniform(0.16, 0.3)
            E.box(f"{pid}_pi{i}", (s_, s_, s_ * 0.7), (x, y, 0.14), E.mat(rnd.choice(["#FFC24B", "#FFE3A0", "#FF7FA0"]), 0.5, 0.25), r,
                  rot=(0, 0, rnd.uniform(0, 90)))


def o_fourchette(p, E):
    """Fourchette géante debout, un bout de gâteau encore planté dessus (« sale »)."""
    pid, r = E.root(p, "fourchette")
    acier = E.mat("#EEF2F7", 0.28, metal=0.35)
    E.cyl(pid + "_so", 1.0, 0.5, (0, 0.2, 0.25), E.mat("#22306B", 0.45), r, seg=48)
    E.torus(pid + "_sb", 1.0, 0.06, (0, 0.2, 0.5), E.mat("#F2B134", 0.3, metal=0.6), r, ring=8, seg=48)
    E.box(pid + "_ma", (0.46, 0.16, 1.2), (0, 0.2, 1.0), acier, r, bevel=0.07)
    E.box(pid + "_co", (0.24, 0.14, 0.7), (0, 0.2, 1.85), acier, r, bevel=0.05)
    E.box(pid + "_pa", (1.36, 0.16, 0.5), (0, 0.2, 2.35), acier, r, bevel=0.09)
    for i in range(4):
        E.box(f"{pid}_de{i}", (0.17, 0.14, 1.75), (-0.595 + i * 0.397, 0.2, 3.4), acier, r, bevel=0.05)
    if p.get("sale", True):
        for i, (a, b, c) in enumerate(((0.0, 0.26, "#F2C14E"), (0.26, 0.36, "#FFF8EC"), (0.36, 0.62, "#F2C14E"), (0.62, 0.78, "#F2688F"))):
            E.box(f"{pid}_g{i}", (0.95 - 0.05 * i, 0.62, b - a), (0.1, 0.0, 2.72 + (a + b) / 2), E.mat(c, 0.5), r, bevel=0.03)
        _miettes(E, pid, r, 12, (-0.8, 0.8), (-0.6, -0.1), 0.5, seed=5)


def _une_telecommande(E, pid, g, dos=False, piles=True, noir="#1B1E27"):
    """Télécommande debout (1,3 × 3,6), boutons vers -Y ; « dos » : le compartiment à piles, ouvert."""
    E.box(pid + "_co", (1.36, 0.42, 3.7), (0, 0, 0), E.mat(noir, 0.3), g, bevel=0.16)
    if dos:
        E.box(pid + "_tr", (0.98, 0.1, 1.75), (0, -0.2, -0.35), E.mat("#565D6B", 0.6), g, bevel=0.03)
        for i, x in enumerate((-0.24, 0.24)):
            E.cyl(f"{pid}_lo{i}", 0.21, 1.6, (x, -0.17, -0.35), E.mat("#0A0C11", 0.9), g, seg=24)
            if piles:
                E.cyl(f"{pid}_pi{i}", 0.2, 1.4, (x, -0.26, -0.35), E.mat("#F2B134", 0.3, metal=0.4), g, seg=24)
            for j in range(4):                          # les ressorts, tout seuls
                E.torus(f"{pid}_re{i}{j}", 0.13, 0.025, (x, -0.3, -1.05 + j * 0.09), E.mat("#E6EAF0", 0.2, metal=0.9), g, ring=6, seg=20)
            E.text(f"{pid}_pm{i}", "+" if i else "-", 0.34, (x, -0.29, 0.68), E.mat("#FFFDF7", 0.4, 1.6), g)
        E.box(pid + "_cap", (0.98, 0.1, 1.75), (1.35, -0.25, -1.0), E.mat(noir, 0.3), g, rot=(0, 24, 0), bevel=0.04)     # le capot, à côté
        return
    E.cyl(pid + "_on", 0.2, 0.12, (-0.36, -0.22, 1.42), E.mat("#FF2D2D", 0.3, 2.4), g, rot=(90, 0, 0), seg=32)
    E.box(pid + "_led", (0.2, 0.06, 0.1), (0.38, -0.22, 1.5), E.mat("#FF3B30", 0.3, 4.0), g)
    for i in range(12):
        x, z = (i % 3 - 1) * 0.38, 0.9 - (i // 3) * 0.36
        E.box(f"{pid}_b{i}", (0.29, 0.12, 0.24), (x, -0.22, z), E.mat("#F4F1E8" if i != 9 and i != 11 else "#8B93A3", 0.4), g, bevel=0.05)
        if i < 9 or i == 10:
            E.text(f"{pid}_n{i}", str(i + 1) if i < 9 else "0", 0.19, (x, -0.29, z), E.mat("#111827", 0.5), g)
    for i, c in enumerate(("#EF233C", "#2ECC71", "#F2B134", "#1649FF")):
        E.box(f"{pid}_cl{i}", (0.22, 0.12, 0.13), (-0.42 + i * 0.28, -0.22, -0.62), E.mat(c, 0.35, 0.6), g, bevel=0.03)
    E.torus(pid + "_ro", 0.36, 0.1, (0, -0.2, -1.2), E.mat("#3A4152", 0.35), g, rot=(90, 0, 0), ring=10, seg=40)
    E.cyl(pid + "_ok", 0.17, 0.12, (0, -0.22, -1.2), E.mat("#F4F1E8", 0.4), g, rot=(90, 0, 0), seg=32)


def o_telecommande(p, E):
    """Télécommande géante. « dos » : retournée, compartiment à piles ouvert (« piles » : False = il est vide) ;
    « tas » : le tiroir aux onze télécommandes dont personne ne sait à quoi elles servent."""
    pid, r = E.root(p, "telecommande")
    if p.get("tas"):
        rnd = random.Random(4)
        E.box(pid + "_ti", (4.3, 2.3, 0.2), (0, 0.3, 0.3), E.mat("#8B5A2B", 0.55), r)
        for (sx, sy, x, y) in ((4.3, 0.18, 0, -0.85), (4.3, 0.18, 0, 1.45), (0.18, 2.3, -2.15, 0.3), (0.18, 2.3, 2.15, 0.3)):
            E.box(f"{pid}_t{x}{y}", (sx, sy, 1.0), (x, y, 0.62), E.mat("#A8703A", 0.5), r, bevel=0.03)
        E.sphere(pid + "_po", 0.16, (0, -1.0, 0.66), E.mat("#C9A227", 0.25, metal=0.9), r)
        cols = ("#1B1E27", "#8B93A3", "#F4F1E8", "#2B3A55", "#5B6068")
        for i in range(int(p["tas"])):
            g = E.empty(f"{pid}_g{i}", (-1.75 + 3.5 * (i + 0.5) / int(p["tas"]), 0.75 - 0.55 * (i % 3), 1.35 + 0.28 * (i % 2)), 0, r)
            g.rotation_euler = (_rad(rnd.uniform(-10, 6)), _rad(rnd.uniform(-26, 26)), _rad(rnd.uniform(-14, 14)))
            s_ = rnd.uniform(0.42, 0.56)
            g.scale = (s_, s_, s_)
            _une_telecommande(E, f"{pid}_{i}", g, noir=cols[i % 5])
        return
    g = E.empty(pid + "_g", (0, 0, 2.25), 0, r)
    g.rotation_euler = (_rad(-9), 0, _rad(float(p.get("angle", 0))))
    _une_telecommande(E, pid, g, dos=bool(p.get("dos")), piles=p.get("piles", True))
    E.cyl(pid + "_so", 1.1, 0.4, (0, 0.2, 0.2), E.mat("#F2B134", 0.4), r, seg=48)


def o_tele(p, E):
    """Grosse télé sur son meuble : l'écran est creux (un personnage peut parler dedans) ; « texte » (≤ 16 signes, 2 lignes) ;
    « fond » ; « chaine » : le numéro, en haut à droite."""
    pid, r = E.root(p, "tele")
    W, H, z = 4.4, 3.1, 2.75
    noir = E.mat("#15171E", 0.25)
    E.box(pid + "_me", (4.9, 1.5, 0.95), (0, 0.5, 0.48), E.mat("#8B5A2B", 0.5), r, bevel=0.05)
    for x in (-1.2, 1.2):
        E.box(f"{pid}_ti{x}", (2.1, 0.06, 0.62), (x, -0.27, 0.5), E.mat("#A8703A", 0.5), r, bevel=0.03)
        E.sphere(f"{pid}_bt{x}", 0.09, (x, -0.34, 0.5), E.mat("#C9A227", 0.25, metal=0.9), r)
    E.box(pid + "_fo", (W, 0.1, H), (0, 1.1, z), E.mat(p.get("fond", "#1649FF"), 0.35, 1.3), r)
    for n_, sz, lo in (("h", (W + 0.4, 1.3, 0.2), (0, 0.5, z + H / 2 + 0.1)), ("b", (W + 0.4, 1.3, 0.26), (0, 0.5, z - H / 2 - 0.1)),
                       ("g", (0.2, 1.3, H), (-W / 2 - 0.1, 0.5, z)), ("d", (0.2, 1.3, H), (W / 2 + 0.1, 0.5, z))):
        E.box(f"{pid}_c{n_}", sz, lo, noir, r, bevel=0.05)
    E.box(pid + "_led", (0.14, 0.05, 0.08), (W / 2 - 0.2, -0.17, z - H / 2 - 0.1), E.mat("#2ECC71", 0.3, 5.0), r)
    if p.get("texte"):
        mots = str(p["texte"]).upper()[:32].split()
        lignes = [" ".join(mots)]
        if len(lignes[0]) > 9 and len(mots) > 1:
            c = min(range(1, len(mots)), key=lambda i: max(len(" ".join(mots[:i])), len(" ".join(mots[i:]))))
            lignes = [" ".join(mots[:c]), " ".join(mots[c:])]
        t = min(_tient(ln, 1.1, W - 0.5) for ln in lignes)
        for i, ln in enumerate(lignes):
            E.text(f"{pid}_x{i}", ln, t, (0, 0.98, z + (len(lignes) - 1) * 0.6 * t - i * 1.2 * t), E.mat("#FFFDF7", 0.3, 2.6), r)
    if p.get("chaine"):
        E.box(pid + "_cf", (0.86, 0.06, 0.56), (W / 2 - 0.6, 0.2, z + H / 2 - 0.45), E.mat("#111827", 0.4), r, bevel=0.05)
        E.text(pid + "_ct", str(p["chaine"])[:3], 0.44, (W / 2 - 0.6, 0.15, z + H / 2 - 0.45), E.mat("#7CFF6B", 0.3, 3.5), r)
    E.point_light(pid + "_lum", 260, (0, -1.2, z), color="#9CC4FF", radius=0.9, parent=r, shadow=False)


def o_canape(p, E):
    """Le canapé du salon (trois places). « fouille » : les coussins sont soulevés, on y trouve des pièces et une chips ;
    « telecommande » : elle est restée sur le coussin du milieu."""
    pid, r = E.root(p, "canape")
    tissu, coussin, bois = E.mat("#1F8A8C", 0.75), E.mat("#2AA6A6", 0.75), E.mat("#6B4423", 0.5)
    E.box(pid + "_as", (4.5, 1.35, 0.5), (0, 0.0, 0.4), tissu, r, bevel=0.06)
    E.box(pid + "_do", (4.5, 0.42, 1.75), (0, 0.68, 1.15), tissu, r, bevel=0.1)
    for x in (-2.45, 2.45):
        E.box(f"{pid}_br{x}", (0.5, 1.6, 1.25), (x, 0.05, 0.68), tissu, r, bevel=0.12)
    for x in (-2.4, 2.4):
        E.cyl(f"{pid}_pi{x}", 0.09, 0.2, (x, -0.6, 0.1), bois, r)
    fouille = p.get("fouille")
    for i, x in enumerate((-1.46, 0.0, 1.46)):
        leve = fouille and i == 1
        E.box(f"{pid}_co{i}", (1.42, 1.2, 0.22), (x, 0.42 if leve else -0.06, 1.35 if leve else 0.74), coussin, r, bevel=0.07,
              rot=(74 if leve else 0, 0, 0))
    if fouille:
        for i, (x, y) in enumerate(((-0.52, -0.4), (0.5, -0.42), (0.34, -0.12), (-0.42, -0.08), (0.02, -0.5))):
            E.cyl(f"{pid}_eu{i}", 0.13, 0.04, (x, y, 0.68), E.mat("#D9A441", 0.2, metal=0.9), r, seg=24)
        E.cyl(pid + "_cp", 0.27, 0.05, (0.1, -0.3, 0.72), E.mat("#F6C445", 0.5), r, rot=(12, 8, 0), seg=20)
    E.cyl(pid + "_ta", 2.5, 0.05, (0, -2.0, 0.17), E.mat("#F2B134", 0.9), r, seg=64)                 # le tapis et la table basse
    E.cyl(pid + "_tb", 1.95, 0.052, (0, -2.0, 0.18), E.mat("#E4572E", 0.9), r, seg=64)
    E.box(pid + "_bt", (2.5, 1.05, 0.13), (0, -2.25, 0.72), E.mat("#A8703A", 0.45), r, bevel=0.04)
    for x in (-1.1, 1.1):
        for y in (-2.65, -1.85):
            E.box(f"{pid}_bp{x}{y}", (0.12, 0.12, 0.62), (x, y, 0.38), bois, r)
    E.cyl(pid + "_bo", 0.3, 0.26, (-0.62, -2.2, 0.92), E.mat("#1649FF", 0.3), r, r2=0.42, seg=32)
    rnd = random.Random(2)
    for i in range(11):                                 # les chips
        E.cyl(f"{pid}_cs{i}", 0.13, 0.03, (-0.62 + rnd.uniform(-0.26, 0.26), -2.2 + rnd.uniform(-0.22, 0.22), 1.06 + rnd.uniform(0, 0.12)),
              E.mat("#F6C445", 0.5), r, rot=(rnd.uniform(-40, 40), rnd.uniform(-40, 40), 0), seg=14)
    for i, (x, c) in enumerate(((0.15, "#8E1B32"), (0.55, "#F2B134"), (0.95, "#8E1B32"))):
        E.cyl(f"{pid}_ve{i}", 0.12, 0.34, (x, -2.3 + 0.12 * (i % 2), 0.96), E.mat(c, 0.1), r, r2=0.16, seg=24)
    if p.get("telecommande"):
        g = E.empty(pid + "_tg", (0, -0.25, 0.92), 0, r)
        g.rotation_euler = (_rad(-62), 0, _rad(12))
        g.scale = (0.3, 0.3, 0.3)
        _une_telecommande(E, pid + "_t", g)


def o_porte(p, E):
    """Une porte entrouverte dans un mur : noir dehors, un rai de lumière qui sort, les miettes s'arrêtent là."""
    pid, r = E.root(p, "porte")
    mur, bois = E.mat("#C9B49A", 0.75), E.mat("#A33A2A", 0.45)
    E.box(pid + "_mg", (1.5, 0.3, 5.0), (-1.85, 0.6, 2.5), mur, r, bevel=0.03)
    E.box(pid + "_md", (1.5, 0.3, 5.0), (1.85, 0.6, 2.5), mur, r, bevel=0.03)
    E.box(pid + "_mh", (2.3, 0.3, 1.1), (0, 0.6, 4.45), mur, r)
    E.box(pid + "_lu", (2.2, 0.06, 3.9), (0, 1.6, 1.95), E.mat("#FFC45A", 0.4, 5.0), r)              # la lumière, derrière
    for x in (-1.12, 1.12):
        E.box(f"{pid}_ca{x}", (0.16, 0.42, 3.95), (x, 0.55, 1.97), E.mat("#FFF4E0", 0.5), r, bevel=0.03)
    E.box(pid + "_ch", (2.4, 0.42, 0.16), (0, 0.55, 3.95), E.mat("#FFF4E0", 0.5), r, bevel=0.03)
    g = E.empty(pid + "_go", (-1.04, 0.5, 0), 0, r)
    g.rotation_euler = (0, 0, _rad(-float(p.get("angle", 32))))
    E.box(pid + "_po", (2.06, 0.14, 3.8), (1.03, 0, 1.93), bois, g, bevel=0.03)
    for i, z in enumerate((1.05, 2.8)):
        E.box(f"{pid}_pa{i}", (1.45, 0.06, 1.3), (1.03, -0.08, z), E.mat("#8A2E20", 0.5), g, bevel=0.05)
    E.sphere(pid + "_pn", 0.13, (1.85, -0.16, 1.9), E.mat("#E6B93C", 0.2, metal=0.9), g)
    if p.get("texte"):                                  # une porte avec un nom (« TOILETTES »), et le verrou : rouge = occupé
        t = str(p["texte"]).upper()[:10]
        E.box(pid + "_tb", (1.7, 0.05, 0.46), (1.03, -0.12, 3.1), E.mat("#FFFDF7", 0.4), g, bevel=0.03)
        E.text(pid + "_tx", t, _tient(t, 0.34, 1.5), (1.03, -0.17, 3.1), E.mat("#1B2A4A", 0.5), g)
        E.box(pid + "_ve", (0.36, 0.06, 0.2), (1.8, -0.1, 2.25), E.mat("#2ECC71" if p.get("libre") else "#EF233C", 0.3, 3.0), g, bevel=0.03) if p.get("verrou", True) else None
        if p.get("rai"):                                # la nuit, la lumière qui passe par la porte et s'étale par terre
            E.box(pid + "_ra", (0.75, 4.6, 0.012), (0.95, -1.9, 0.2), E.mat("#FFC45A", 0.6, 2.2, alpha=0.55), r, rot=(0, 0, 8))
            E.point_light(pid + "_lr", 60, (1.25, -0.4, 1.7), color="#FFC45A", radius=0.3, parent=r, shadow=False)
        E.point_light(pid + "_l", 85, (0, -3.0, 3.0), color="#FFE9C4", radius=0.5, parent=r, shadow=False)
        return
    E.box(pid + "_nu", (0.62, 0.05, 0.42), (1.6, 0.42, 2.9), E.mat("#1649FF", 0.4), r, bevel=0.03)
    E.text(pid + "_nt", "47", 0.3, (1.6, 0.38, 2.9), E.mat("#FFFDF7", 0.4, 1.0), r)
    E.point_light(pid + "_l", 90, (0.5, 0.1, 1.8), color="#FFC45A", radius=0.5, parent=r, shadow=False)
    rnd = random.Random(6)
    for i in range(34):
        k = i / 33
        s_ = rnd.uniform(0.12, 0.24)
        E.box(f"{pid}_mi{i}", (s_, s_, s_ * 0.7), (0.55 - 0.9 * k + rnd.uniform(-0.2, 0.2), 0.2 - 3.4 * k, 0.14),
              E.mat(rnd.choice(["#FFC24B", "#FFE3A0", "#FF7FA0"]), 0.5, 0.25), r, rot=(0, 0, rnd.uniform(0, 90)))


def o_endive(p, E):
    """Une endive, seule dans une grande assiette. La tristesse, version légume."""
    pid, r = E.root(p, "endive")
    E.cyl(pid + "_so", 1.25, 1.0, (0, 0.3, 0.5), E.mat("#6B4423", 0.55), r, seg=48)
    E.cyl(pid + "_as", 1.9, 0.12, (0, 0.3, 1.06), E.mat("#FFFDF7", 0.25), r, seg=64, r2=2.0)
    E.torus(pid + "_ab", 1.94, 0.06, (0, 0.3, 1.13), E.mat("#1649FF", 0.35), r, ring=8, seg=64)
    g = E.empty(pid + "_g", (0, 0.25, 1.62), 0, r)
    g.rotation_euler = (0, _rad(72), _rad(-8))
    blanc, creme, vert = E.mat("#F7F6E4", 0.35), E.mat("#EEF0C0", 0.35), E.mat("#C9D64A", 0.4)
    E.sphere(pid + "_c", 0.52, (0, 0, 0), blanc, g, scale=(1, 1, 2.35))
    for i in range(6):
        a = 2 * math.pi * i / 6
        E.sphere(f"{pid}_f{i}", 0.34, (0.24 * math.cos(a), 0.24 * math.sin(a), 0.22), creme if i % 2 else blanc, g, scale=(1, 1, 3.0))
        E.sphere(f"{pid}_p{i}", 0.17, (0.17 * math.cos(a), 0.17 * math.sin(a), 1.12), vert, g, scale=(1, 1, 1.7))
    E.cyl(pid + "_ta", 0.3, 0.26, (0, 0, -1.2), E.mat("#E3D6A8", 0.6), g)
    E.point_light(pid + "_l", 120, (0, -1.6, 3.4), color="#FFE3B8", radius=0.4, parent=r)


# --------------------------------------------------------------------------- l'ascenseur (feuilleton du 29/12)
def _un_chou(E, pid, r, R, loc, k=0, fin=True):
    """Un chou de Bruxelles : des feuilles serrées autour du cœur, avec leur nervure claire ; « fin » : le dessin complet (gros plan)."""
    verts = ("#86B843", "#A0CB58", "#93C24D")
    g = E.empty(pid, loc, 0, r)
    g.rotation_euler = (_rad((k * 31) % 36 - 18), _rad((k * 53) % 36 - 18), _rad((k * 47) % 360))
    E.sphere(pid + "_b", R * 0.9, (0, 0, 0.05 * R), E.mat("#C9E08A", 0.6), g)
    n = 5 if fin else 4
    for i in range(n):
        a = 2 * math.pi * i / n
        f = E.empty(f"{pid}_g{i}", (0, 0, (-0.1 if i % 2 else 0.05) * R), 0, g)
        f.rotation_euler = (_rad(24), 0, a)             # chaque feuille est penchée et recouvre la suivante
        E.sphere(f"{pid}_f{i}", R, (0, -0.33 * R, 0), E.mat(verts[(k + i) % 3], 0.6), f, scale=(0.74, 0.72, 0.9))
        if fin:                                         # les nervures : une grande, deux petites
            clair = E.mat("#E6F2C0", 0.6)
            E.sphere(f"{pid}_v{i}", R, (0, -1.0 * R, -0.1 * R), clair, f, scale=(0.055, 0.07, 0.56))
            for s in (-1, 1):
                E.sphere(f"{pid}_w{i}{s}", R, (s * 0.17 * R, -0.985 * R, 0.08 * R), clair, f, scale=(0.03, 0.05, 0.26), rot=(0, s * 38, 0))
    E.cyl(pid + "_t", R * 0.32, R * 0.3, (0, 0, -R * 0.95), E.mat("#E8EBC0", 0.6), g, seg=16)


def _boite_choux(E, pid, r, ouvert=False, etiquette=None, fin=True):
    """La boîte en plastique de Mamie, pleine de choux de Bruxelles (3,4 × 2,1 × 1,5) : on voit au travers."""
    W, D, H = 3.4, 2.1, 1.5
    verre, bleu = E.mat("#CFE9FF", 0.35, alpha=0.07), E.mat("#FF6A3D", 0.35)
    E.box(pid + "_fo", (W, D, 0.08), (0, 0, 0.04), E.mat("#DCEBF5", 0.3), r)
    for n_, sz, lo in (("a", (W, 0.05, H), (0, -D / 2, H / 2)), ("b", (W, 0.05, H), (0, D / 2, H / 2)),
                       ("c", (0.05, D, H), (-W / 2, 0, H / 2)), ("d", (0.05, D, H), (W / 2, 0, H / 2))):
        E.box(f"{pid}_p{n_}", sz, lo, verre, r)
    k = 0
    for z, ys in ((0.42, (-0.62, 0.05, 0.7)), (0.98, (-0.5, 0.35))):
        for j, y in enumerate(ys):
            for x in (-1.24, -0.42, 0.42, 1.24) if j % 2 == 0 else (-0.85, 0.0, 0.85):
                _un_chou(E, f"{pid}_ch{k}", r, 0.38, (x, y, z + 0.05 * (k % 3)), k, fin and j == 0)
                k += 1
    c = E.empty(pid + "_cv", (0, D / 2, H + 0.06), 0, r)
    if ouvert:
        c.rotation_euler = (_rad(62), 0, 0)
    E.box(pid + "_cc", (W + 0.22, D + 0.22, 0.2), (0, -D / 2, 0.04), bleu, c, bevel=0.07)
    E.box(pid + "_cd", (W - 0.5, D - 0.5, 0.08), (0, -D / 2, 0.17), E.mat("#FF8A5C", 0.35), c, bevel=0.03)
    for x in (-W / 2 - 0.13, W / 2 + 0.13):
        E.box(f"{pid}_cl{x}", (0.1, 0.8, 0.42), (x, 0, H - 0.08), bleu, r, bevel=0.03)
    if etiquette:
        lignes = [str(x).upper() for x in (etiquette if isinstance(etiquette, list) else [etiquette])][:2]
        h = 0.42 * len(lignes) + 0.22
        E.box(pid + "_et", (2.7, 0.03, h), (0, -D / 2 - 0.05, 0.62), E.mat("#FFFDF7", 0.6, 0.35), r, bevel=0.02)
        for i, ln in enumerate(lignes):
            E.text(f"{pid}_ex{i}", ln, _tient(ln, 0.4, 2.45), (0, -D / 2 - 0.08, 0.62 + (len(lignes) - 1) * 0.21 - i * 0.42),
                   E.mat("#1B2A4A", 0.5), r)


def _nuage(E, pid, r, n, larg, prof, bas, haut, graine=1):
    """L'odeur : des volutes vertes, translucides, qui montent et redescendent."""
    rnd = random.Random(graine)
    m = E.mat("#8FD14F", 0.9, 0.25, alpha=0.17)
    for i in range(n):
        s = rnd.uniform(0.35, 0.8)
        o = E.sphere(f"{pid}_n{i}", s, (rnd.uniform(-larg, larg), rnd.uniform(-prof, prof), rnd.uniform(bas, haut)), m, r,
                     scale=(1.25, 0.8, 0.8))
        _flotte(E, o, amp=rnd.uniform(0.15, 0.4), periode_f=rnd.choice((50, 64, 80)))


def tenir(E, quoi, pid, r):
    """Ce qu'un personnage porte à deux mains, devant lui (bras tendus) : la boîte suit tous ses mouvements."""
    if quoi == "boite":
        g = E.empty(pid + "_porte", (0, -0.93, 1.42), 0, r)
        g.scale = (0.33, 0.33, 0.33)
        _boite_choux(E, pid + "_bx", g, fin=False)
        return g
    if quoi == "balai":                                 # tenu droit, la brosse vers le plafond (événement « tape »)
        return _balai(E, pid + "_porte", r, (0.84, -0.9, 0.0))
    return None


def _balai(E, pid, parent, loc, poils="#F2B134"):
    """Un balai tête en l'air : c'est lui qui tape au plafond (feuilleton du 31/12)."""
    g = E.empty(pid, loc, 0, parent)
    E.cyl(pid + "_ma", 0.05, 2.85, (0, 0, 1.98), E.mat("#C98A4B", 0.5), g, seg=16)
    E.cyl(pid + "_vi", 0.085, 0.26, (0, 0, 3.36), E.mat("#EF233C", 0.35), g, seg=16)
    E.box(pid + "_mo", (0.86, 0.24, 0.17), (0, 0, 3.52), E.mat("#EF233C", 0.35), g, bevel=0.05)
    for i in range(7):
        E.box(f"{pid}_po{i}", (0.1, 0.2, 0.28), (-0.36 + 0.12 * i, 0, 3.72), E.mat(poils, 0.8), g)
    return g


def o_boite(p, E):
    """La boîte de choux de Bruxelles, en géant ; « ouvert » (le couvercle se lève, ça sort) ; « etiquette » (1 ou 2 lignes ≤ 16)."""
    pid, r = E.root(p, "boite")
    E.cyl(pid + "_so", 1.5, 1.0, (0, 0.2, 0.5), E.mat("#1B2A4A", 0.4), r, seg=48)
    E.cyl(pid + "_sp", 2.15, 0.12, (0, 0.2, 1.05), E.mat("#FFFDF7", 0.3), r, seg=64)
    E.torus(pid + "_sb", 2.13, 0.06, (0, 0.2, 1.1), E.mat("#F2B134", 0.35), r, ring=8, seg=64)
    g = E.empty(pid + "_g", (0, 0.2, 1.12), 0, r)
    _boite_choux(E, pid + "_x", g, bool(p.get("ouvert")), p.get("etiquette"))
    if p.get("ouvert"):
        _nuage(E, pid + "_nu", r, 13, 1.7, 0.8, 2.9, 5.0, 4)
    E.point_light(pid + "_l", 170, (0, -2.0, 4.2), color="#FFF3D6", radius=0.5, parent=r, shadow=False)


def o_chou(p, E):
    """Un chou de Bruxelles géant ; « drapeau » : planté d'un petit drapeau européen ; « jardin » : le potager, avec sa pancarte
    (« texte » ≤ 16 signes)."""
    pid, r = E.root(p, "chou")
    if p.get("jardin"):
        E.box(pid + "_te", (6.4, 4.4, 0.4), (0, 1.2, 0.2), E.mat("#6B4423", 0.95), r, bevel=0.1)
        for j, y in enumerate((-0.3, 1.0, 2.3)):
            E.box(f"{pid}_bu{j}", (6.0, 0.7, 0.3), (0, y, 0.46), E.mat("#7E5230", 0.95), r, bevel=0.12)
            for i in range(5):
                _un_chou(E, f"{pid}_c{j}{i}", r, 0.5, (-2.5 + 1.25 * i + 0.2 * (j % 2), y, 0.98), i + 5 * j)
        for x in (-1.35, 1.35):
            E.box(f"{pid}_pq{x}", (0.18, 0.18, 3.1), (x, 2.0, 1.9), E.mat("#8B5A2B", 0.7), r)
        E.box(pid + "_pa", (4.0, 0.16, 1.15), (0, 1.9, 3.3), E.mat("#F4E3C1", 0.6), r, bevel=0.05)
        t = str(p.get("texte") or "JARDIN DE MAMIE").upper()[:16]
        E.text(pid + "_pt", t, _tient(t, 0.52, 3.6), (0, 1.79, 3.3), E.mat("#2B1D14", 0.5), r)
        return
    E.cyl(pid + "_so", 1.25, 1.0, (0, 0.3, 0.5), E.mat("#1B2A4A", 0.4), r, seg=48)
    E.cyl(pid + "_as", 1.9, 0.12, (0, 0.3, 1.06), E.mat("#FFFDF7", 0.25), r, seg=64, r2=2.0)
    E.torus(pid + "_ab", 1.94, 0.06, (0, 0.3, 1.13), E.mat("#F2B134", 0.35), r, ring=8, seg=64)
    _un_chou(E, pid + "_c", r, 1.05, (0, 0.3, 2.15), 1)
    if p.get("drapeau"):
        E.cyl(pid + "_dm", 0.045, 2.0, (0.1, 0.25, 4.0), E.mat("#E6C79C", 0.6), r)
        E.box(pid + "_dd", (1.75, 0.05, 1.12), (1.0, 0.25, 4.4), E.mat("#1E3FAE", 0.5, 0.2), r)
        for i in range(12):
            a = 2 * math.pi * i / 12
            E.sphere(f"{pid}_de{i}", 0.055, (1.0 + 0.36 * math.cos(a), 0.2, 4.4 + 0.36 * math.sin(a)), E.mat("#FFD100", 0.4, 1.5), r)


def _afficheur(E, pid, r, txt, x, y, z, L=1.5):
    E.box(pid + "_af", (L, 0.12, 0.72), (x, y, z), E.mat("#10131B", 0.3), r, bevel=0.05)
    E.text(pid + "_at", str(txt)[:5], _tient(str(txt)[:5], 0.56, L - 0.25), (x, y - 0.08, z), E.mat("#FF8A1F", 0.3, 4.5), r)


def o_cabine(p, E):
    """L'intérieur de l'ascenseur. « z » : hauteur du plancher ; au-dessus de 1, on voit la gaine, les câbles et les deux étages
    (coincé entre les deux) ; « prof » : profondeur ; « texte » : l'étage affiché ; « nuage » 0 à 3 : l'odeur."""
    pid, r = E.root(p, "cabine")
    z0, P, W, H = float(p.get("z", 0.0)), float(p.get("prof", 3.4)), float(p.get("larg", 5.5)), 4.5
    acier, clair, noir = E.mat("#AEB9C6", 0.34, metal=0.35), E.mat("#C9D3DE", 0.34, metal=0.35), E.mat("#2B303A", 0.5)
    yb = P / 2
    for i in range(3):                                  # le fond : trois panneaux d'inox
        E.box(f"{pid}_f{i}", (W / 3 - 0.05, 0.12, H), ((i - 1) * W / 3, yb, z0 + H / 2), clair if i == 1 else acier, r, bevel=0.03)
    for s in (-1, 1):
        E.box(f"{pid}_c{s}", (0.14, P, H), (s * W / 2, 0, z0 + H / 2), acier, r)
        E.cyl(f"{pid}_mc{s}", 0.07, P - 0.4, (s * (W / 2 - 0.2), 0, z0 + 1.45), E.mat("#E8EDF3", 0.2, metal=0.8), r, rot=(90, 0, 0))
        E.box(f"{pid}_j{s}", (0.34, 0.3, H + 0.3), (s * (W / 2 + 0.1), -yb, z0 + H / 2), E.mat("#7C8794", 0.4, metal=0.3), r, bevel=0.03)
    E.cyl(pid + "_mf", 0.07, W - 0.4, (0, yb - 0.22, z0 + 1.45), E.mat("#E8EDF3", 0.2, metal=0.8), r, rot=(0, 90, 0))
    E.box(pid + "_so", (W, P, 0.24), (0, 0, z0 - 0.12), noir, r)
    for i in range(6):
        for j in range(4):
            if (i + j) % 2 == 0:
                E.box(f"{pid}_d{i}{j}", (W / 6, P / 4, 0.02), ((i - 2.5) * W / 6, (j - 1.5) * P / 4, z0 + 0.01), E.mat("#5B6472", 0.5), r)
    E.box(pid + "_pl", (W + 0.2, P, 0.24), (0, 0, z0 + H + 0.12), E.mat("#8D97A4", 0.5), r)
    for x in (-1.3, 1.3):
        E.box(f"{pid}_lu{x}", (1.7, P - 1.0, 0.05), (x, 0, z0 + H - 0.03), E.mat("#FFF7E0", 0.4, 5.0), r)
    _afficheur(E, pid, r, p.get("texte") or "1,5", 0, yb - 0.14, z0 + H - 0.62)
    E.box(pid + "_pb", (0.62, 0.08, 1.7), (W / 2 - 0.55, yb - 0.12, z0 + 2.2), E.mat("#E8EDF3", 0.25, metal=0.7), r, bevel=0.04)
    for i in range(5):
        E.cyl(f"{pid}_b{i}", 0.12, 0.08, (W / 2 - 0.55, yb - 0.18, z0 + 1.62 + i * 0.29), E.mat("#FF8A1F" if i == 2 else "#FFFDF7", 0.3, 3.0 if i == 2 else 0.4),
              r, rot=(90, 0, 0), seg=24)
    E.point_light(pid + "_l", 330, (0, -0.9, z0 + H - 0.6), color="#FFF1D0", radius=0.8, parent=r, shadow=False)
    if z0 <= 1:                                         # vu de l'intérieur : le sol continue jusqu'à la caméra, le plafond aussi
        E.box(pid + "_sv", (W + 6, 12, 0.2), (0, -yb - 6.0, z0 - 0.12), E.mat("#4A5261", 0.6), r)
        E.box(pid + "_lv", (W + 6, 0.3, 7.0), (0, -yb + 0.1, z0 + H + 3.6), E.mat("#5B6472", 0.6), r)
        for s in (-1, 1):
            E.box(f"{pid}_lv{s}", (5.0, 0.3, H + 1), (s * (W / 2 + 2.6), -yb + 0.1, z0 + H / 2), E.mat("#5B6472", 0.6), r)
    if z0 > 1:                                          # la gaine : on est coincé entre le premier et le deuxième
        beton, dalle = E.mat("#59616E", 0.9), E.mat("#D9DEE5", 0.7)
        E.box(pid + "_ga", (13, 0.3, 16), (0, yb + 0.5, 7.0), beton, r)
        for i in range(8):
            for j in range(3):
                E.box(f"{pid}_br{i}{j}", (3.9, 0.06, 0.05), ((j - 1) * 4.2 + (1.0 if i % 2 else -1.0), yb + 0.33, 0.8 + i * 1.7), E.mat("#454C58", 0.9), r)
        for s in (-1, 1):
            E.box(f"{pid}_ra{s}", (0.22, 0.22, 16), (s * (W / 2 + 0.55), 0.1, 7.0), E.mat("#F2B134", 0.4), r)
        E.box(pid + "_sv", (14, 14, 0.14), (0, -5.0, 0.07), E.mat("#3B4250", 0.8), r)
        E.box(pid + "_mb", (9.0, 1.0, z0 - 1.7), (0, -0.3, (z0 - 1.7) / 2), E.mat("#B9C2CE", 0.7), r)
        for x in (-0.35, 0.0, 0.35):
            E.cyl(f"{pid}_ca{x}", 0.06, 9.0, (x, 0.1, z0 + H + 4.7), E.mat("#1F2430", 0.4, metal=0.5), r)
        E.box(pid + "_tr", (1.7, 1.0, 0.5), (0, 0.1, z0 + H + 0.48), E.mat("#F2B134", 0.4), r, bevel=0.05)
        for z, t in ((z0 - 1.25, "ÉTAGE 1"), (z0 + H + 1.75, "ÉTAGE 2")):
            E.box(f"{pid}_et{t[-1]}", (9.0, 1.2, 0.95), (0, -0.3, z), dalle, r, bevel=0.04)
            E.text(f"{pid}_ex{t[-1]}", t, 0.62, (0, -0.94, z), E.mat("#1B2A4A", 0.5), r)
        E.point_light(pid + "_l2", 420, (0, -4.5, z0 + 2.0), color="#BFD4FF", radius=1.5, parent=r, shadow=False)
    n = int(p.get("nuage", 0))
    if n:
        _nuage(E, pid + "_nu", r, 7 * n, W / 2 - 0.7, P / 2 - 0.4, z0 + 0.7, z0 + 1.6 + 0.8 * n, 3 + n)


def o_ascenseur(p, E):
    """L'ascenseur vu du couloir. « texte » : l'étage affiché ; « ouvert » 0 à 1 ; « panne » : la feuille scotchée ;
    « nuage » : ça sort quand les portes s'ouvrent."""
    pid, r = E.root(p, "ascenseur")
    mur, inox = E.mat("#D8C7A8", 0.8), E.mat("#C3CDD8", 0.3, metal=0.4)
    for s in (-1, 1):
        E.box(f"{pid}_m{s}", (5.2, 0.4, 11.0), (s * 4.25, 0.6, 5.5), mur, r)
        E.box(f"{pid}_pl{s}", (5.0, 0.1, 0.4), (s * 4.35, 0.38, 0.32), E.mat("#8B5A2B", 0.6), r)
        E.box(f"{pid}_ca{s}", (0.24, 0.6, 4.25), (s * 1.72, 0.5, 2.12), E.mat("#8893A1", 0.3, metal=0.4), r, bevel=0.04)
    E.box(pid + "_mh", (3.4, 0.4, 6.8), (0, 0.6, 7.6), mur, r)
    E.box(pid + "_mo", (14, 12, 0.14), (0, -5.6, 0.07), E.mat("#8E1B32", 0.95), r)
    E.box(pid + "_mp", (3.0, 12, 0.02), (0, -5.6, 0.15), E.mat("#A8324A", 0.95), r)
    E.box(pid + "_cb", (3.68, 0.6, 0.24), (0, 0.5, 4.33), E.mat("#8893A1", 0.3, metal=0.4), r, bevel=0.04)
    _afficheur(E, pid, r, p.get("texte") or "1,5", 0, 0.34, 4.98, 1.7)
    ouv = max(0.0, min(1.0, float(p.get("ouvert", 0))))
    for s in (-1, 1):
        x = s * (0.82 + 1.5 * ouv)
        E.box(f"{pid}_p{s}", (1.6, 0.14, 4.1), (x, 0.92 if ouv else 0.55, 2.08), inox, r, bevel=0.02)
        for i in range(3):
            E.box(f"{pid}_pr{s}{i}", (0.05, 0.03, 3.7), (x + (i - 1) * 0.42, 0.84 if ouv else 0.47, 2.08), E.mat("#97A3B1", 0.35, metal=0.3), r)
    if ouv:                                             # dedans : la cabine éclairée
        E.box(pid + "_in", (3.6, 0.1, 4.6), (0, 3.6, 2.2), E.mat("#9FB0C2", 0.5), r)
        E.box(pid + "_ip", (3.6, 3.0, 0.1), (0, 2.2, 4.3), E.mat("#FFF7E0", 0.5, 1.5), r)
        E.box(pid + "_is", (3.5, 2.9, 0.16), (0, 2.2, 0.08), E.mat("#2B303A", 0.5), r)
        for s in (-1, 1):
            E.box(f"{pid}_is{s}", (0.1, 2.4, 4.2), (s * 1.72, 2.2, 2.1), E.mat("#8896A6", 0.5), r)
        E.point_light(pid + "_li", 70, (0, 1.6, 3.8), color="#FFF1D0", radius=0.6, parent=r, shadow=False)
    E.box(pid + "_ap", (0.5, 0.08, 1.0), (2.5, 0.36, 2.3), E.mat("#E8EDF3", 0.25, metal=0.7), r, bevel=0.05)
    for i, z in enumerate((2.52, 2.1)):
        E.cyl(f"{pid}_ab{i}", 0.14, 0.1, (2.5, 0.3, z), E.mat("#FF8A1F", 0.3, 3.0 if i else 0.6), r, rot=(90, 0, 0), seg=24)
    if p.get("panne"):
        g = E.empty(pid + "_fe", (0, 0.42, 2.75), 0, r)
        g.rotation_euler = (0, _rad(-6), 0)
        E.box(pid + "_fp", (2.3, 0.03, 1.35), (0, 0, 0), E.mat("#FFFDF7", 0.7, 0.3), g)
        E.text(pid + "_f1", "EN PANNE", 0.36, (0, -0.03, 0.22), E.mat("#EF233C", 0.5), g)
        E.text(pid + "_f2", str(p["panne"]).upper()[:18] if isinstance(p["panne"], str) else "COURAGE", 0.2, (0, -0.03, -0.32), E.mat("#1B2A4A", 0.5), g,
               max_width=2.1)
        for x in (-1.0, 1.0):
            E.box(f"{pid}_sc{x}", (0.5, 0.02, 0.18), (x, -0.03, 0.62), E.mat("#F6E7A8", 0.5), g, rot=(0, 35 * x, 0))
    if p.get("nuage"):
        for i, (x, z) in enumerate(((-1.5, 3.7), (-0.5, 4.2), (0.7, 3.9), (1.6, 3.3), (-2.0, 2.6), (2.1, 2.2), (0.1, 0.5), (-1.3, 0.6), (1.4, 0.7))):
            _flotte(E, E.sphere(f"{pid}_nu{i}", 0.5 + 0.06 * (i % 3), (x, -0.2 - 0.1 * (i % 3), z), E.mat("#8FD14F", 0.9, 0.25, alpha=0.2), r,
                                scale=(1.3, 0.8, 0.8)), amp=0.3, periode_f=(50, 64, 80)[i % 3])
    E.point_light(pid + "_l", 190, (0, -2.6, 4.6), color="#FFF3D6", radius=0.6, parent=r, shadow=False)


def o_boutons(p, E):
    """La plaque de l'ascenseur : les étages, l'alarme et le haut-parleur de l'interphone ; « allume » : l'étage éclairé."""
    pid, r = E.root(p, "boutons")
    E.box(pid + "_pl", (3.0, 0.3, 4.9), (0, 0.4, 2.65), E.mat("#C3CDD8", 0.28, metal=0.5), r, bevel=0.12)
    for x in (-1.3, 1.3):
        for z in (0.4, 4.9):
            E.cyl(f"{pid}_v{x}{z}", 0.09, 0.06, (x, 0.24, z), E.mat("#7C8794", 0.3, metal=0.7), r, rot=(90, 0, 0), seg=16)
    for j in range(4):                                  # le haut-parleur
        for i in range(9):
            E.cyl(f"{pid}_h{j}{i}", 0.055, 0.04, (-0.8 + i * 0.2, 0.24, 4.6 - j * 0.2), E.mat("#20242E", 0.6), r, rot=(90, 0, 0), seg=10)
    al = str(p.get("allume", "2"))
    for i, t in enumerate(("3", "4", "1", "2", "-1", "0")):
        x, z = -0.62 + 1.24 * (i % 2), 3.35 - 0.78 * (i // 2)
        on = t == al
        E.cyl(f"{pid}_b{i}", 0.33, 0.16, (x, 0.2, z), E.mat("#FF8A1F" if on else "#FFFDF7", 0.3, 3.2 if on else 0.3), r, rot=(90, 0, 0), seg=36)
        E.text(f"{pid}_t{i}", t, 0.34, (x, 0.1, z), E.mat("#FFFDF7" if on else "#1B2A4A", 0.4, 1.5 if on else 0.0), r)
    E.cyl(pid + "_al", 0.4, 0.2, (0, 0.18, 0.95), E.mat("#EF233C", 0.3, 1.8), r, rot=(90, 0, 0), seg=36)
    E.sphere(pid + "_c1", 0.17, (0, 0.05, 1.0), E.mat("#FFD100", 0.3, 1.0), r, scale=(1, 0.5, 1.1))
    E.box(pid + "_c2", (0.42, 0.08, 0.07), (0, 0.04, 0.85), E.mat("#FFD100", 0.3, 1.0), r, bevel=0.02)
    E.point_light(pid + "_l", 130, (0, -2.2, 3.8), color="#FFF3D6", radius=0.5, parent=r, shadow=False)


# ------------------------------------------------------------------ le restaurant (feuilleton du 30/12, « Qui a commandé le homard ? »)
def _vichy(E, pid, r, w, h, loc, plat=True, pas=0.28):
    """Une nappe à carreaux rouges et blancs, posée à plat (plat) ou qui pend face à la caméra."""
    x0, y0, z0 = loc
    e = 0.012
    blanc, rose, rouge = E.mat("#FFFDF7", 0.8), E.mat("#F2938C", 0.8), E.mat("#D7263D", 0.8)

    def dalle(nom, a, b, u, v, m, k):
        if plat:
            E.box(nom, (a, b, e), (x0 + u, y0 + v, z0 + k * 0.004), m, r)
        else:
            E.box(nom, (a, e, b), (x0 + u, y0 - k * 0.004, z0 + v), m, r)
    dalle(pid + "_f", w, h, 0, 0, blanc, 0)
    us = [(-w / 2 + pas * (i + 0.5)) for i in range(int(w / pas)) if i % 2 == 0]
    vs = [(-h / 2 + pas * (i + 0.5)) for i in range(int(h / pas)) if i % 2 == 0]
    for i, u in enumerate(us):
        dalle(f"{pid}_u{i}", pas, h, u, 0, rose, 1)
    for j, v in enumerate(vs):
        dalle(f"{pid}_v{j}", w, pas, 0, v, rose, 2)
        for i, u in enumerate(us):
            dalle(f"{pid}_c{i}_{j}", pas, pas, u, v, rouge, 3)


def _pince(E, pid, r, loc, k=1.0, rot=(0, 0, 0), sens=1):
    """Une pince de homard (dressée vers le haut) : le poignet, la paume et deux doigts qui ne se touchent pas."""
    rouge, clair = E.mat("#E0301E", 0.25), E.mat("#FF7A55", 0.3)
    g = E.empty(pid, loc, 0, r)
    g.scale = (k, k, k)
    g.rotation_euler = tuple(_rad(a) for a in rot)
    E.cyl(pid + "_po", 0.12, 0.34, (0, 0, 0.12), rouge, g, r2=0.17)
    E.sphere(pid + "_pa", 0.36, (0, 0, 0.55), rouge, g, scale=(0.95, 0.6, 1.12))
    E.sphere(pid + "_d1", 0.2, (-sens * 0.17, 0, 1.08), rouge, g, scale=(0.95, 0.75, 2.1), rot=(0, sens * 10, 0))
    E.sphere(pid + "_d2", 0.15, (sens * 0.25, 0, 0.98), rouge, g, scale=(0.9, 0.75, 2.1), rot=(0, sens * 20, 0))
    for i in range(4):
        E.sphere(f"{pid}_t{i}", 0.045, (-sens * 0.01 + sens * 0.02 * i, -0.02, 0.86 + 0.14 * i), clair, g)
    return g


def _homard(E, pid, r, loc, k=1.0, rot=(0, 0, 0)):
    """Le homard du menu, entier, cuit : la queue en bas, les pinces en l'air."""
    rouge, fonce = E.mat("#E0301E", 0.25), E.mat("#B81F14", 0.3)
    g = E.empty(pid, loc, 0, r)
    g.scale = (k, k, k)
    g.rotation_euler = tuple(_rad(a) for a in rot)
    E.sphere(pid + "_ca", 0.52, (0, 0, 1.75), rouge, g, scale=(0.92, 0.66, 1.4))
    E.sphere(pid + "_cr", 0.12, (0, -0.28, 1.75), fonce, g, scale=(0.3, 0.7, 4.4))
    for i in range(6):                                  # les anneaux de la queue
        E.sphere(f"{pid}_an{i}", 0.44 - 0.035 * i, (0, 0, 1.12 - 0.2 * i), rouge if i % 2 else fonce, g, scale=(1, 0.66, 0.5))
    for i, a in enumerate((-52, -26, 0, 26, 52)):       # l'éventail
        E.sphere(f"{pid}_ev{i}", 0.2, (0.3 * math.sin(_rad(a)), -0.02 * (i % 2), -0.02 - 0.2 * math.cos(_rad(a))), rouge, g,
                 scale=(0.75, 0.35, 1.5), rot=(0, a, 0))
    for s in (-1, 1):
        E.cyl(f"{pid}_b1{s}", 0.13, 0.75, (s * 0.62, 0, 2.2), rouge, g, rot=(0, s * 52, 0), r2=0.11)
        E.cyl(f"{pid}_b2{s}", 0.12, 0.5, (s * 0.93, 0, 2.58), rouge, g, rot=(0, s * 8, 0), r2=0.12)
        _pince(E, f"{pid}_pi{s}", g, (s * 0.96, 0, 2.75), 1.0, (0, -s * 8, 0), -s)
        E.cyl(f"{pid}_an_{s}", 0.025, 1.7, (s * 0.36, -0.12, 3.1), fonce, g, rot=(0, s * 15, 0), r2=0.012)
        E.sphere(f"{pid}_o{s}", 0.07, (s * 0.17, -0.2, 2.4), E.mat("#111111", 0.15), g)
        for i in range(4):
            E.cyl(f"{pid}_p{s}{i}", 0.045, 0.75, (s * 0.72, 0.02, 1.98 - 0.22 * i), rouge, g, rot=(0, s * (68 + 12 * i), 0), r2=0.03)
    return g


def _feuilles(E, pid, r, R, n, z, graine=3, k=1.0):
    """De la salade : des feuilles claires, froissées, en couronne, et quelques tomates."""
    rnd = random.Random(graine)
    verts, clair = [E.mat(c, 0.75) for c in ("#8FCB4A", "#B4DE74", "#74B53A")], E.mat("#E4F3BE", 0.7)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.2, 0.2)
        d = R * rnd.uniform(0.4, 0.95)
        t = k * rnd.uniform(0.42, 0.56)
        f = E.empty(f"{pid}_g{i}", (d * math.cos(a), d * math.sin(a), z + rnd.uniform(0.0, 0.22) * k), 0, r)
        f.rotation_euler = (_rad(rnd.uniform(28, 68)), 0, a + _rad(90 + rnd.uniform(-35, 35)))       # la feuille se dresse, tournée vers dehors
        E.sphere(f"{pid}_fe{i}", t, (0, 0, 0), verts[i % 3], f, scale=(0.82, 1, 0.13))
        E.sphere(f"{pid}_ff{i}", t * 0.62, (t * 0.4, t * 0.45, 0.02 * k), verts[(i + 1) % 3], f, scale=(0.9, 0.9, 0.2))
        E.sphere(f"{pid}_fg{i}", t * 0.62, (-t * 0.4, t * 0.5, -0.02 * k), verts[(i + 1) % 3], f, scale=(0.9, 0.9, 0.2))
        E.box(f"{pid}_fn{i}", (0.05 * k, t * 1.5, t * 0.3), (0, -0.05 * k, 0), clair, f, bevel=0.01)
    for i in range(max(2, n // 6)):
        a = 2 * math.pi * i / max(2, n // 6) + 0.6
        E.sphere(f"{pid}_to{i}", 0.16 * k, (0.8 * R * math.cos(a), 0.8 * R * math.sin(a), z + 0.36 * k), E.mat("#F2B134", 0.25), r)


def _chaise(E, pid, r, x, y, rot, k=1.0):
    g = E.empty(pid, (x, y, 0), rot, r)
    g.scale = (k, k, k)
    bois = E.mat("#5A3A22", 0.5)
    E.box(pid + "_as", (1.06, 0.95, 0.12), (0, 0.05, 0.7), bois, g, bevel=0.04)
    for sx in (-0.45, 0.45):
        for sy in (-0.34, 0.46):
            E.box(f"{pid}_p{sx}{sy}", (0.1, 0.1, 0.68), (sx, sy, 0.34), bois, g)
        E.box(f"{pid}_m{sx}", (0.1, 0.1, 1.3), (sx, 0.5, 1.35), bois, g)
    E.box(pid + "_do", (1.0, 0.08, 0.5), (0, 0.5, 1.75), bois, g, bevel=0.03)


def o_tablee(p, E):
    """La table du restaurant, vue par le bout : nappe à carreaux, assiettes ; « places » [[x, y, rot, plat], …] ; plat = menu, pastis
    ou salade (la salade du comptable a une pince qui dépasse : c'est l'indice)."""
    pid, r = E.root(p, "tablee")
    L, y0, y1, h = 2.5, -1.05, 3.75, 1.36
    E.box(pid + "_pl", (L, y1 - y0, 0.1), (0, (y0 + y1) / 2, h - 0.06), E.mat("#7A4A26", 0.5), r)
    _vichy(E, pid + "_na", r, L + 0.06, y1 - y0 + 0.06, (0, (y0 + y1) / 2, h))
    _vichy(E, pid + "_nd", r, L + 0.06, 0.56, (0, y0 - 0.04, h - 0.28), plat=False)
    for sx in (-1, 1):
        E.box(f"{pid}_nc{sx}", (0.02, y1 - y0, 0.4), (sx * (L / 2 + 0.03), (y0 + y1) / 2, h - 0.2), E.mat("#F2938C", 0.8), r)
        for y in (y0 + 0.3, y1 - 0.3):
            E.box(f"{pid}_pi{sx}{y}", (0.16, 0.16, h - 0.1), (sx * (L / 2 - 0.2), y, (h - 0.1) / 2), E.mat("#5A3A22", 0.5), r)
    blanc, z = E.mat("#FFFDF7", 0.2), h + 0.03
    for i, (x, y, rot, plat) in enumerate(p.get("places") or []):
        _chaise(E, f"{pid}_ch{i}", r, x, y + 0.02, rot)
        bout = y > 3.9
        px, py = (x, y1 - 0.42) if bout else (math.copysign(0.8, x), y - 0.32)
        a = E.empty(f"{pid}_a{i}", (px, py, z), 0, r)
        if plat == "salade":
            E.cyl(f"{pid}_bol{i}", 0.34, 0.24, (0, 0, 0.12), blanc, a, r2=0.47)
            _feuilles(E, f"{pid}_sa{i}", a, 0.4, 11, 0.27, 5, 0.52)
            _pince(E, f"{pid}_pc{i}", a, (-0.2, -0.06, 0.2), 0.42, (6, -20, 0), 1)
            E.cyl(f"{pid}_an{i}", 0.014, 0.75, (0.12, 0.02, 0.58), E.mat("#B81F14", 0.3), a, rot=(0, 24, 0), r2=0.008)
            E.cyl(f"{pid}_ma{i}", 0.13, 0.12, (0.02, 0.66, 0.06), blanc, a, r2=0.16)           # la mayonnaise, à côté
            E.sphere(f"{pid}_my{i}", 0.13, (0.02, 0.66, 0.12), E.mat("#FFE28A", 0.4), a, scale=(1, 1, 0.5))
            continue
        E.cyl(f"{pid}_as{i}", 0.34, 0.04, (0, 0, 0.02), blanc, a, r2=0.4)
        if i % 2 == 0:                                  # steak et frites, entamés
            E.sphere(f"{pid}_st{i}", 0.19, (-0.09, 0.02, 0.08), E.mat("#7A3B1E", 0.4), a, scale=(1.05, 0.75, 0.4))
            for j in range(6):
                E.box(f"{pid}_fr{i}{j}", (0.05, 0.26, 0.05), (0.1 + 0.035 * (j % 3), -0.08 + 0.06 * j, 0.07 + 0.045 * (j // 3)),
                      E.mat("#F6C445", 0.5), a, rot=(0, 0, 30 * j))
        else:                                           # assiette finie : une serviette, un os
            E.box(f"{pid}_se{i}", (0.24, 0.18, 0.07), (0.05, 0.03, 0.08), E.mat("#FFFFFF", 0.8), a, rot=(0, 12, 25))
            E.box(f"{pid}_sa{i}", (0.2, 0.07, 0.05), (-0.13, -0.1, 0.06), E.mat("#B5651D", 0.4), a, rot=(0, 0, -30))
        if plat == "pastis":                            # quatre verres vides devant Tonton
            for j in range(4):
                E.cyl(f"{pid}_ps{i}{j}", 0.075, 0.24, ((-0.3 + 0.2 * j) if not bout else -0.3 + 0.2 * j, 0.62 + 0.1 * (j % 2), 0.12),
                      E.mat("#F7E99B", 0.15, alpha=0.75), a, r2=0.095, seg=20)
        else:
            E.cyl(f"{pid}_ve{i}", 0.07, 0.24, (0.02 if not bout else 0.4, 0.55 if not bout else 0.0, 0.12), E.mat("#CFE9FF", 0.1, alpha=0.5), a, r2=0.1, seg=20)
    if p.get("pain", True):
        b = E.empty(pid + "_pb", (0.0, 2.75, z), 0, r)
        E.cyl(pid + "_pc", 0.26, 0.16, (0, 0, 0.08), E.mat("#A8743A", 0.7), b, r2=0.34)
        for j in range(5):
            E.sphere(f"{pid}_pp{j}", 0.13, (0.17 * math.cos(j * 1.26), 0.17 * math.sin(j * 1.26), 0.22), E.mat("#D99A4E", 0.6), b, scale=(1.2, 0.8, 0.7))


def o_ticket(p, E):
    """La note, longue comme la table : elle glisse entre les assiettes et pend au bout, le total face à nous."""
    pid, r = E.root(p, "ticket")
    pap, enc = E.mat("#FFFDF7", 0.7, 0.25), E.mat("#111827", 0.6)
    y0, z, W = -1.12, 1.44, 0.82
    E.box(pid + "_a", (W, 3.2, 0.016), (0, y0 + 1.6, z), pap, r)
    E.box(pid + "_b", (W, 0.016, 1.12), (0, y0, z - 0.55), pap, r)
    for i in range(5):
        E.prism(f"{pid}_d{i}", W / 5, 0.09, 0.016, (-W / 2 + W / 10 + i * W / 5, y0, z - 1.2), pap, r)
    for i, t in enumerate(("1 HOMARD", "6 CAFÉS", "4 PASTIS", "5 MENUS")):
        E.text(f"{pid}_l{i}", t, _tient(t, 0.16, W - 0.12), (0, y0 + 0.34 + i * 0.42, z + 0.02), enc, r, rot=(0, 0, 0))
    E.text(pid + "_tt", "TOTAL", 0.15, (0, y0 - 0.02, z - 0.3), enc, r)
    t = str(p.get("total") or "240 €")[:7]
    E.text(pid + "_to", t, _tient(t, 0.32, W - 0.1), (0, y0 - 0.02, z - 0.68), E.mat("#D7263D", 0.4, 0.6), r)


def o_homard(p, E):
    """Le homard à 80 € sur son plateau, en géant. « saladier » : le saladier seul (le homard est posé à part, il surgit) ; « seul » : le homard
    seul ; « piste » : sous la table, la pince et la traînée de mayonnaise ; « chaise » : elle s'arrête à des chaussures."""
    pid, r = E.root(p, "homard")
    if p.get("seul"):
        _homard(E, pid + "_h", r, (0, 0.25, 1.05), 1.02)
        return
    if p.get("piste"):
        _vichy(E, pid + "_na", r, 9.0, 3.4, (0, 0.6, 4.55), plat=False, pas=0.42)
        E.box(pid + "_no", (9.0, 3.0, 0.08), (0, 2.1, 2.98), E.mat("#5A3A22", 0.6), r)
        for x in (-3.6, 3.6):
            E.box(f"{pid}_pt{x}", (0.34, 0.34, 3.0), (x, 1.0, 1.5), E.mat("#5A3A22", 0.5), r)
        jambes = [(1.25, "#3B3F46", "#1F1F24")] if p.get("chaise") else [(-1.9, "#2B2B33", "#1F1F24"), (1.7, "#5B6068", "#1F1F24")]
        for i, (x, c, sh) in enumerate(jambes):
            for s in (-0.42, 0.42):
                E.box(f"{pid}_ja{i}{s}", (0.78, 0.78, 2.7), (x + s * 1.02, 2.0, 1.65), E.mat(c, 0.5), r, bevel=0.03)
                E.box(f"{pid}_so{i}{s}", (0.8, 1.15, 0.4), (x + s * 1.02, 1.8, 0.34), E.mat(sh, 0.25), r, bevel=0.07)
        may, rnd = E.mat("#FFC928", 0.3, 0.25), random.Random(8)
        fin = (1.25, 1.0) if p.get("chaise") else (4.6, 0.9)
        n = 30
        for i in range(n):                              # la traînée, de la pince jusqu'à la chaise
            t = i / (n - 1)
            x = -1.0 + (fin[0] + 1.0) * t
            y = -1.5 + (fin[1] + 1.5) * t + 0.45 * math.sin(t * 7)
            R = rnd.uniform(0.2, 0.36)
            E.sphere(f"{pid}_m{i}", R, (x + rnd.uniform(-0.07, 0.07), y, 0.16), may, r, scale=(1.25, 1, 0.3))
        _pince(E, pid + "_pi", r, (-1.75, -1.35, 0.42), 1.35, (-62, 0, -38), 1)
        E.point_light(pid + "_l", 130, (0, -3.4, 1.7), color="#FFF0D2", radius=0.6, parent=r, shadow=False)
        return
    E.cyl(pid + "_so", 1.5, 1.0, (0, 0.2, 0.5), E.mat("#1B2A4A", 0.4), r, seg=48)
    if p.get("saladier"):
        E.cyl(pid + "_sa", 1.35, 0.95, (0, 0.2, 1.48), E.mat("#FFFDF7", 0.2), r, seg=64, r2=2.0)
        E.torus(pid + "_sb", 1.98, 0.07, (0, 0.2, 1.95), E.mat("#1649FF", 0.35), r, ring=8, seg=64)
        g = E.empty(pid + "_sg", (0, 0.2, 0), 0, r)
        _feuilles(E, pid + "_f", g, 1.95, 30, 2.02, 6, 1.35)
        return
    E.cyl(pid + "_sp", 2.15, 0.12, (0, 0.2, 1.05), E.mat("#C9D1DB", 0.2, metal=0.9), r, seg=64)
    E.torus(pid + "_sb", 2.13, 0.06, (0, 0.2, 1.1), E.mat("#F2B134", 0.35), r, ring=8, seg=64)
    _homard(E, pid + "_h", r, (0, 0.1, 1.42), 0.96, (-16, 0, 0))
    g = E.empty(pid + "_g", (0, 0.2, 0), 0, r)
    _feuilles(E, pid + "_f", g, 1.75, 14, 1.2, 9, 0.9)
    for i, (x, y) in enumerate(((-1.35, -0.95), (1.35, -0.95))):
        E.cyl(f"{pid}_ci{i}", 0.34, 0.2, (x, y, 1.24), E.mat("#FFD93B", 0.4), r, rot=(28, 0, 0))
        E.cyl(f"{pid}_cj{i}", 0.27, 0.21, (x, y - 0.01, 1.25), E.mat("#FFF3A8", 0.4), r, rot=(28, 0, 0))
    E.box(pid + "_pe", (1.7, 0.08, 0.72), (0, -1.72, 0.62), E.mat("#111827", 0.4), r, bevel=0.04)
    E.text(pid + "_pt", "80 €", 0.5, (0, -1.77, 0.62), E.mat("#FFD100", 0.4, 1.4), r)
    E.point_light(pid + "_l", 190, (0, -2.4, 4.6), color="#FFF3D6", radius=0.5, parent=r, shadow=False)


# ------------------------------------------------------------------ l'immeuble, la nuit (feuilleton du 31/12, « Qui tape au plafond ? »)
MURS = {"mamie": "#8E6BBF", "tonton": "#3F7D5C", "tante": "#C95F63", "maire": "#2F5FA8", "maman": "#B8678A", "papa": "#5E7F95"}
HF = 4.4                        # hauteur d'un étage


def _sans_reflet(o):
    """Une lampe sans rond blanc sur les murs ni sur les textes."""
    try:
        o.data.specular_factor = 0.0
    except Exception:
        pass
    return o


def _ciel(E, pid, r, y, larg=46, haut=44, n=70, lune=(-3.1, 19.6), graine=4):
    """Le fond de nuit : bleu profond, étoiles et une lune ronde."""
    rnd = random.Random(graine)
    E.box(pid + "_ciel", (larg, 0.2, haut), (0, y, haut / 2 - 6), E.mat("#0D1B45", 0.9, 0.55), r)
    for i in range(n):
        E.sphere(f"{pid}_et{i}", rnd.uniform(0.03, 0.075), (rnd.uniform(-larg / 3, larg / 3), y - 0.2, rnd.uniform(5, haut - 14)),
                 E.mat("#FFF7D6", 0.5, 7.0), r)
    if lune:
        E.sphere(pid + "_lune", 0.85, (lune[0], y - 0.4, lune[1]), E.mat("#FFF3C4", 0.6, 2.6), r, scale=(1, 0.3, 1))
        for j, (dx, dz, k) in enumerate(((-0.25, 0.2, 0.17), (0.3, -0.15, 0.22), (0.05, 0.45, 0.11))):
            E.sphere(f"{pid}_lc{j}", k, (lune[0] + dx, y - 0.63, lune[1] + dz), E.mat("#E3D08F", 0.7, 1.4), r, scale=(1, 0.25, 1))


def _voisins(E, pid, r, xs, y, graine=8):
    """Des façades sombres, quelques fenêtres allumées."""
    rnd = random.Random(graine)
    for k, (x, w, h) in enumerate(xs):
        E.box(f"{pid}_v{k}", (w, 2.0, h), (x, y, h / 2), E.mat(("#28365F", "#1F2C52", "#303D68")[k % 3], 0.9), r)
        nx, nz = max(2, int(w / 1.3)), int(h / 1.9)
        for i in range(nx):
            for j in range(nz):
                on = rnd.random() < 0.28
                E.box(f"{pid}_vf{k}_{i}_{j}", (0.62, 0.05, 0.95), (x - w / 2 + (i + 0.5) * w / nx, y - 1.02, 1.3 + j * 1.9),
                      E.mat("#FFCF6B" if on else "#111B3A", 0.5, 2.2 if on else 0.05), r)


def _fanion98(E, pid, r, x, y, z, k=1.0):
    """Le fanion bleu, blanc, rouge de 1998 : il explique tout, et personne n'en parle avant la partie 3."""
    for j, c in enumerate(("#1649FF", "#FFFDF7", "#EF233C")):
        E.box(f"{pid}_fa{j}", (0.62 * k, 0.05, 1.15 * k), (x + (j - 1) * 0.62 * k, y, z), E.mat(c, 0.6, 0.15), r)
    E.text(pid + "_fx", "98", 0.74 * k, (x, y - 0.05, z), E.mat("#1B2A4A", 0.5), r)


def _lit(E, pid, r, x, y, z, couleur, sens=1):
    bois = E.mat("#6B4423", 0.5)
    E.box(pid + "_so", (2.7, 1.75, 0.34), (x, y, z + 0.3), bois, r, bevel=0.04)
    E.box(pid + "_te", (0.16, 1.85, 1.35), (x - sens * 1.38, y, z + 0.68), bois, r, bevel=0.05)
    E.box(pid + "_ma", (2.55, 1.65, 0.3), (x, y, z + 0.58), E.mat("#FFFDF7", 0.8), r, bevel=0.08)
    E.box(pid + "_or", (0.62, 1.2, 0.24), (x - sens * 0.9, y, z + 0.82), E.mat("#FFFFFF", 0.8), r, bevel=0.1)
    E.box(pid + "_co", (1.55, 1.75, 0.24), (x + sens * 0.52, y, z + 0.72), E.mat(couleur, 0.8), r, bevel=0.09)      # la couette rejetée
    E.box(pid + "_cr", (0.4, 1.7, 0.36), (x - sens * 0.2, y, z + 0.84), E.mat(couleur, 0.8), r, rot=(0, sens * 18, 0), bevel=0.1)


def _fenetre(E, pid, r, x, y, z, w=1.5, h=1.7):
    E.box(pid + "_vi", (w, 0.06, h), (x, y, z), E.mat("#16285C", 0.3, 0.8), r)
    for (sx, sz, dx, dz) in ((w + 0.2, 0.12, 0, h / 2), (w + 0.2, 0.12, 0, -h / 2), (0.12, h, -w / 2, 0), (0.12, h, w / 2, 0), (0.07, h, 0, 0), (w, 0.07, 0, 0)):
        E.box(f"{pid}_m{dx}{dz}{sx}", (sx, 0.12, sz), (x + dx, y - 0.04, z + dz), E.mat("#FFFDF7", 0.5), r)


def _marques(E, pid, r, x, y, z, n=9, graine=2):
    """Les traces rondes laissées par le balai au plafond."""
    rnd = random.Random(graine)
    for i in range(n):
        E.cyl(f"{pid}_mk{i}", rnd.uniform(0.1, 0.17), 0.012, (x + rnd.uniform(-0.55, 0.75), y + rnd.uniform(-0.3, 0.5), z), E.mat("#6E6258", 0.9), r, seg=20)


def _chambre(E, pid, r, y, p):
    """Une chambre au milieu de la nuit ; « chez » : le papier peint et les objets de celui qui habite là."""
    chez = p.get("chez") or "tonton"
    mur = MURS.get(chez, "#3F7D5C")
    E.box(pid + "_sol", (15, 17, 0.2), (0, -4.0, 0.04), E.mat("#8A5A34", 0.5), r)
    for i in range(12):
        E.box(f"{pid}_lat{i}", (0.03, 17, 0.21), (-6 + i * 1.09, -4.0, 0.04), E.mat("#6B4326", 0.6), r)
    E.box(pid + "_mur", (17, 0.2, 13), (0, y, 6.5), E.mat(mur, 0.9), r)
    for i in range(16):
        E.box(f"{pid}_ra{i}", (0.34, 0.03, 13), (-7.5 + i, y - 0.11, 6.5), E.mat("#FFFFFF", 0.9, alpha=0.1), r)
    E.box(pid + "_pli", (15, 0.26, 0.5), (0, y - 0.03, 0.3), E.mat("#FFFDF7", 0.6), r)
    _lit(E, pid + "_li", r, -2.35, y - 1.15, 0.14, {"tonton": "#C8102E", "tante": "#2EC4B6", "mamie": "#F2B134"}.get(chez, "#F4F1E8"))
    _fenetre(E, pid + "_fe", r, 2.35, y - 0.12, 3.5)
    if chez == "mamie":
        _fanion98(E, pid, r, -1.9, y - 0.14, 4.1, 1.15)
    elif chez == "maire":
        E.box(pid + "_cd", (1.5, 0.08, 1.8), (-1.9, y - 0.14, 4.1), E.mat("#C9A227", 0.3, metal=0.8), r)
        E.box(pid + "_ct", (1.25, 0.1, 1.55), (-1.9, y - 0.15, 4.1), E.mat("#24406E", 0.6), r)
    else:
        E.box(pid + "_cd", (1.5, 0.08, 1.1), (-1.9, y - 0.14, 4.1), E.mat("#FFFDF7", 0.5), r)
        E.box(pid + "_ct", (1.3, 0.1, 0.9), (-1.9, y - 0.15, 4.1), E.mat("#8FB8DE" if chez == "tonton" else "#F6C6A8", 0.6), r)
    _sans_reflet(E.point_light(pid + "_lf", 230, (-1.2, -6.4, 3.3), color="#FFE3BE", radius=0.9, parent=r, shadow=False))     # les visages restent lisibles
    if p.get("trou"):                                   # le lustre vient de tomber : il reste le trou et le fil
        E.cyl(pid + "_fi", 0.03, 1.9, (0.15, y - 1.2, 7.9), E.mat("#20242E", 0.5), r, rot=(0, 9, 0))
        _sans_reflet(E.point_light(pid + "_lum", 300, (0.4, -1.5, 5.4), color="#FFD49A", radius=0.5, parent=r))
        return
    E.cyl(pid + "_fi", 0.025, 3.4, (0.5, y - 1.2, 7.4), E.mat("#20242E", 0.5), r)
    E.cyl(pid + "_ab", 0.6, 0.5, (0.5, y - 1.2, 5.65), E.mat("#FFE9B8", 0.5, 1.2), r, r2=0.25, seg=32)
    E.sphere(pid + "_am", 0.2, (0.5, y - 1.2, 5.45), E.mat("#FFE3A0", 0.3, 10.0), r)
    _sans_reflet(E.point_light(pid + "_lum", 330, (0.4, -0.9, 4.9), color="#FFD49A", radius=0.35, parent=r))


def _sur_le_toit(E, pid, r, y, p):
    """Le toit en zinc, les cheminées, l'antenne, la ville qui dort."""
    zinc = E.mat("#5F708C", 0.45, metal=0.25)
    E.box(pid + "_sol", (17, 17, 0.2), (0, -4.0, 0.04), zinc, r)
    for i in range(15):
        E.box(f"{pid}_jo{i}", (0.08, 17, 0.1), (-7.7 + i * 1.1, -4.0, 0.17), E.mat("#4A5A75", 0.5, metal=0.25), r)
    E.box(pid + "_pa", (17, 0.4, 0.7), (0, y + 0.6, 0.4), E.mat("#B9C2CE", 0.8), r, bevel=0.04)
    for k, (x, n) in enumerate(((-2.9, 3), (3.1, 2))):
        E.box(f"{pid}_ch{k}", (0.62 * n + 0.2, 0.9, 2.3), (x, y - 0.3, 1.25), E.mat("#A9674A", 0.9), r, bevel=0.03)
        E.box(f"{pid}_cc{k}", (0.62 * n + 0.4, 1.05, 0.16), (x, y - 0.3, 2.45), E.mat("#D9CFC0", 0.8), r)
        for j in range(n):
            E.cyl(f"{pid}_mi{k}{j}", 0.2, 0.62, (x + (j - (n - 1) / 2) * 0.62, y - 0.3, 2.82), E.mat("#E07A3F", 0.7), r, r2=0.15, seg=20)
    E.cyl(pid + "_an", 0.04, 3.4, (0.9, y, 2.0), E.mat("#C9D1DB", 0.3, metal=0.8), r)
    for j in range(5):
        E.cyl(f"{pid}_ab{j}", 0.025, 1.5 - 0.2 * j, (0.9, y, 2.5 + 0.26 * j), E.mat("#C9D1DB", 0.3, metal=0.8), r, rot=(0, 90, 0))
    _voisins(E, pid + "_vo", r, ((-8.4, 4.6, 5.0), (-4.0, 3.6, 3.4), (0.0, 3.8, 4.4), (4.3, 4.0, 3.2), (8.6, 4.2, 5.4)), y + 7.0)
    _ciel(E, pid, r, y + 9.5, 50, 36, 60, (2.3, 8.6))
    _sans_reflet(E.point_light(pid + "_lum", 520, (-1.8, -4.6, 5.2), color="#CFE0FF", radius=0.8, parent=r))


def _hall(E, pid, r, y, p):
    """Le hall de l'immeuble : carrelage, boîtes aux lettres."""
    E.box(pid + "_sol", (15, 17, 0.2), (0, -4.0, 0.04), E.mat("#F1ECE0", 0.4), r)
    for i in range(12):
        for j in range(14):
            if (i + j) % 2:
                E.box(f"{pid}_ca{i}_{j}", (1.2, 1.2, 0.02), (-6.6 + i * 1.2, -11.8 + j * 1.2, 0.142), E.mat("#2F3A4F", 0.4), r)
    E.box(pid + "_mur", (17, 0.2, 13), (0, y, 6.5), E.mat("#E2D3AE", 0.9), r)
    E.box(pid + "_bas", (17, 0.26, 1.9), (0, y - 0.02, 0.95), E.mat("#7C9A86", 0.8), r)
    for i in range(6):
        for j in range(2):
            x, z = -4.6 + i * 0.86 + (3.9 if i > 2 else 0), 2.75 + j * 0.62
            E.box(f"{pid}_bl{i}{j}", (0.8, 0.24, 0.56), (x, y - 0.2, z), E.mat("#8C5A2E", 0.45), r, bevel=0.03)
            E.box(f"{pid}_bf{i}{j}", (0.46, 0.03, 0.06), (x, y - 0.33, z + 0.12), E.mat("#2B1D14", 0.6), r)
    _sans_reflet(E.point_light(pid + "_lum", 90 if p.get("nuit") else 330, (0, -1.4, 5.6), color="#9DB6E8" if p.get("nuit") else "#FFF0CF", radius=0.6, parent=r))


def o_immeuble(p, E):
    """L'immeuble coupé en deux, comme une maison de poupée, la nuit. « etages » de bas en haut : [{q: qui habite, n: « RDC », eteint: bool,
    rideau: bool}] ; les personnages sont posés par lbf/histoire.py (plancher de l'étage i = 0,35 + i × HF)."""
    pid, r = E.root(p, "immeuble")
    W, y0, y1 = 8.4, -1.25, 2.5
    D, ym = y1 - y0, (y0 + y1) / 2
    beton, tranche = E.mat("#D9D2C3", 0.8), E.mat("#F4EFE3", 0.7)
    et = p.get("etages") or []
    for i, e in enumerate(et):
        z, q, on = 0.35 + i * HF, e.get("q"), not e.get("eteint")
        mur = MURS.get(q, "#5E7F95")
        E.box(f"{pid}_mu{i}", (W, 0.2, HF), (0, y1, z + HF / 2 - 0.15), E.mat(mur, 0.9), r)
        for j in range(8):
            E.box(f"{pid}_ra{i}{j}", (0.3, 0.03, HF - 0.3), (-3.7 + j * 1.05, y1 - 0.11, z + HF / 2 - 0.15), E.mat("#FFFFFF", 0.9, alpha=0.1), r)
        for sx in (-1, 1):
            E.box(f"{pid}_mc{i}{sx}", (0.34, D, HF), (sx * (W / 2 + 0.05), ym, z + HF / 2 - 0.15), tranche, r)
        E.box(f"{pid}_da{i}", (W + 0.44, D + 0.1, 0.3), (0, ym - 0.05, z - 0.15), beton, r, bevel=0.02)
        E.box(f"{pid}_pq{i}", (W - 0.3, D - 0.1, 0.03), (0, ym, z + 0.015), E.mat("#9A683E", 0.6), r)
        E.text(f"{pid}_no{i}", str(e.get("n") or i), 0.27, (-W / 2 + 0.62, y0 - 0.12, z - 0.15), E.mat("#1B2A4A", 0.5), r)
        _marques(E, f"{pid}_mq{i}", r, 1.15, -0.95, z + HF - 0.32, 8, i + 2)
        if e.get("rideau"):
            for j in range(14):
                E.cyl(f"{pid}_ri{j}", 0.33, HF - 0.35, (-W / 2 + 0.38 + j * 0.587, y0 + 0.35, z + HF / 2 - 0.18), E.mat("#C98B3C", 0.8, 0.5), r, seg=20)
            continue
        _lit(E, f"{pid}_li{i}", r, -2.45, 1.35, z, {"tonton": "#C8102E", "tante": "#2EC4B6", "mamie": "#F2B134"}.get(q, "#F4F1E8"))
        _fenetre(E, f"{pid}_fe{i}", r, 2.75, y1 - 0.12, z + 2.35, 1.3, 1.5)
        if q == "mamie":
            _fanion98(E, f"{pid}_f{i}", r, -2.3, y1 - 0.14, z + 2.2, 0.95)
        elif q == "maire":
            for j, c in enumerate(("#C9A227", "#24406E")):
                E.box(f"{pid}_cd{i}{j}", (1.3 - 0.24 * j, 0.08, 1.5 - 0.24 * j), (-2.4, y1 - 0.14 - 0.02 * j, z + 2.85), E.mat(c, 0.4), r)
        else:
            E.box(f"{pid}_cd{i}", (1.5, 0.08, 1.0), (-2.4, y1 - 0.14, z + 2.75), E.mat("#FFFDF7", 0.5), r)
            E.box(f"{pid}_ct{i}", (1.3, 0.1, 0.8), (-2.4, y1 - 0.15, z + 2.75), E.mat("#8FB8DE" if q == "tonton" else "#F6C6A8", 0.6), r)
        E.cyl(f"{pid}_fi{i}", 0.02, 0.5, (-0.75, 0.6, z + HF - 0.5), E.mat("#20242E", 0.5), r)
        E.cyl(f"{pid}_ab{i}", 0.34, 0.28, (-0.75, 0.6, z + HF - 0.85), E.mat("#FFE9B8", 0.5, 1.4 if on else 0.0), r, r2=0.15, seg=24)
        if on:
            E.sphere(f"{pid}_am{i}", 0.13, (-0.75, 0.6, z + HF - 0.98), E.mat("#FFE3A0", 0.3, 12.0), r)
            _sans_reflet(E.point_light(f"{pid}_lu{i}", 270, (-0.6, -0.7, z + HF - 1.25), color="#FFD49A", radius=0.25, parent=r))
            _sans_reflet(E.point_light(f"{pid}_lv{i}", 150, (0.9, -3.3, z + 2.7), color="#FFE3BE", radius=0.6, parent=r, shadow=False))      # les visages
    H = 0.35 + len(et) * HF                             # le toit
    E.box(pid + "_to", (W + 0.9, D + 0.5, 0.42), (0, ym - 0.05, H - 0.1), E.mat("#5F708C", 0.5, metal=0.2), r, bevel=0.05)
    for k, x in enumerate((-2.9, 2.7)):
        E.box(f"{pid}_ch{k}", (1.3, 0.9, 1.35), (x, 0.8, H + 0.7), E.mat("#A9674A", 0.9), r, bevel=0.03)
        for j in (-1, 1):
            E.cyl(f"{pid}_mi{k}{j}", 0.18, 0.5, (x + j * 0.32, 0.8, H + 1.6), E.mat("#E07A3F", 0.7), r, r2=0.14, seg=20)
    E.cyl(pid + "_an", 0.035, 2.4, (0.4, 0.8, H + 1.2), E.mat("#C9D1DB", 0.3, metal=0.8), r)
    for j in range(4):
        E.cyl(f"{pid}_ar{j}", 0.022, 1.2 - 0.2 * j, (0.4, 0.8, H + 1.6 + 0.22 * j), E.mat("#C9D1DB", 0.3, metal=0.8), r, rot=(0, 90, 0))
    E.box(pid + "_tr", (40, 16, 0.16), (0, -5.5, 0.06), E.mat("#59637D", 0.8), r)
    E.box(pid + "_ru", (40, 6, 0.02), (0, -8.0, 0.15), E.mat("#333D57", 0.8), r)
    _voisins(E, pid + "_vo", r, ((-8.0, 6.4, 12.6), (8.0, 6.4, 15.2)), 2.6)
    _ciel(E, pid, r, 8.0, 60, 48, 90, (-2.9, H + 2.9))


def o_mot(p, E):
    """Le mot scotché dans le hall ; « lignes » ≤ 3 de 22 signes ; « reponses » : les petits mots collés autour."""
    pid, r = E.root(p, "mot")
    E.box(pid + "_pa", (5.3, 0.16, 5.2), (0, 0.9, 3.0), E.mat("#B98A5A", 0.9), r, bevel=0.05)         # le panneau de liège
    for (sx, sz, x, z) in ((5.5, 0.2, 0, 5.6), (5.5, 0.2, 0, 0.4), (0.2, 5.3, -2.7, 3.0), (0.2, 5.3, 2.7, 3.0)):
        E.box(f"{pid}_ca{x}{z}", (sx, 0.24, sz), (x, 0.86, z), E.mat("#6B4423", 0.5), r, bevel=0.04)
    g = E.empty(pid + "_g", (0, 0.76, 3.25), 0, r)
    g.rotation_euler = (0, _rad(-2.5), 0)
    n = int(p.get("reponses", 0))
    E.box(pid + "_pf", (3.7, 0.03, 2.6), (0, 0, 0), E.mat("#FFFDF7", 0.8, 0.2), g)
    ls = [str(x).upper()[:22] for x in (p.get("lignes") or ["ÇA SUFFIT."])[:3]]
    for i, t in enumerate(ls):
        E.text(f"{pid}_l{i}", t, _tient(t, 0.52, 3.4), (0, -0.03, (len(ls) - 1) * 0.36 - i * 0.72), E.mat("#EF233C" if i == len(ls) - 1 else "#1B2A4A", 0.5), g)
    for x in (-1.6, 1.6):
        E.box(f"{pid}_sc{x}", (0.6, 0.02, 0.2), (x, -0.03, 1.22), E.mat("#F6E7A8", 0.5), g, rot=(0, 30 * x, 0))
    if n:
        rnd = random.Random(12)
        cases = [(x, z) for z in (5.05, 4.95, 1.45, 0.92) for x in (-2.1, -1.25, -0.4, 0.45, 1.3, 2.1)]
        cases = [c for i, c in enumerate(cases) if not 6 <= i < 12] + [(-2.25, 3.9), (2.25, 3.9), (-2.25, 2.7), (2.25, 2.7), (-2.2, 2.05), (2.2, 2.1)]
        for i, (x, z) in enumerate(cases[:n]):
            h = E.empty(f"{pid}_r{i}", (x + rnd.uniform(-0.08, 0.08), 0.7 - 0.012 * (i % 5), z + rnd.uniform(-0.06, 0.06)), 0, r)
            h.rotation_euler = (0, _rad(rnd.uniform(-12, 12)), 0)
            E.box(f"{pid}_rp{i}", (0.82, 0.02, 0.62), (0, 0, 0), E.mat(("#FFE066", "#FF9FB2", "#A8E6A1", "#9AD0FF")[i % 4], 0.8, 0.15), h)
            t = ("NON.", "PAS MOI.", "CDT", "MERCI ?", "AH BON ?", "CORDIALEMENT")[i % 6]
            E.text(f"{pid}_rt{i}", t, _tient(t, 0.26, 0.7), (0, -0.02, 0), E.mat("#1B2A4A", 0.6), h)
    _sans_reflet(E.point_light(pid + "_l", 130, (0, -3.0, 4.2), color="#FFF3D6", radius=0.6, parent=r, shadow=False))


def o_lustre(p, E):
    """Le lustre du salon : il pendait au plafond. Il ne pend plus."""
    pid, r = E.root(p, "lustre")
    g = E.empty(pid + "_g", (0, 0, 0.55), 0, r)
    g.rotation_euler = (0, _rad(9), 0)
    dore = E.mat("#D9A92E", 0.25, metal=0.85)
    E.cyl(pid + "_ax", 0.09, 2.9, (0, 0, 1.9), dore, g)
    for i in range(6):
        E.torus(f"{pid}_mai{i}", 0.11, 0.035, (0.04 * (i % 2), 0, 3.4 + 0.17 * i), dore, g, ring=6, seg=16)
    E.sphere(pid + "_bo", 0.36, (0, 0, 0.62), dore, g)
    E.sphere(pid + "_bh", 0.22, (0, 0, 2.7), dore, g)
    for k, (R, z, n) in enumerate(((1.75, 1.15, 8), (1.05, 2.2, 5))):
        E.torus(f"{pid}_an{k}", R, 0.075, (0, 0, z), dore, g, ring=8, seg=56)
        for i in range(n):
            a = 2 * math.pi * i / n + 0.2
            x, y = R * math.cos(a), R * math.sin(a)
            E.cyl(f"{pid}_br{k}{i}", 0.035, R, (x / 2, y / 2, z), dore, g, rot=(90, 0, math.degrees(a) + 90))
            E.cyl(f"{pid}_co{k}{i}", 0.13, 0.1, (x, y, z + 0.12), dore, g, r2=0.18, seg=20)
            E.cyl(f"{pid}_bg{k}{i}", 0.07, 0.42, (x, y, z + 0.36), E.mat("#FFFDF7", 0.5), g, seg=16)
            on = (i + k) % 3 != 0
            E.sphere(f"{pid}_fl{k}{i}", 0.1, (x, y, z + 0.66), E.mat("#FFD27A" if on else "#8A7B5E", 0.3, 9.0 if on else 0.0), g, scale=(0.8, 0.8, 1.5))
            for j in range(2):
                E.sphere(f"{pid}_cr{k}{i}{j}", 0.085, (x, y, z - 0.2 - 0.2 * j), E.mat("#DDF3FF", 0.05, 0.5, alpha=0.75), g, scale=(0.7, 0.7, 1.3))
    E.point_light(pid + "_l", 150, (0, -2.4, 3.4), color="#FFD9A0", radius=0.5, parent=r, shadow=False)


def o_balai(p, E):
    """Le balai de Mamie, confisqué : sous vitrine, éclairé comme la Joconde, avec son étiquette (texte ≤ 14)."""
    pid, r = E.root(p, "balai")
    E.box(pid + "_so", (2.6, 1.5, 0.9), (0, 0.2, 0.45), E.mat("#1B2A4A", 0.4), r, bevel=0.05)
    g = _balai(E, pid + "_b", r, (0, 0.2, 0.55))
    g.rotation_euler = (0, _rad(7), 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.box(f"{pid}_mo{sx}{sy}", (0.09, 0.09, 4.3), (sx * 1.2, 0.2 + sy * 0.62, 3.05), E.mat("#C9A227", 0.3, metal=0.8), r)
    for z in (0.95, 5.2):
        E.box(f"{pid}_ca{z}", (2.55, 1.4, 0.12), (0, 0.2, z), E.mat("#C9A227", 0.3, metal=0.8), r, bevel=0.03)
    for x, w in ((-0.62, 0.16), (-0.36, 0.06)):           # deux reflets : la vitre se devine, le balai reste net
        E.box(f"{pid}_vi{x}", (w, 0.02, 3.6), (x, -0.42, 3.05), E.mat("#FFFFFF", 0.1, alpha=0.12), r, rot=(0, 12, 0))
    t = str(p.get("texte", "SCELLÉ N° 1")).upper()[:14]
    E.box(pid + "_et", (2.3, 0.08, 0.62), (0, -0.6, 0.46), E.mat("#F2B134", 0.5), r, bevel=0.03)
    E.text(pid + "_tx", t, _tient(t, 0.42, 2.1), (0, -0.66, 0.46), E.mat("#111827", 0.5), r)
    _sans_reflet(E.point_light(pid + "_l", 60, (0, -0.3, 4.9), color="#FFF1CF", radius=0.2, parent=r, shadow=False))
    _sans_reflet(E.point_light(pid + "_l2", 90, (0, -3.0, 3.4), color="#FFF3D6", radius=0.6, parent=r, shadow=False))


OBJETS = {k[2:]: v for k, v in globals().items() if k.startswith("o_")}
