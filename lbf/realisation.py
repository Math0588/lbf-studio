"""Réalisation « comme un film » (format v6).

Chaque épisode est tourné dans la grammaire d'un grand réalisateur, tirée au sort d'après l'identifiant de
l'épisode (jamais deux fois la même mise en scène d'affilée) : montage nerveux et coups de zoom, symétrie et
travellings latéraux, très gros plans de western, plongées zénithales, caméra à l'épaule, contre-plongées qui
tournent autour du héros… Chaque phrase est découpée en plusieurs plans (champ, contrechamp, réaction, insert,
très gros plan) et les personnages jouent : ils entrent dans le champ, traversent, marchent en parlant, avancent
vers le maire, s'enfuient en courant, la foule réagit.

Appelé après la voix (les durées sont connues), avant le rendu : les plans d'une phrase restent repérés sur le
plan entier (« shot » + « at »), donc sous-titres, cartes, gags et effets ne bougent pas. On ne touche jamais à
l'accroche (1er plan), au plan final, ni aux plans avec une bulle de citation. Les noms de réalisateurs servent
de repères internes : on s'inspire d'une grammaire de mise en scène, on ne copie aucun film.
Rien d'aléatoire au rendu : tout est tiré d'une graine (identifiant de l'épisode), le cache de rendu reste valable.
"""
from __future__ import annotations

import copy
import math
import random
import re

from . import config

FACE_Z = 2.49          # hauteur du centre du visage d'un personnage à l'échelle 1 (blender/engine.py, p_char)
COIFFES = ("couronne", "couronne_carton", "haut_de_forme")   # tenue portée sur la tête : on la garde dans le cadre
FPS = 30

# --------------------------------------------------------------------------- grammaires de mise en scène
# ouverture : 1er plan d'une phrase ; couverture : plans suivants ; pire / heros : temps forts de l'histoire.
# min : durée minimale d'un plan (s) ; max : plans par phrase ; whip / crash : part des raccords en panoramique
# filé ou en coup de zoom ; shake : caméra à l'épaule ; dutch : part des temps forts en angle penché ;
# musique : couleur de la bande originale (lbf/audio.py).
STYLES = {
    "nerveux": {"ref": "Edgar Wright", "min": 0.65, "max": 4, "whip": 0.35, "crash": 0.3, "shake": 0.0, "dutch": 0.3,
                "ouverture": ["crash", "whip_gp", "plan_moyen", "travelling"],
                "couverture": ["crash", "tgp", "insert", "gros_plan", "whip_gp", "reaction"],
                "pire": ["crash", "vertigo"], "heros": ["contre_plongee", "crash"], "musique": "trap"},
    "symetrie": {"ref": "Wes Anderson", "min": 1.25, "max": 2, "whip": 0.3, "crash": 0.0, "shake": 0.0, "dutch": 0.0,
                 "ouverture": ["symetrie", "travelling", "zenith"],
                 "couverture": ["symetrie", "centre", "insert", "zenith", "reaction"],
                 "pire": ["symetrie", "zenith"], "heros": ["symetrie", "contre_plongee"], "musique": "pizz"},
    "epique": {"ref": "Christopher Nolan", "min": 1.05, "max": 3, "whip": 0.0, "crash": 0.0, "shake": 0.25, "dutch": 0.0,
               "ouverture": ["drone", "plein_pied", "travelling"],
               "couverture": ["creep", "gros_plan", "contre_plongee", "epaule", "reaction"],
               "pire": ["vertigo", "creep"], "heros": ["contre_plongee", "orbite"], "musique": "epique"},
    "aventure": {"ref": "Steven Spielberg", "min": 1.0, "max": 3, "whip": 0.1, "crash": 0.0, "shake": 0.0, "dutch": 0.0,
                 "ouverture": ["plein_pied", "travelling", "drone"],
                 "couverture": ["push_visage", "epaule", "deux", "gros_plan", "reaction"],
                 "pire": ["push_visage", "vertigo"], "heros": ["contre_plongee", "push_visage"], "musique": "aventure"},
    "western": {"ref": "Sergio Leone", "min": 0.85, "max": 3, "whip": 0.15, "crash": 0.2, "shake": 0.0, "dutch": 0.0,
                "ouverture": ["plein_pied", "drone", "coffre"],
                "couverture": ["tgp", "epaule", "tgp", "plein_pied", "reaction"],
                "pire": ["tgp", "crash"], "heros": ["tgp", "contre_plongee"], "musique": "western"},
    "thriller": {"ref": "David Fincher", "min": 1.2, "max": 3, "whip": 0.0, "crash": 0.0, "shake": 0.0, "dutch": 0.0,
                 "ouverture": ["zenith", "creep"],
                 "couverture": ["creep", "insert", "gros_plan", "plongee", "reaction"],
                 "pire": ["creep", "zenith"], "heros": ["creep", "contre_plongee"], "musique": "suspense"},
    "explosif": {"ref": "Michael Bay", "min": 0.8, "max": 4, "whip": 0.3, "crash": 0.1, "shake": 0.35, "dutch": 0.45,
                 "ouverture": ["orbite", "drone", "contre_plongee"],
                 "couverture": ["orbite", "contre_plongee", "travelling", "crash", "reaction"],
                 "pire": ["orbite", "vertigo"], "heros": ["orbite", "contre_plongee"], "musique": "action"},
    "reportage": {"ref": "Paul Greengrass", "min": 0.7, "max": 4, "whip": 0.35, "crash": 0.1, "shake": 1.0, "dutch": 0.0,
                  "ouverture": ["plan_moyen", "epaule"],
                  "couverture": ["gros_plan", "pov", "epaule", "plan_moyen", "reaction"],
                  "pire": ["crash", "gros_plan"], "heros": ["gros_plan", "contre_plongee"], "musique": "tension"},
    "glacial": {"ref": "Stanley Kubrick", "min": 1.3, "max": 2, "whip": 0.0, "crash": 0.0, "shake": 0.0, "dutch": 0.0,
                "ouverture": ["symetrie", "drone"],
                "couverture": ["symetrie", "creep", "contre_plongee", "reaction"],
                "pire": ["tgp", "symetrie"], "heros": ["contre_plongee", "symetrie"], "musique": "suspense"},
    "pulp": {"ref": "Quentin Tarantino", "min": 0.9, "max": 3, "whip": 0.1, "crash": 0.3, "shake": 0.0, "dutch": 0.0,
             "ouverture": ["coffre", "plein_pied", "travelling"],
             "couverture": ["coffre", "tgp", "deux", "crash", "reaction"],
             "pire": ["crash", "coffre"], "heros": ["coffre", "contre_plongee"], "musique": "western"},
    "demesure": {"ref": "Denis Villeneuve", "min": 1.35, "max": 2, "whip": 0.0, "crash": 0.0, "shake": 0.0, "dutch": 0.0,
                 "ouverture": ["drone", "plein_pied"],
                 "couverture": ["creep", "plein_pied", "contre_plongee", "drone", "reaction"],
                 "pire": ["drone", "vertigo"], "heros": ["contre_plongee", "drone"], "musique": "epique"},
    "mafia": {"ref": "Martin Scorsese", "min": 0.85, "max": 3, "whip": 0.2, "crash": 0.3, "shake": 0.1, "dutch": 0.0,
              "ouverture": ["travelling", "plan_moyen", "dos"],
              "couverture": ["crash", "push_visage", "plan_moyen", "insert", "reaction"],
              "pire": ["crash", "push_visage"], "heros": ["contre_plongee", "crash"], "musique": "action"},
}


def choisir_style(ep: dict) -> str:
    """Grammaire de l'épisode : imposée (« realisation » dans l'épisode) ou tirée d'après l'identifiant."""
    if ep.get("realisation_style") in STYLES:
        return ep["realisation_style"]
    noms = sorted(STYLES)
    return noms[sum(map(ord, ep["id"])) * 7 % len(noms)]


# --------------------------------------------------------------------------- personnages et géométrie
class Perso:
    def __init__(self, d: dict):
        self.id = d["id"]
        at = list(d.get("at", [0, 0, 0])) + [0, 0]
        self.x, self.y, self.z0 = float(at[0]), float(at[1]), float(at[2] if len(d.get("at", [])) > 2 else 0)
        self.s = float(d.get("scale", 1.0))
        self.rot = float(d.get("rot", 0))
        self.count = d.get("count")             # foule
        self.couche = False                     # tombé par terre (geste « fall ») : visage au ras du sol
        self.coiffe = d.get("tenue") in COIFFES  # couronne, chapeau : cadrage un peu plus haut

    @property
    def face(self) -> list:
        return [self.x, self.y, self.z0 + (0.45 if self.couche else (FACE_Z + 0.15 * self.coiffe) * self.s)]

    def front(self) -> tuple:
        r = math.radians(self.rot)
        return (math.sin(r), -math.cos(r))


def autour(p, front, dist, ang=0.0, dz=0.0) -> list:
    """Point à `dist` devant p (direction `front` tournée de `ang` degrés), à la hauteur p.z + dz."""
    a = math.atan2(front[0], -front[1]) + math.radians(ang)
    return [round(p[0] + dist * math.sin(a), 3), round(p[1] - dist * math.cos(a), 3), round(p[2] + dz, 3)]


def K(t, loc, look, lens=None) -> dict:
    k = {"t": round(t, 3), "loc": [round(v, 3) for v in loc], "look": [round(v, 3) for v in look]}
    if lens:
        k["lens"] = lens
    return k


def _off(p, dz) -> list:
    return [p[0], p[1], p[2] + dz]


def devant(sujet: Perso, cam: list, seuil=0.25) -> bool:
    """La caméra voit-elle le visage du sujet (elle est du côté de son visage) ?"""
    fx, fy = sujet.front()
    dx, dy = cam[0] - sujet.x, cam[1] - sujet.y
    n = math.hypot(dx, dy) or 1.0
    return (fx * dx + fy * dy) / n > seuil


def obstacles(persos: dict, scene: dict) -> list:
    """Volumes à ne pas traverser : personnages (cylindres), pupitre et foule (boîtes)."""
    obs = []
    for o in persos.values():
        if o.count:
            cols = 4
            dx = dy = 1.9
            rows = max(1, math.ceil(o.count / cols))
            obs.append(("box", o.id, o.x - 1.5 * dx - 0.6, o.x + 1.5 * dx + 0.6, o.y - 0.7, o.y + (rows - 1) * dy + 0.7, 3.1))
        else:
            obs.append(("cyl", o.id, o.x, o.y, 0.6 * o.s, o.z0 + 2.98 * o.s))
    pu = scene.get("pupitre")
    if pu:
        obs.append(("box", pu.id, pu.x - 1.2 * pu.s, pu.x + 1.2 * pu.s, pu.y - 0.75 * pu.s, pu.y + 0.75 * pu.s, 1.45 * pu.s))
    for o in scene.get("decor", []):                 # décor de la scène : la caméra ne passe pas au travers
        at = o.get("at") or [0, 0]
        x, y, sc = float(at[0]), float(at[1]), float(o.get("scale", 1.0))
        t = o.get("type")
        if t in ("affiche", "screen", "banner", "car", "bus"):
            w, ep_, h = {"affiche": (o.get("w", 2.6) * sc, 0.35, (o.get("z", 0.6) + o.get("h", 3.6)) * sc),
                         "screen": (5.0 * sc, 0.6, 5.5 * sc), "banner": (6.0 * sc, 0.4, 4.0 * sc),
                         "car": (2.5 * sc, 1.25 * sc, 1.7 * sc), "bus": (6.0 * sc, 1.6 * sc, 3.4 * sc)}[t]
            if abs(math.sin(math.radians(float(o.get("rot", 0))))) > 0.7:
                w, ep_ = ep_, w
            obs.append(("box", o.get("id", t), x - w / 2, x + w / 2, y - ep_ / 2, y + ep_ / 2, h))
        else:
            r, h = {"tree": (1.3, float(o.get("height", 4.0)) + 0.8), "palm": (1.4, 6.0), "lamp": (0.3, 5.0),
                    "flag": (0.25, float(o.get("height", 6.0))), "fountain": (2.6 * sc, 3.2 * sc),
                    "statue": (1.6 * sc, 7.0 * sc), "bench": (1.1, 1.2), "kiosque": (2.5 * sc, 4.5 * sc)
                    }.get(t, (0.9 * sc, 2.5 * sc))
            obs.append(("cyl", o.get("id", t), x, y, r, h))
    return obs


def _dedans(pt, ob, marge=0.0) -> bool:
    if ob[0] == "cyl":
        _, _, x, y, r, h = ob
        return math.hypot(pt[0] - x, pt[1] - y) < r + marge and pt[2] < h + marge
    _, _, x0, x1, y0, y1, h = ob
    return x0 - marge < pt[0] < x1 + marge and y0 - marge < pt[1] < y1 + marge and pt[2] < h + marge


def degage(pl: dict, obs: list, sauf: set) -> bool:
    """Caméra hors des personnages et du pupitre, et rien entre elle et ce qu'elle regarde (sauf `sauf`)."""
    for k in pl["keys"]:
        c, l = k["loc"], k["look"]
        if any(_dedans(c, ob, 0.35) for ob in obs):
            return False
        for j in range(1, 12):
            u = 0.06 + 0.84 * j / 12
            pt = [c[i] + (l[i] - c[i]) * u for i in range(3)]
            if any(ob[1] not in sauf and _dedans(pt, ob) for ob in obs):
                return False
    return True


class Ctx:
    def __init__(self, sujet, autre, scene, rnd, dur, style, beat, mobile=None):
        self.sujet, self.autre, self.scene, self.rnd, self.dur = sujet, autre, scene, rnd, dur
        self.style, self.beat, self.mobile = style, beat, mobile


# --------------------------------------------------------------------------- recettes de plans
def r_gros_plan(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-18, -10, 10, 18])
    look = _off(p, -0.12 * s)
    return {"keys": [K(0, autour(p, f, 3.1 * s, ang, 0.15 * s), look), K(1, autour(p, f, 2.7 * s, ang * 0.8, 0.12 * s), look)],
            "lens": 44, "dof": True, "fstop": 2.2}


def r_tgp(c):        # très gros plan sur les yeux (avec une couronne ou un chapeau : les yeux et la coiffe)
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    look = _off(p, 0.08 * s)
    s2 = s * (1.25 if getattr(c.sujet, "coiffe", False) else 1.0)       # recul : la coiffe entre dans le cadre
    return {"keys": [K(0, autour(p, f, 1.8 * s2, 0, 0.08 * s), look), K(1, autour(p, f, 1.65 * s2, 0, 0.08 * s), look)],
            "lens": 62, "dof": True, "fstop": 2.0}


def r_plan_moyen(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-22, 22])
    look = _off(p, -0.6 * s)
    return {"keys": [K(0, autour(p, f, 4.4 * s, ang, -0.3 * s), look), K(1, autour(p, f, 4.1 * s, ang * 0.6, -0.3 * s), look)],
            "lens": 36, "dof": True, "fstop": 4.0}


def r_centre(c):     # plan moyen parfaitement centré (symétrie)
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    look = _off(p, -0.5 * s)
    return {"keys": [K(0, autour(p, f, 4.6 * s, 0, -0.5 * s), look), K(1, autour(p, f, 4.4 * s, 0, -0.5 * s), look)],
            "lens": 34, "dof": False}


def r_plein_pied(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-28, -14, 14, 28])
    look = _off(p, -1.0 * s)
    return {"keys": [K(0, autour(p, f, 7.0 * s, ang, -0.6 * s), look), K(1, autour(p, f, 6.3 * s, ang * 0.7, -0.5 * s), look)],
            "lens": 30, "dof": False}


def r_symetrie(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    look = _off(p, -0.55 * s)
    return {"keys": [K(0, autour(p, f, 7.2 * s, 0, -0.35 * s), look), K(1, autour(p, f, 6.4 * s, 0, -0.35 * s), look)],
            "lens": 28, "dof": False}


def r_travelling(c):  # travelling latéral, le sujet reste au centre
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    sg = c.rnd.choice([-1, 1])
    look = _off(p, -0.4 * s)
    return {"keys": [K(0, autour(p, f, 5.0 * s, -30 * sg, -0.2 * s), look), K(1, autour(p, f, 5.0 * s, 30 * sg, -0.2 * s), look)],
            "lens": 34, "dof": True, "fstop": 4.0}


def r_contre_plongee(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-20, 20])
    low = -(p[2] - 0.6)
    look = _off(p, 0.1 * s)
    return {"keys": [K(0, autour(p, f, 3.4 * s, ang, low), look), K(1, autour(p, f, 3.0 * s, ang * 0.7, low + 0.1), look)],
            "lens": 24, "dof": False}


def r_coffre(c):     # caméra au ras du sol, assez près, qui regarde le visage d'en bas (tête entière dans le cadre)
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    low = -(p[2] - 0.4)
    look = _off(p, 0.2 * s)
    return {"keys": [K(0, autour(p, f, 2.7 * s, 8, low), look), K(1, autour(p, f, 2.5 * s, 5, low), look)],
            "lens": 20, "dof": False}


def r_plongee(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-15, 15])
    look = _off(p, -0.5 * s)
    return {"keys": [K(0, autour(p, f, 3.4 * s, ang, 3.6 * s), look), K(1, autour(p, f, 3.0 * s, ang, 3.3 * s), look)],
            "lens": 32, "dof": True, "fstop": 4.0}


def r_zenith(c):     # vue du dessus, qui tourne doucement
    x, y = c.sujet.x, c.sujet.y
    fx, fy = c.sujet.front()
    a, b = [x + fx * 0.6, y + fy * 0.6, 12.5], [x + fx * 0.5 + 0.3, y + fy * 0.5, 11.0]
    look = [x, y, 0.8]
    return {"keys": [K(0, a, look), K(1, b, look)], "lens": 30, "dof": False}


def r_creep(c):      # avancée lente et inexorable, légèrement en hauteur
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    look = _off(p, -0.2 * s)
    return {"keys": [K(0, autour(p, f, 4.8 * s, 8, 0.9 * s), look), K(1, autour(p, f, 3.7 * s, 6, 0.7 * s), look)],
            "lens": 40, "dof": True, "fstop": 4.0}


def r_push_visage(c):
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-12, 12])
    look = _off(p, -0.1 * s)
    return {"keys": [K(0, autour(p, f, 3.8 * s, ang, 0.1 * s), look), K(1, autour(p, f, 2.4 * s, ang, 0.08 * s), look)],
            "lens": 42, "dof": True, "fstop": 2.4}


def r_crash(c):      # coup de zoom : caméra fixe, objectif qui passe du grand angle au téléobjectif
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    cam = autour(p, f, 5.6 * s, c.rnd.choice([-8, 8]), 0.1 * s)
    look = _off(p, -0.05 * s)
    return {"keys": [K(0, cam, look, 24), K(0.12, cam, look, 74), K(1, cam, look, 80)],
            "lens": 24, "dof": True, "fstop": 2.8, "entree": "crash"}


def r_whip_gp(c):    # panoramique filé qui arrive sur un gros plan
    pl = r_gros_plan(c)
    k0 = pl["keys"][0]
    lk = k0["look"]
    sg = c.rnd.choice([-1, 1])
    pl["keys"] = [K(0, k0["loc"], [lk[0] + 4.5 * sg, lk[1], lk[2]])] + \
        [dict(k, t=round(0.1 + 0.9 * k["t"], 3)) for k in pl["keys"]]
    pl["entree"] = "whip"
    return pl


def r_vertigo(c):    # recul + zoom avant : le décor se déforme, le sujet garde sa taille
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    return {"keys": [K(0, autour(p, f, 2.9 * s, 0, 0.1), p, 24), K(1, autour(p, f, 7.4 * s, 0, 0.3), p, 60)],
            "lens": 24, "dof": True, "fstop": 2.8}


def r_orbite(c):     # contre-plongée qui tourne autour du sujet (200°, côté visage)
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    sg = c.rnd.choice([-1, 1])
    low = -(p[2] - 0.9)
    look = _off(p, 0.1 * s)
    keys = [K(i / 4, autour(p, f, 3.5 * s, sg * (-95 + 47.5 * i), low), look) for i in range(5)]
    return {"keys": keys, "lens": 24, "dof": False, "interp": "LINEAR"}


def r_drone(c):      # très large et très haut : la ville écrase le personnage
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    ang = c.rnd.choice([-25, 25])
    look = [p[0], p[1], 1.2]
    return {"keys": [K(0, autour(p, f, 26, ang, 15), look), K(1, autour(p, f, 22, ang * 0.6, 12), look)],
            "lens": 24, "dof": False}


def r_epaule(c):     # par-dessus l'épaule de l'autre personnage
    if not c.autre:
        return None
    a, s = c.autre, c.autre.s
    fx, fy = a.front()
    sg = c.rnd.choice([-1, 1])
    base = a.face
    cam = [base[0] - fx * 1.0 * s + sg * 0.6 * fy * -1, base[1] - fy * 1.0 * s + sg * 0.6 * fx, base[2] + 0.3 * s]
    look = _off(c.sujet.face, -0.1 * c.sujet.s)
    cam2 = [cam[0] + (look[0] - cam[0]) * 0.08, cam[1] + (look[1] - cam[1]) * 0.08, cam[2]]
    return {"keys": [K(0, cam, look), K(1, cam2, look)], "lens": 40, "dof": True, "fstop": 2.8}


def r_pov(c):        # ce que voit l'autre personnage (caméra subjective)
    if not c.autre:
        return None
    a = c.autre
    fx, fy = a.front()
    cam = [a.face[0] + fx * 0.75 * a.s, a.face[1] + fy * 0.75 * a.s, a.face[2] + 0.05]
    look = _off(c.sujet.face, -0.15 * c.sujet.s)
    return {"keys": [K(0, cam, look), K(1, [cam[0] + 0.15, cam[1] + 0.1 * fy, cam[2] - 0.05], look)],
            "lens": 30, "dof": True, "fstop": 3.2, "shake": 0.6}


def r_deux(c):       # les deux personnages dans le même cadre, étagés en profondeur (format vertical)
    if not c.autre:
        return None
    p, q = c.sujet.face, c.autre.face             # sujet au fond (de face), l'autre au premier plan, de trois quarts
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d
    sg = c.rnd.choice([-1, 1])
    nx, ny = -uy * sg, ux * sg
    cam = [q[0] + ux * 3.2 + nx * 2.2, q[1] + uy * 3.2 + ny * 2.2, q[2] + 0.9]
    m = [p[0] + (q[0] - p[0]) * 0.35, p[1] + (q[1] - p[1]) * 0.35, (p[2] + q[2]) / 2 - 0.5]
    cam2 = [cam[0] - ux * 0.5, cam[1] - uy * 0.5, cam[2]]
    return {"keys": [K(0, cam, m), K(1, cam2, m)], "lens": 26, "dof": False}


def r_insert(c):     # insert sur un objet (plaque « MAIRE » du pupitre)
    pu = c.scene.get("pupitre")
    if not pu:
        return None
    s = pu.s
    tgt = [pu.x, pu.y - 0.55 * s, 0.9 * s]
    cam = [pu.x + 0.5, pu.y - 2.8, 1.35]
    return {"keys": [K(0, cam, tgt), K(1, [cam[0] - 0.2, cam[1] + 0.5, cam[2]], tgt)], "lens": 50, "dof": True,
            "fstop": 2.4}


def r_foule(c):      # la foule face caméra, depuis la tribune
    fo = c.scene.get("foule")
    if not fo:
        return None
    look = [fo.x, fo.y - 0.6, 1.9]
    cam = [fo.x + 2.2, fo.y + 7.4, 4.6]
    return {"keys": [K(0, cam, look), K(1, [cam[0] - 1.2, cam[1] - 0.6, cam[2] - 0.3], look)], "lens": 30, "dof": False}


def r_dos(c):        # on suit le personnage de dos (travelling qui l'accompagne)
    p, f, s = c.sujet.face, c.sujet.front(), c.sujet.s
    cam = autour(p, f, -3.4 * s, 12, 0.5)
    cam2 = autour(p, f, -2.6 * s, 6, 0.4)
    return {"keys": [K(0, cam, _off(p, -0.3)), K(1, cam2, _off(p, -0.3))], "lens": 30, "dof": True, "fstop": 3.5,
            "check": False}


RECETTES = {"gros_plan": r_gros_plan, "tgp": r_tgp, "plan_moyen": r_plan_moyen, "centre": r_centre,
            "plein_pied": r_plein_pied, "symetrie": r_symetrie, "travelling": r_travelling,
            "contre_plongee": r_contre_plongee, "coffre": r_coffre, "plongee": r_plongee, "zenith": r_zenith,
            "creep": r_creep, "push_visage": r_push_visage, "crash": r_crash, "whip_gp": r_whip_gp,
            "vertigo": r_vertigo, "orbite": r_orbite, "drone": r_drone, "epaule": r_epaule, "pov": r_pov,
            "deux": r_deux, "insert": r_insert, "foule": r_foule, "dos": r_dos}
MOBILES = {"entree", "marche_parle", "suivi", "avance", "sortie"}     # plans qui suivent un déplacement
SANS_VISAGE = {"zenith", "drone", "insert", "foule", "dos", "deux"}     # pas besoin de voir le visage du sujet


# --------------------------------------------------------------------------- plans qui suivent un mouvement
def _hors_obstacles(pts, obs, sauf, marge=0.45) -> bool:
    """Aucun point dans un obstacle (ni juste au-dessus : une caméra qui frôle une tête la filme en plein cadre)."""
    for pt in pts:
        for ob in obs:
            if ob[1] in sauf:
                continue
            haut = [pt[0], pt[1], pt[2] - 1.4 * marge]
            if _dedans(haut, ob, marge):
                return False
    return True


def _vue_libre(c, l, obs, sauf) -> bool:
    for j in range(1, 12):
        u = 0.06 + 0.84 * j / 12
        pt = [c[i] + (l[i] - c[i]) * u for i in range(3)]
        if any(ob[1] not in sauf and _dedans(pt, ob) for ob in obs):
            return False
    return True


def r_suivi(c, mv, obs=(), couche=False):
    """Caméra qui accompagne un personnage en mouvement (marche, course, glissade, envol) : placée hors des
    personnages et du pupitre, du côté d'où l'on voit le mieux (essais successifs)."""
    (x0, y0, z0), (x1, y1, z1) = mv["p0"], mv["p1"]
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    sauf = {mv["id"]}
    if d < 0.3 and abs(z1 - z0) > 1:             # envol : caméra basse qui lève la tête
        f = c.sujet.front()
        choix = None
        for ang, dist, z in ((18, 9.0, 1.4), (-18, 9.0, 1.4), (50, 8.0, 1.5), (-50, 8.0, 1.5), (0, 12.0, 2.4),
                             (85, 7.0, 1.4), (-85, 7.0, 1.4)):
            cam = autour([x0, y0, 0.0], f, dist, ang, z)
            if not _hors_obstacles([cam], obs, sauf, 0.6):
                continue
            if _vue_libre(cam, [x0, y0, z0 + 1.0], obs, sauf):
                choix = cam
                break
            choix = choix or cam
        cam = choix or autour([x0, y0, 0.0], f, 9.0, 18, 1.4)
        return {"keys": [K(0, cam, [x0, y0, z0 + 1.6]), K(1, cam, [x1, y1, z1 + 1.2])], "lens": 26, "dof": False,
                "check": False}
    nx, ny = (-dy / d, dx / d) if d else (0, -1)
    if ny > 0:
        nx, ny = -nx, -ny
    hz, lz = (1.5, 0.5) if couche else (2.6, 1.9)
    if couche and d > 0.3:
        x0, y0, x1, y1 = x0 + 0.9 * dx / d, y0 + 0.9 * dy / d, x1 + 0.9 * dx / d, y1 + 0.9 * dy / d
    meilleur, score_min = None, 99
    for sg, off, dz in ((1, 6.0, 0.0), (1, 7.5, 0.4), (1, 4.8, -0.3), (-1, 6.0, 0.0), (1, 9.0, 1.0),
                        (-1, 7.5, 0.4), (1, 6.0, 1.6), (1, 6.5, 2.8), (1, 8.5, 3.4), (-1, 9.0, 1.0)):
        a = [x0 + sg * nx * off - dx * 0.15, y0 + sg * ny * off - dy * 0.15, hz + dz]
        b = [x1 + sg * nx * off + dx * 0.05, y1 + sg * ny * off + dy * 0.05, hz + dz]
        chemin = [[a[i] + (b[i] - a[i]) * u / 8 for i in range(3)] for u in range(9)]
        if not _hors_obstacles(chemin, obs, sauf, 1.0):      # jamais collée à quelqu'un
            continue
        la, lb = [x0 + dx * 0.1, y0 + dy * 0.1, lz], [x1, y1, lz]
        score = 0
        for u in (0.0, 0.5, 1.0):                             # le sujet doit rester visible tout le long
            c_ = [a[i] + (b[i] - a[i]) * u for i in range(3)]
            l_ = [la[i] + (lb[i] - la[i]) * u for i in range(3)]
            score += 0 if _vue_libre(c_, l_, obs, sauf) else (2 if u > 0 else 1)
        if score < score_min:
            meilleur, score_min = {"keys": [K(0, a, la), K(1, b, lb)], "lens": 28, "dof": False,
                                   "interp": "LINEAR", "check": False}, score
        if score == 0:
            break
    if meilleur:
        return meilleur
    a = [x0 + nx * 6.0, y0 + ny * 6.0, hz + 1.2]
    b = [x1 + nx * 6.0, y1 + ny * 6.0, hz + 1.2]
    return {"keys": [K(0, a, [x0, y0, lz]), K(1, b, [x1, y1, lz])], "lens": 28, "dof": False, "interp": "LINEAR",
            "check": False}


def _cam_a(pl: dict, u: float) -> list:
    """Position de la caméra à la fraction u du plan (interpolation entre les clés)."""
    ks = pl["keys"]
    if u <= ks[0]["t"]:
        return ks[0]["loc"]
    for k0, k1 in zip(ks, ks[1:]):
        if u <= k1["t"]:
            w = (u - k0["t"]) / max(1e-6, k1["t"] - k0["t"])
            return [k0["loc"][i] + (k1["loc"][i] - k0["loc"][i]) * w for i in range(3)]
    return ks[-1]["loc"]


def loin(pl: dict, sujet: "Perso | None", mobiles: list, a: float, b: float, marge: float = 1.3) -> bool:
    """La caméra reste à distance du sujet pendant tout le plan, même s'il marche vers elle (sinon elle finit
    dans sa tête)."""
    if not sujet or sujet.count:
        return True
    for j in range(7):
        u = j / 6
        o = deplace(sujet, mobiles, a + (b - a) * u)
        c = _cam_a(pl, u)
        if math.hypot(c[0] - o.x, c[1] - o.y) < marge * o.s and c[2] < o.z0 + 3.4 * o.s:
            return False
    return True


def traverse(pl: dict, persos: dict, scene: dict, mobiles: list, a: float, b: float, n: int = 24) -> bool:
    """La caméra traverse-t-elle un obstacle (personnage, foule, pupitre, décor) à un instant du plan ?
    Les personnages sont pris là où ils sont à chaque instant (ils marchent)."""
    for j in range(n + 1):
        u = j / n
        t = a + (b - a) * u
        obs = obstacles({k: deplace(v, mobiles, t) for k, v in persos.items()}, scene)
        c = _cam_a(pl, u)
        if any(_dedans(c, ob, 0.25) for ob in obs):
            return True
    return False


def _cle_a(keys: list, t: float) -> dict:
    """Clé interpolée à l'instant t (fraction du plan d'origine) : position, visée, focale."""
    ks = sorted(keys, key=lambda k: k["t"])
    if t <= ks[0]["t"]:
        return dict(ks[0])
    for k0, k1 in zip(ks, ks[1:]):
        if t <= k1["t"]:
            w = (t - k0["t"]) / max(1e-6, k1["t"] - k0["t"])
            k = {"t": t, "loc": [k0["loc"][i] + (k1["loc"][i] - k0["loc"][i]) * w for i in range(3)],
                 "look": [k0["look"][i] + (k1["look"][i] - k0["look"][i]) * w for i in range(3)]}
            if "lens" in k0 or "lens" in k1:
                l0, l1 = k0.get("lens", k1.get("lens")), k1.get("lens", k0.get("lens"))
                k["lens"] = round(l0 + (l1 - l0) * w, 1)
            return k
    return dict(ks[-1])


def sous_cles(keys: list, a: float, b: float) -> list:
    """Les clés d'un plan entier (temps 0→1 sur tout le plan) réduites au morceau [a, b], remises en 0→1 :
    la caméra est, à chaque image, exactement là où le planificateur l'avait mise."""
    if b - a <= 1e-6:
        return [dict(_cle_a(keys, a), t=0.0), dict(_cle_a(keys, a), t=1.0)]
    out = [dict(_cle_a(keys, a), t=0.0)]
    out += [dict(k, t=round((k["t"] - a) / (b - a), 3)) for k in sorted(keys, key=lambda k: k["t"]) if a < k["t"] < b]
    out.append(dict(_cle_a(keys, b), t=1.0))
    for k in out:
        k["loc"] = [round(v, 3) for v in k["loc"]]
        k["look"] = [round(v, 3) for v in k["look"]]
    return out


def fixe(keys: list, t: float) -> list:
    """Caméra immobile à la position qu'avaient les clés à l'instant t."""
    k = _cle_a(keys, t)
    k["loc"] = [round(v, 3) for v in k["loc"]]
    k["look"] = [round(v, 3) for v in k["look"]]
    return [dict(k, t=0.0), dict(k, t=1.0)]


def degager(pl: dict, persos: dict, scene: dict, mobiles: list, a: float, b: float) -> dict:
    """Caméra fixe prise dans un obstacle (le planificateur l'a mise au milieu de la foule) : on la monte
    au-dessus des têtes ou on l'avance vers ce qu'elle regarde, jusqu'à ce qu'elle soit libre."""
    k = pl["keys"][0]
    c, l = k["loc"], k["look"]
    d = [l[i] - c[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d)) or 1.0
    for avance in (0.0, 0.8, 1.6, 2.4):
        for dz in (0.0, 0.6, 1.2, 1.8, 2.4):
            if avance >= n - 1.2:
                continue
            c2 = [round(c[i] + d[i] / n * avance, 3) for i in range(2)] + [round(c[2] + d[2] / n * avance + dz, 3)]
            essai = {**pl, "keys": [dict(kk, loc=c2) for kk in pl["keys"]]}
            if not traverse(essai, persos, scene, mobiles, a, b):
                return essai
    return pl


def cale(pl: dict, mv: dict, a: float, b: float) -> dict:
    """Recale les clés d'un plan qui suit un déplacement sur le temps réel du déplacement : la caméra attend
    le départ, bouge au même rythme que le personnage, puis s'arrête avec lui."""
    if b - a <= 1e-6:
        return pl
    ta = min(1.0, max(0.0, (mv["a"] - a) / (b - a)))
    tb = min(1.0, max(0.0, (mv["b"] - a) / (b - a)))
    if tb - ta < 0.05 or (ta < 0.01 and tb > 0.99):
        return pl
    keys = [dict(k, t=round(ta + k["t"] * (tb - ta), 3)) for k in pl["keys"]]
    if ta >= 0.01:
        keys = [dict(keys[0], t=0.0)] + keys
    if tb <= 0.99:
        keys = keys + [dict(keys[-1], t=1.0)]
    return {**pl, "keys": keys}


def r_marche_parle(c, mv):
    """Le personnage marche vers la caméra en parlant ; la caméra recule au même pas."""
    (x0, y0, _), (x1, y1, _) = mv["p0"], mv["p1"]
    z = c.sujet.face[2]
    return {"keys": [K(0, [x0 + 0.5, y0 - 3.4, z + 0.15], [x0, y0, z - 0.15]),
                     K(1, [x1 + 0.5, y1 - 3.4, z + 0.15], [x1, y1, z - 0.15])],
            "lens": 40, "dof": True, "fstop": 2.8, "interp": "LINEAR", "check": False}


def r_avance(c, mv, cible, recul=2.4, dz=0.65):
    """Le héros avance vers le maire : caméra derrière son épaule, qui avance avec lui, le maire en face
    (recul / hauteur réglables : plus près ou au-dessus des têtes quand la foule est juste derrière)."""
    (x0, y0, _), (x1, y1, _) = mv["p0"], mv["p1"]
    fx, fy = c.sujet.front()
    z = c.sujet.face[2]
    look = _off(cible.face, -0.2 * cible.s)
    sg = c.rnd.choice([-1, 1])
    a = [x0 - fx * recul - 1.05 * fy * sg, y0 - fy * recul + 1.05 * fx * sg, z + dz]
    b = [x1 - fx * recul - 1.05 * fy * sg, y1 - fy * recul + 1.05 * fx * sg, z + dz]
    return {"keys": [K(0, a, look), K(1, b, look)], "lens": 32, "dof": True, "fstop": 3.5, "interp": "LINEAR",
            "check": False}


def r_entree(c, mv):
    """Plan fixe assez large pour voir le personnage entrer dans le champ et arriver à sa marque."""
    (x0, y0, _), (x1, y1, _) = mv["p0"], mv["p1"]
    z = c.sujet.face[2]
    mx, my = x1 + (x0 - x1) * 0.35, y1 + (y0 - y1) * 0.35
    fx, fy = c.sujet.front()                      # en face de la marque d'arrivée, plus haut (par-dessus un pupitre)
    cam = [mx + fx * 8.0 + 0.3, my + fy * 8.0, z + 1.4]
    return {"keys": [K(0, cam, [mx, my, z - 0.9]), K(1, [cam[0] - (x0 - x1) * 0.15, cam[1] - fy * 0.6, cam[2]],
                                                          [x1, y1, z - 0.8])],
            "lens": 30, "dof": False, "check": False}


# --------------------------------------------------------------------------- temps forts
def _plain(t: str) -> str:
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(ch) != "Mn")


def beat_of(text: str, events: list, carte: str | None) -> str:
    low = _plain(text)
    if "le pire" in low or "catastrophe" in low:
        return "pire"
    if "sauf moi" in low or "j'avais un plan" in low or re.search(r"\balors je\b", low):
        return "heros"
    if carte == "compteur":
        return "compteur"
    if any(e.get("type") in ("explosion", "move") or (e.get("type") == "walk") for e in events):
        return "action"
    if low.startswith("pourquoi"):
        return "question"
    return "neutre"


# --------------------------------------------------------------------------- mise en scène d'un épisode
def _decoupe(d: float, st: dict, rnd) -> list:
    """Bornes (fractions) des plans d'une phrase de d secondes."""
    k = max(1, min(st["max"], int(d / (st["min"] * 1.5))))
    if k == 1:
        return [0.0, 1.0]
    w = [1.25] + [1.0] * (k - 1)                  # le 1er plan installe : un peu plus long
    w = [x * rnd.uniform(0.85, 1.15) for x in w]
    tot = sum(w)
    b, acc = [0.0], 0.0
    for x in w[:-1]:
        acc += x / tot
        b.append(round(acc, 3))
    b.append(1.0)
    return b


def _mvt(ev, objs, persos, d) -> dict | None:
    """Trajectoire d'un déplacement (événement walk ou move) en fractions du plan."""
    o = persos.get(ev["target"]) or (Perso(objs[ev["target"]]) if ev["target"] in objs else None)
    if not o:
        return None
    x, y, z = o.x, o.y, (o.face[2] - 0.6 if o.count is None else 1.8)
    if ev["type"] == "walk":
        if ev.get("from"):
            p0, p1 = [x + ev["from"][0], y + ev["from"][1], z], [x, y, z]
        else:
            by = ev.get("by", [0, 3])
            p0, p1 = [x, y, z], [x + by[0], y + by[1], z]
    elif ev["type"] == "move":
        p0, p1 = [x, y, z], [ev["to"][0], ev["to"][1], ev["to"][2] + 1.0]
    else:
        return None
    a = float(ev.get("at", 0.0))
    b = min(1.0, a + float(ev.get("dur", 1.0)) / max(0.3, d))
    return {"id": ev["target"], "p0": p0, "p1": p1, "a": a, "b": b, "type": ev["type"], "run": bool(ev.get("run")),
            "from": bool(ev.get("from")), "turn": ev.get("turn", True), "end_rot": ev.get("end_rot")}


def deplace(o: "Perso", mobiles: list, t: float) -> "Perso":
    """Le personnage où il est à l'instant t (fraction du plan), après ses déplacements, orienté comme il faut."""
    mv = sorted((m for m in mobiles if m["id"] == o.id and m["type"] == "walk"), key=lambda m: m["a"])
    if not mv:
        return o
    c = copy.copy(o)
    for m in mv:
        u = 1.0 if m["b"] <= m["a"] else min(1.0, max(0.0, (t - m["a"]) / (m["b"] - m["a"])))
        if m["from"]:
            c.x = m["p0"][0] + (m["p1"][0] - m["p0"][0]) * u
            c.y = m["p0"][1] + (m["p1"][1] - m["p0"][1]) * u
        elif u > 0:
            dx, dy = m["p1"][0] - m["p0"][0], m["p1"][1] - m["p0"][1]
            c.x, c.y = c.x + dx * u, c.y + dy * u
            if m.get("turn", True) and math.hypot(dx, dy) > 0.2:
                c.rot = m["end_rot"] if m.get("end_rot") is not None else math.degrees(math.atan2(dx, -dy))
    return c


def _sur_plan(mv, a, b):
    """Morceau d'une trajectoire visible pendant le plan [a, b] (positions de début et de fin)."""
    def at(t):
        if mv["b"] <= mv["a"]:
            return mv["p1"]
        u = min(1.0, max(0.0, (t - mv["a"]) / (mv["b"] - mv["a"])))
        return [mv["p0"][i] + (mv["p1"][i] - mv["p0"][i]) * u for i in range(3)]
    return {**mv, "p0": at(a), "p1": at(b)}


def appliquer(ep: dict, tl: dict, log=print) -> dict:
    """Épisode mis en scène : plans multiples (« plans » de chaque plan du job) + déplacements des personnages
    (événements ajoutés) + ep['realisation'] (style, raccords, pas, bruitages) pour le son et les effets."""
    if not ep.get("format_v6") or config.get("REALISATION") == "false":
        return ep
    ep = copy.deepcopy(ep)
    style_nom = choisir_style(ep)
    st = STYLES[style_nom]
    rnd = random.Random("real-" + ep["id"])
    durs = {s["id"]: s["dur"] for s in tl["shots"]}
    starts = {s["id"]: s["start"] for s in tl["shots"]}
    segs = {s["id"]: s["text"] for s in ep.get("narration_segments", [])}
    objs = {x["id"]: x for x in ep.get("extra_set", []) if isinstance(x, dict) and x.get("id")}
    bulles = {b.get("shot") for b in ep.get("bubbles", [])}
    stills = {s.get("shot"): s.get("at", 0.5) for s in ep.get("stills", []) if s.get("shot")}
    cartes = {c.get("scene"): c.get("style") for c in ep.get("cartes", [])}
    events = ep.setdefault("events", [])
    meta = {"style": style_nom, "ref": st["ref"], "musique": st["musique"], "raccords": [], "plans": 0,
            "jeu": []}
    shots = ep["scenes"]
    maire_entre = False
    n_plans = 0
    quota = {"whip": 0, "crash": 0}
    for idx, sh in enumerate(shots):
        sid = sh["id"]
        if sid not in durs:
            continue
        d = durs[sid]
        if idx == 0 or idx == len(shots) - 1 or sid in bulles or not sh.get("narration_ids") \
                or ep.get("format_histoire"):     # format histoire : un plan tenu par réplique (pas de rafale)
            n_plans += 1
            continue
        scene_id = re.sub(r"[a-h]$", "", sid)
        r2 = random.Random(f"{ep['id']}-{sid}-{style_nom}")
        persos = {k: Perso(v) for k, v in objs.items() if k.startswith(scene_id + "_")
                  and v.get("type") in ("char", "crowd")}
        heros = persos.get(f"{scene_id}_hero")
        maire = persos.get(f"{scene_id}_maire")
        foule = persos.get(f"{scene_id}_foule")
        passants = [persos[k] for k in (f"{scene_id}_b", f"{scene_id}_c") if k in persos]
        scene = {"pupitre": Perso(objs[f"{scene_id}_pupitre"]) if f"{scene_id}_pupitre" in objs else None,
                 "foule": foule,
                 "decor": [v for k, v in objs.items() if k.startswith(scene_id + "_") and v.get("at")
                           and v.get("type") not in ("char", "crowd", "tribune", "lift_tribune")]}
        if not heros:
            n_plans += 1
            continue
        evs = [e for e in events if e.get("shot") == sid]
        text = " ".join(segs.get(n, "") for n in sh.get("narration_ids", []))
        beat = beat_of(text, evs, cartes.get(scene_id))
        bornes = _decoupe(d, st, r2)
        k = len(bornes) - 1
        # ---- jeu des personnages (nouveaux déplacements), selon la scène et le temps fort
        nouveaux = []
        a1 = bornes[1]
        if not any(e.get("type") in ("walk", "move") for e in evs):
            if maire and not maire_entre and beat in ("question", "neutre", "pire") and r2.random() < 0.85:
                sg = r2.choice([-1, 1])
                nouveaux.append({"type": "walk", "target": maire.id, "shot": sid, "at": 0.0,
                                 "dur": round(min(1.3, 0.8 * a1 * d), 2), "from": [4.5 * sg, 0.4]})
                maire_entre = True
                meta["jeu"].append(f"{sid}: entrée du maire")
            elif maire and k >= 2 and r2.random() < 0.35:
                nouveaux.append({"type": "walk", "target": heros.id, "shot": sid, "at": round(bornes[1] + 0.02, 3),
                                 "dur": round(min(1.2, (bornes[2] - bornes[1]) * d * 0.9), 2), "by": [0.3, 1.3],
                                 "end_rot": heros.rot})
                meta["jeu"].append(f"{sid}: le héros avance vers le maire")
            elif not maire and beat == "heros" and k >= 2:
                nouveaux.append({"type": "walk", "target": heros.id, "shot": sid,
                                 "at": round(bornes[-2] + (1 - bornes[-2]) * 0.35, 3), "dur": 1.0,
                                 "by": [r2.choice([-7, 7]), -1.0], "run": True})
                meta["jeu"].append(f"{sid}: le héros part en courant")
            elif not maire and r2.random() < 0.3:
                sg = r2.choice([-1, 1])
                nouveaux.append({"type": "walk", "target": heros.id, "shot": sid, "at": 0.0,
                                 "dur": round(min(1.1, 0.75 * a1 * d), 2), "from": [3.8 * sg, 0.8]})
                meta["jeu"].append(f"{sid}: le héros entre dans le champ")
            elif not maire and r2.random() < 0.35 and a1 * d >= 1.3:
                nouveaux.append({"type": "walk", "target": heros.id, "shot": sid, "at": 0.0,
                                 "dur": round(a1 * d, 2), "by": [0.0, -1.6]})
                meta["jeu"].append(f"{sid}: le héros marche en parlant")
        if passants and r2.random() < 0.55:          # la ville vit : un passant traverse derrière
            pa = r2.choice(passants)
            sg = r2.choice([-1, 1])
            nouveaux.append({"type": "walk", "target": pa.id, "shot": sid, "at": round(r2.uniform(0.0, 0.3), 2),
                             "dur": round(r2.uniform(2.2, 3.0), 2), "by": [7.5 * sg, 0.6], "run": r2.random() < 0.2})
        if foule and maire and beat in ("pire", "compteur", "neutre") and r2.random() < 0.5:
            nouveaux.append({"type": "gesture", "target": foule.id, "kind":
                             {"pire": "panic", "compteur": "cheer"}.get(beat, r2.choice(["shake", "jump", "clap"])),
                             "shot": sid, "at": round(bornes[min(1, k - 1)] + 0.02, 3), "until": round(min(1.0, bornes[min(2, k)] + 0.1), 3)})
        if not maire and k >= 2 and r2.random() < 0.3 and beat not in ("heros",):
            nouveaux.append({"type": "gesture", "target": heros.id, "kind": r2.choice(["look_l", "look_r"]),
                             "shot": sid, "at": round(bornes[1] + 0.03, 3), "until": round(bornes[2] - 0.03, 3)})
        events.extend(nouveaux)
        evs = evs + nouveaux
        mobiles = [m for m in (_mvt(e, objs, persos, d) for e in evs if e.get("type") in ("walk", "move")) if m]
        # ---- découpage : une recette par plan
        plans = []
        for i in range(k):
            a, b = bornes[i], bornes[i + 1]
            pd = (b - a) * d
            # sujet du plan : le maire parle, le héros réagit, la foule, un passant…
            if maire and beat == "heros":
                roles = [(heros, maire), (maire, heros), (heros, maire), ("foule", None)]
            elif maire:
                roles = [(maire, heros), (heros, maire), (maire, heros), ("foule", None)]
            else:
                roles = [(heros, passants[0] if passants else None), (heros, None),
                         (passants[i % len(passants)] if passants else heros, heros), (heros, None)]
            sujet, autre = roles[i % len(roles)]
            tm = a + 0.5 * (b - a)                 # chacun là où il est au milieu du plan
            tombes = {e["target"] for e in evs if e.get("type") == "gesture" and e.get("kind") == "fall"
                      and e.get("at", 0) < tm}

            def la(o):
                if not isinstance(o, Perso):
                    return o
                o = deplace(o, mobiles, tm)
                if o.id in tombes:
                    o = copy.copy(o)
                    o.couche = True
                    fx_, fy_ = o.front()
                    o.x, o.y = o.x + 0.9 * fx_, o.y + 0.9 * fy_     # milieu du corps allongé
                return o
            sujet, autre, heros_t = la(sujet), la(autre), la(heros)
            maire_t = la(maire) if maire else None
            passants_t = [la(x) for x in passants]
            obs = obstacles({k: deplace(v, mobiles, tm) for k, v in persos.items()}, scene)
            ctx = Ctx(sujet if sujet != "foule" else heros_t, autre, scene, r2, pd, st, beat)
            pl, nom = None, None
            sujet_id = sujet.id if isinstance(sujet, Perso) else ""
            mv = next((m for m in mobiles if m["a"] < b - 0.05 and m["b"] > a + 0.05
                       and (m["id"] in (heros.id, maire.id if maire else "", sujet_id) or m["type"] == "move")), None)
            if mv:
                vu = _sur_plan(mv, a, b)
                cible = persos.get(mv["id"]) or heros
                ctx.sujet = cible
                dx_, dy_ = vu["p1"][0] - vu["p0"][0], vu["p1"][1] - vu["p0"][1]
                pl, nom = None, "suivi"
                if mv["from"] and mv["a"] < a + 0.05:
                    pl, nom = r_entree(ctx, vu), "entree"
                elif mv["run"] and mv["id"] == heros.id:      # il sort du cadre en courant : le cadre ne bouge pas
                    ctx.sujet = Perso({"id": heros.id, "at": vu["p0"][:2], "rot": heros.rot})
                    pl, nom = r_plein_pied(ctx), "sortie"
                    pl = {**pl, "keys": [dict(kk, loc=pl["keys"][0]["loc"], look=pl["keys"][0]["look"])
                                         for kk in pl["keys"]]}
                elif mv["id"] == heros.id and maire:
                    for recul, dz in ((2.4, 0.65), (1.7, 0.85), (2.2, 1.7), (1.5, 1.9)):
                        pl, nom = cale(r_avance(ctx, vu, maire, recul, dz), mv, a, b), "avance"
                        if not traverse(pl, persos, scene, mobiles, a, b):
                            break
                        pl = None
                elif mv["id"] == heros.id and not maire and dy_ < -0.5 and abs(dx_) < 0.5:
                    pl, nom = r_marche_parle(ctx, vu), "marche_parle"
                if pl is None or nom == "marche_parle" and traverse(cale(pl, mv, a, b), persos, scene, mobiles, a, b):
                    pl = None
                if pl is None or nom == "suivi":
                    couche = any(e.get("type") == "gesture" and e.get("kind") == "fall" and e.get("target") == mv["id"]
                                 and e.get("at", 0) < b and e.get("until", 1) > a for e in evs)
                    pl, nom = r_suivi(ctx, vu, obs, couche), "suivi"
                if nom not in ("sortie", "avance"):
                    pl = cale(pl, mv, a, b)
            elif sujet == "foule" and r_foule(ctx) and degage(r_foule(ctx), obs, {foule.id}):
                pl, nom = r_foule(ctx), "foule"
            else:
                if i == 0:
                    liste = st.get(beat) if beat in ("pire", "heros") else st["ouverture"]
                    if beat == "compteur":
                        liste = ["zenith", "drone"]
                else:
                    liste = list(st["couverture"])
                    if beat in ("pire", "heros") and i == k - 1:
                        liste = st[beat]
                if getattr(ctx.sujet, "couche", False):
                    liste = ["zenith", "plongee"]
                for _ in range(6):
                    nom = r2.choice(liste)
                    if nom == "reaction":
                        if maire:
                            ctx.sujet, ctx.autre = heros_t, maire_t
                            nom = r2.choice(["gros_plan", "tgp", "push_visage"])
                        elif passants_t:
                            ctx.sujet, ctx.autre = r2.choice(passants_t), heros_t
                            nom = "gros_plan"
                        else:
                            nom = "gros_plan"
                    if plans and nom == plans[-1].get("recette"):
                        continue
                    pl = RECETTES[nom](ctx)
                    sauf = {ctx.sujet.id} | ({ctx.autre.id} if ctx.autre and nom == "epaule" else set())
                    if nom == "foule" and foule:
                        sauf.add(foule.id)
                    if pl and (nom in SANS_VISAGE or devant(ctx.sujet, pl["keys"][0]["loc"])) \
                            and degage(pl, obs, sauf) and loin(pl, persos.get(ctx.sujet.id), mobiles, a, b) \
                            and not traverse(pl, persos, scene, mobiles, a, b):
                        break
                    pl = None
                if not pl:                         # secours : gros plan, puis plan moyen, puis le cadrage d'origine
                    ctx.sujet = sujet if sujet != "foule" else heros_t
                    for nom in ("gros_plan", "plan_moyen", "push_visage"):
                        pl = RECETTES[nom](ctx)
                        if degage(pl, obs, {ctx.sujet.id}) and loin(pl, persos.get(ctx.sujet.id), mobiles, a, b) \
                                and not traverse(pl, persos, scene, mobiles, a, b):
                            break
                    else:                          # cadrage du planificateur, au temps exact de ce morceau
                        nom, pl = "origine", {"keys": sous_cles(sh["keys"], a, b), "lens": sh.get("lens", 30),
                                              "dof": sh.get("dof", True), "fstop": sh.get("fstop", 2.8)}
                        if traverse(pl, persos, scene, mobiles, a, b):
                            pl["keys"] = fixe(sh["keys"], (a + b) / 2)
                            pl = degager(pl, persos, scene, mobiles, a, b)
            pl = dict(pl)
            pl.update(a=round(a, 3), b=round(b, 3), recette=nom)
            if st["shake"] and "shake" not in pl:
                pl["shake"] = st["shake"]
            if beat in ("pire", "action") and st["dutch"] and r2.random() < st["dutch"] and nom not in ("zenith", "drone"):
                pl["dutch"] = r2.choice([-14, -10, 10, 14])
            if i > 0 and "entree" not in pl and nom not in MOBILES and quota["whip"] + quota["crash"] < 12:
                x = r2.random()
                if (x < st["whip"] and quota["whip"] >= 7) or (st["whip"] <= x < st["whip"] + st["crash"] and quota["crash"] >= 5):
                    x = 1.0                        # pas trop d'effets : au-delà, simple coupe
                if x < st["whip"]:
                    pl["entree"] = "whip"
                    k0 = pl["keys"][0]
                    lk = k0["look"]
                    sg = r2.choice([-1, 1])
                    pl["keys"] = [K(0, k0["loc"], [lk[0] + 4.5 * sg, lk[1], lk[2]], k0.get("lens"))] + \
                        [dict(kk, t=round(0.1 + 0.9 * kk["t"], 3)) for kk in pl["keys"]]
                elif x < st["whip"] + st["crash"] and nom not in ("crash",):
                    pl["entree"] = "crash"
                    k0 = pl["keys"][0]
                    l1 = pl.get("lens", 35)
                    pl["keys"] = [dict(k0, lens=max(18, int(l1 * 0.45)))] + \
                        [dict(kk, t=round(0.12 + 0.88 * kk["t"], 3), lens=kk.get("lens", l1)) for kk in pl["keys"]]
            if pl.get("entree") in quota:
                quota[pl["entree"]] += 1
            plans.append(pl)
            if i > 0:
                meta["raccords"].append({"t": round(starts[sid] + a * d, 3), "type": pl.get("entree", "cut"),
                                         "recette": nom})
        if sid in stills:                         # couverture : l'image choisie garde le cadrage du planificateur
            at = stills[sid]
            for pl in plans:
                if pl["a"] <= at < pl["b"]:
                    for key in ("dutch", "shake", "entree"):
                        pl.pop(key, None)
                    pl.update(keys=sous_cles(sh["keys"], pl["a"], pl["b"]), lens=sh.get("lens", 30),
                              dof=sh.get("dof", True), fstop=sh.get("fstop", 2.8), recette="couverture")
                    pl.pop("interp", None)
                    if traverse(pl, persos, scene, mobiles, pl["a"], pl["b"]):
                        pl["keys"] = fixe(sh["keys"], at)
                        pl.update(degager(pl, persos, scene, mobiles, pl["a"], pl["b"]))
        for pl in plans:
            pl.pop("check", None)
        sh["plans"] = plans
        n_plans += len(plans)
    meta["plans"] = n_plans
    meta["pas"] = pas(ep, tl)
    ep["realisation"] = meta
    meta["bruitages"] = bruitages(ep, tl)
    log(f"[réalisation] style « {style_nom} » ({st['ref']}) : {n_plans} plans pour {len(shots)} phrases, "
        f"{len(meta['raccords'])} raccords, {len(meta['jeu'])} jeux de scène, {len(meta['pas'])} pas")
    return ep


# --------------------------------------------------------------------------- repères pour le son
def _t(ev, starts, durs) -> float | None:
    if ev.get("shot") not in starts:
        return None
    return starts[ev["shot"]] + float(ev.get("at", 0.0)) * durs[ev["shot"]]


def pas(ep: dict, tl: dict) -> list:
    """Instants des pas (marches, courses, foule) pour la piste de bruitages : [t, genre, gain]."""
    starts = {s["id"]: s["start"] for s in tl["shots"]}
    durs = {s["id"]: s["dur"] for s in tl["shots"]}
    out = []
    for ev in ep.get("events", []):
        if ev.get("type") != "walk":
            continue
        t0 = _t(ev, starts, durs)
        if t0 is None:
            continue
        run = bool(ev.get("run"))
        foule = "foule" in ev["target"] or "manif" in ev["target"]
        step = 1 / (2 * (2.6 if run else 1.6))
        n = int(float(ev.get("dur", 3.0)) / step)
        g = 0.55 if foule else (0.8 if run else 0.6)
        for i in range(n + 1):
            out.append([round(t0 + i * step, 3), "foule" if foule else ("course" if run else "pas"), g])
    return sorted(out)


def bruitages(ep: dict, tl: dict) -> list:
    """Bruitages synchronisés aux actions : [t, genre]. Les explosions ont déjà leur boum (audio.boom_cues)."""
    starts = {s["id"]: s["start"] for s in tl["shots"]}
    durs = {s["id"]: s["dur"] for s in tl["shots"]}
    out = []
    kinds = {"jump": "saut", "cheer": "acclamation", "clap": "applaudissements", "fall": "chute", "spin": "toupie",
             "panic": "panique", "facepalm": "claque", "shake": "murmure", "arms_up": "acclamation"}
    if ep.get("format_histoire"):          # gestes de comédie : pas une acclamation à chaque bras levé
        for x in ("arms_up", "jump", "shake"):
            kinds.pop(x)
    for ev in ep.get("events", []):
        t0 = _t(ev, starts, durs)
        if t0 is None:
            continue
        if ev.get("type") == "gesture" and ev.get("kind") in kinds:
            genre = kinds[ev["kind"]]
            if "foule" in ev.get("target", "") and genre in ("saut", "murmure", "panique"):
                genre = "foule_" + genre
            out.append([round(t0, 3), genre])
        elif ev.get("type") == "move":
            if not ev.get("muet"):
                out.append([round(t0, 3), "envol"])
        elif ev.get("type") in ("tape", "toc"):       # le balai au plafond : un « toc » par coup, calé sur l'image
            for j in range(int(ev.get("coups", 3))):
                out.append([round(t0 + j * float(ev.get("pas", 0.26)), 3), "toc"])
        elif ev.get("type") == "sortie":       # clignotant : tic… tac… (10 images chacun), puis la voiture démarre
            fin = _t(dict(ev, at=ev.get("until", 1.0)), starts, durs)
            for j in range(int((fin - t0) * 3) + 1):
                out.append([round(t0 + j / 3, 3), "tac" if j % 2 else "tic"])
            out.append([round(_t(dict(ev, at=ev.get("part", 0.7)), starts, durs), 3), "demarre"])
        elif ev.get("type") == "drop" and ev.get("lourd"):
            out.append([round(max(0.0, t0 + float(ev.get("dur", 0.4)) - 0.28), 3), "chute"])
        elif ev.get("type") == "pluie":
            out.append([round(t0 + 0.15, 3), "froissement"])
        elif ev.get("type") == "confettis":
            out.append([round(t0, 3), "confettis"])
        elif ev.get("type") == "turn":
            out.append([round(t0, 3), "froissement"])
    for r in (ep.get("realisation") or {}).get("raccords", []):
        if r["type"] in ("whip", "crash"):
            out.append([r["t"], r["type"]])
    tocs = {tuple(x) for x in out if x[1] == "toc"}          # quatre balais ensemble : un seul coup, pas quatre fois plus fort
    return sorted([x for x in out if x[1] != "toc"] + [list(x) for x in tocs])
