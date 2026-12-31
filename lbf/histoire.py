"""Format « histoire » (20/12, retour du propriétaire : « ça va trop vide les vidéos, pk c tjrs le même scénario,
et ya tjrs un truc qui explose ») — modèle : les reels « une ville par candidat » racontés comme une série
(« Partie 3 : la grande panne »), où CHAQUE PLAN MONTRE CE QUE DIT LA VOIX.

Une réplique = une image (champ « image » du script) :
  fait            grand panneau « c'est arrivé en vrai » (titre, lignes, chiffre, source) — les vrais repères
  objet:<nom>     insert sur un objet qui illustre la phrase (boussole, urne, gâteau, dinde… blender/objets.py)
  lieu:<nom>      un lieu habité (rue, boulangerie, assemblée, plateau télé, école, chantier, place, réveillon…)
  perso           un habitant (qui="mamie", "boulanger"…), sa réplique dans une bulle
  maire           le maire (caricature du candidat) à sa tribune
  rival           le maire de la ville d'à côté (un autre candidat, sa vraie position)
  foule           la ville entière (pancartes)
  ville           plan aérien de la ville

v8 (21/12, « arrête de faire l'explosion tout le temps, on sait pas pourquoi elle est là ») :
  - une réplique de plus de 2,5 s est montrée sous 2 ou 3 angles (large, serré, contre-champ), jamais une image fixe ;
  - tout le monde JOUE : entrées, gestes, foule qui réagit, file qui avance, voitures qui traversent ;
  - « effet » fait arriver quelque chose d'énorme SANS explosion : tombe, pluie, envol, geant, course, confettis ;
  - « decor » d'épisode (noel, mairie) : les scènes d'intérieur se passent dans une vraie pièce.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("lbf_objets", Path(__file__).resolve().parents[1] / "blender" / "objets.py")
_OBJ = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_OBJ)
OBJETS = set(_OBJ.OBJETS) - {"fait", "salon", "table_noel", "dessous_table", "canape", "cabine", "tablee", "ticket"}
LIEUX = {"rue", "boulangerie", "guichet", "assemblee", "plateau_tv", "ecole", "chantier", "place", "reveillon", "canape", "ascenseur", "restaurant", "immeuble", "toit"}
SIMPLES = {"fait", "perso", "maire", "rival", "foule", "ville"}
EFFETS = {"tombe", "pluie", "envol", "geant", "course", "confettis", "secousse", "glisse", "surgit", "toc"}
DECORS = {"noel", "mairie", "ascenseur", "resto", "chambre", "toit", "hall"}
NUIT = {"chambre", "toit"}                            # ces décors se passent la nuit
GESTES = {"point", "wave", "cheer", "facepalm", "shrug", "jump", "fall", "spin", "bow", "nod", "shake", "clap",
          "arms_up", "cross_arms", "look_l", "look_r", "lean", "panic"}

# habitants récurrents (qui=…) : reconnaissables d'une vidéo à l'autre
QUI = {
    "mamie": {"hair": "chignon", "hair_color": "#D9D9D9", "glasses": True, "shirt": "#9B72CF", "pants": "#5B4A7A",
              "skin": "#F1C9A5", "iris": "bleu"},
    "papi": {"hair": "chauve_cotes", "hair_color": "#D9D9D9", "shirt": "#7A5C3E", "pants": "#4A3A2A", "skin": "#F1C9A5",
             "glasses": True},
    "petit_fils": {"hair": "herisse", "hair_color": "#1C1C1C", "shirt": "#F2B134", "pants": "#2B3A55", "skin": "#F1C9A5"},
    "tonton": {"hair": "chauve_cotes", "hair_color": "#6B4423", "shirt": "#C8102E", "pants": "#2B2B33", "skin": "#E8B98F",
               "beard": True, "beard_bas": True, "beard_color": "#6B4423"},
    "gendre": {"hair": "meche", "hair_color": "#3A2A1F", "suit": True, "shirt": "#22306B", "pants": "#22306B",
               "tie": "#F2B134", "skin": "#C68642"},
    "tante": {"hair": "long", "hair_color": "#B5542C", "shirt": "#2EC4B6", "pants": "#2B3A55", "skin": "#F1C9A5"},
    "boulanger": {"hair": "beret", "hair_color": "#FFFDF7", "shirt": "#FFFDF7", "pants": "#5B6068", "skin": "#E8B98F",
                  "beard": True, "beard_bas": True, "beard_color": "#3A2A1F"},
    "facteur": {"hair": "casquette", "hair_color": "#F2B134", "shirt": "#1B3A8C", "pants": "#1B2A4A", "skin": "#8D5524"},
    "agent": {"hair": "court", "hair_color": "#6B4423", "shirt": "#8FB8DE", "pants": "#2B3A55", "skin": "#E0AC7E",
              "glasses": True},
    "comptable": {"hair": "plaque", "hair_color": "#1C1C1C", "suit": True, "shirt": "#5B6068", "pants": "#3B3F46",
                  "tie": "#2ECC71", "glasses": True, "skin": "#F1C9A5"},
    "eleve": {"hair": "herisse", "hair_color": "#C9A15B", "shirt": "#EF6F6C", "pants": "#2B3A55", "skin": "#F1C9A5",
              "scale": 0.8},
    "breton": {"hair": "beret", "hair_color": "#1B2A4A", "shirt": "#1B2A4A", "pants": "#2B3A55", "skin": "#F1C9A5",
               "rayures": "#F4F1E8"},
    "papa": {"hair": "court", "hair_color": "#3A2A1F", "shirt": "#2F6B4F", "pants": "#6B5B47", "skin": "#F1C9A5", "glasses": True},       # pull vert, tyran du thermostat
    "maman": {"hair": "long", "hair_color": "#6B2A16", "shirt": "#F78FB3", "pants": "#F78FB3", "skin": "#F1C9A5"},     # en robe de chambre
    "reparateur": {"hair": "casquette", "hair_color": "#FF6A13", "shirt": "#2F4B7C", "pants": "#2F4B7C", "skin": "#E8B98F",
                   "beard": True, "beard_bas": True, "beard_color": "#3A2A1F"},
    "serveur": {"hair": "plaque", "hair_color": "#6B4423", "suit": True, "shirt": "#23262E", "pants": "#1C1C1C", "tie": "#C8102E",
                "skin": "#F1C9A5"},
    "touriste": {"hair": "casquette", "hair_color": "#FFFDF7", "shirt": "#F78FB3", "pants": "#E6C79C", "skin": "#F6D7B0",
                 "glasses": True},
}

# cadrage des inserts : hauteur visée, distance, hauteur caméra, focale
CADRE = {
    "boussole": (2.9, 6.6, 3.2, 35), "horloge": (3.6, 7.0, 3.6, 35), "ampoule": (3.2, 5.8, 3.3, 35),
    "bougies": (1.4, 4.6, 2.4, 35), "urne": (1.6, 5.0, 2.6, 35), "billets": (0.8, 5.4, 3.0, 32),
    "piece": (1.6, 4.8, 2.0, 35), "calendrier": (2.4, 5.4, 2.8, 35), "valise": (0.9, 4.6, 1.9, 32),
    "cartons": (1.1, 5.6, 2.3, 32), "fusee": (4.2, 11.0, 2.0, 30), "ovni": (4.4, 12.0, 1.8, 28),
    "tableau": (2.2, 6.4, 2.6, 30), "telephone": (2.2, 5.0, 2.4, 35), "caddie": (1.45, 5.6, 2.5, 33),
    "trophee": (1.5, 5.2, 2.1, 34), "micro": (1.9, 3.8, 2.3, 38), "travaux": (1.7, 6.8, 2.0, 30),
    "panneau_solaire": (1.0, 9.0, 4.6, 28), "eolienne": (7.0, 16.0, 2.2, 28), "centrale": (7.0, 26.0, 3.0, 30),
    "pylones": (6.0, 10.0, 2.0, 26), "plateau_tv": (2.0, 6.6, 2.4, 30), "hemicycle": (2.5, 6.0, 5.5, 24),
    "gateau": (1.5, 7.0, 2.4, 33), "dinde": (1.9, 8.6, 2.4, 32), "cartes": (1.9, 6.2, 2.2, 32),
    "vaisselle": (1.5, 6.4, 2.2, 32), "feu": (3.0, 7.4, 2.2, 32), "panneaux": (2.3, 7.4, 2.2, 30),
    "addition": (2.2, 7.0, 2.6, 30), "bureau": (1.5, 7.2, 2.4, 32),
    "viennoiserie": (1.6, 7.2, 2.3, 32), "fromage": (1.6, 7.4, 2.3, 32),
    "galette": (2.35, 8.0, 2.5, 32), "rond_point": (1.5, 11.0, 6.4, 30),
    "thermostat": (2.25, 7.9, 2.4, 32), "jeu": (1.55, 7.4, 3.3, 32), "papier_toilette": (2.05, 7.6, 2.4, 32),
    "part": (1.95, 7.6, 2.9, 32), "fourchette": (2.2, 7.8, 2.3, 32), "telecommande": (2.2, 7.4, 2.4, 32), "tele": (2.35, 9.6, 2.6, 31),
    "porte": (2.15, 8.6, 2.7, 31), "endive": (1.75, 7.2, 2.6, 32),
    "boite": (2.1, 7.6, 3.2, 32), "chou": (2.6, 8.4, 2.8, 32), "ascenseur": (2.6, 9.8, 2.7, 30), "boutons": (2.6, 7.6, 2.6, 32),
    "homard": (2.75, 9.2, 3.3, 32), "mot": (2.75, 8.4, 2.9, 32), "lustre": (2.35, 9.0, 3.0, 32), "balai": (2.7, 9.0, 3.0, 32),
}
FIGURANTS = {"bougies": 2, "panneau_solaire": 2, "valise": 1, "caddie": 1, "horloge": 2, "telephone": 2, "boussole": 2, "ovni": 4, "urne": 1,
             "travaux": 2, "panneaux": 2, "gateau": 2, "dinde": 2, "trophee": 2, "vaisselle": 1, "cartons": 1, "addition": 2, "feu": 2, "bureau": 1, "viennoiserie": 2, "fromage": 2, "galette": 2,
             "thermostat": 2, "jeu": 2, "papier_toilette": 2, "part": 2, "fourchette": 2, "telecommande": 2, "tele": 2, "porte": 0, "endive": 1, "boite": 2, "chou": 2, "ascenseur": 2, "boutons": 2, "homard": 2, "mot": 1, "lustre": 2, "balai": 1}
# objets qui portent un texte : les autres angles restent presque de face (toujours lisible)
TEXTE = {"tableau", "telephone", "calendrier", "gateau", "dinde", "cartes", "travaux", "trophee", "panneaux",
         "addition", "caddie", "piece", "boussole", "horloge", "plateau_tv", "billets", "bureau", "viennoiserie", "fromage", "galette", "rond_point",
         "thermostat", "jeu", "papier_toilette", "part", "tele", "telecommande", "boite", "chou", "ascenseur", "boutons", "homard", "porte", "mot", "balai"}
REACTION = {"choque": ["panic", "facepalm", "arms_up"], "colere": ["shake", "point", "arms_up"],
            "blase": ["shrug", "facepalm", "nod"], "content": ["cheer", "clap", "wave"], "fier": ["cross_arms", "nod"],
            "fatigue": ["lean", "facepalm"], "neutre": ["look_l", "shrug"], "dort": ["nod"],
            "sourire_pro": ["wave", "nod"], "parle": ["point", "shrug"], "parle_fier": ["point", "arms_up"]}


OUVERT = {x: f"parle_{x}" for x in ("colere", "choque", "fatigue", "blase", "content", "fier")}


def bouche(visage: str) -> str:
    """Le visage « bouche ouverte » qui garde l'émotion du personnage."""
    return OUVERT.get(visage, "parle")


def pyjama(q: str, city: str, balai: bool = True, look: dict | None = None) -> dict:
    """La tenue de nuit d'un habitant (rayée, haut et bas assortis) ; le maire garde son écharpe ; « balai » : il le tient à la main."""
    from .planner_v2 import MAYORS
    if q == "maire":
        d = {c: v for c, v in MAYORS[city].items() if c not in ("faces", "face", "scale", "suit", "tie")}
        d.setdefault("skin", "#E8B98F")
    else:
        d = dict(look or QUI.get(q) or {})
    if q in ("tonton", "tante", "maire", "papa"):
        d.update(rayures="#FFFDF7", pants=d.get("shirt", "#2F3A4F"))
    if balai:
        d["porte"] = "balai"
    return d


def valide(image: str) -> bool:
    k, _, a = str(image or "").partition(":")
    return (k in SIMPLES and not a) or (k == "objet" and a in OBJETS) or (k == "lieu" and a in LIEUX)


def nb_angles(mots: int, vues: int) -> int:
    """Combien d'angles pour une réplique : ~2,4 s chacun à 2,9 mots par seconde (la référence coupe toutes les 2,6 s)."""
    return max(1, min(vues, int(mots / 2.9 / 2.4 + 0.6)))


def _vue(x, y, z, az, d, h, lens, az2=None, d2=None, h2=None, z2=None, dx2=0.0, **kw):
    """Une prise de vue autour du point visé (x, y, z) : azimut en degrés (0 = de face), distance, hauteur caméra.
    Toujours en mouvement : par défaut la caméra s'approche de 11 %."""
    az2, d2 = az if az2 is None else az2, d * 0.89 if d2 is None else d2
    h2, z2 = h if h2 is None else h2, z if z2 is None else z2

    def loc(a, r, hh, dx):
        a = math.radians(a)
        return [round(x + dx + r * math.sin(a), 3), round(y - r * math.cos(a), 3), round(hh, 3)]
    return {"keys": [{"t": 0, "loc": loc(az, d, h, 0.0), "look": [x, y, z]},
                     {"t": 1, "loc": loc(az2, d2, h2, dx2), "look": [x + dx2, y, z2]}], "lens": lens, **kw}


def _tete(d, lens, haut=0.24, z=2.49):
    """Hauteur visée pour que la tête soit au tiers supérieur de l'image (le bas n'est jamais une route vide)."""
    return round(z - haut * d * 18.0 / lens, 3)


def _hauteur_fait(fc) -> float:
    """Hauteur du panneau de faits (même calcul que blender/objets.py:o_fait, largeur 5,2)."""
    rows = [(fc.get("titre"), 34, 0.62)] + [(t, 34, 0.42) for t in (fc.get("lignes") or [])[:3]] \
        + [(fc.get("chiffre"), 20, 1.05), (fc.get("detail"), 40, 0.36), (fc.get("source"), 40, 0.26)]
    return max(2.6, sum(1.45 * min(b, 4.7 / max(1, 0.7 * len(str(t)[:n]))) for t, n, b in rows if t) + 0.9)


def _portrait(x, y, az, d, lens, h=2.55, haut=0.24, ech=1.0, **kw):
    return _vue(x, y, _tete(d, lens, haut, 2.49 * ech), az, d, h * ech, lens, z2=_tete(d * 0.89, lens, haut, 2.49 * ech), **kw)


def scene(ctx: dict, sc: dict, k: int, cx: float, cy: float) -> None:
    """Pose le décor, le jeu et les prises de vue de la réplique k (plan « <scène>a », éléments « <scène>_… »)."""
    from .planner_v2 import MAYORS, _char, affiche
    city, rnd = ctx["city"], ctx["rnd"]
    extra, events, bubbles, badges, shots = ctx["extra"], ctx["events"], ctx["bubbles"], ctx["badges"], ctx["shots"]
    sid, pre = f"{sc['id']}a", sc["id"]
    image = sc.get("image") or "perso"
    kind, _, arg = image.partition(":")
    dof = True
    n_avant = len(extra)
    visage = (sc.get("visage") or "").strip() or None
    effet, _, effet_arg = str(sc.get("effet") or "").partition(":")
    decor = sc.get("decor") or ctx.get("decor")
    dedans = decor in DECORS and kind in ("perso", "objet", "maire") and arg not in (
        "eolienne", "centrale", "pylones", "fusee", "ovni", "panneau_solaire", "feu", "panneaux", "travaux", "hemicycle",
        "plateau_tv", "caddie", "rond_point")
    params = dict(sc.get("objet_params") or {})

    def joue(cible, geste, at=0.12, until=0.9):
        if geste in GESTES:
            events.append({"type": "gesture", "target": f"{pre}_{cible}", "kind": geste, "shot": sid, "at": at, "until": until})

    def reaction(v):
        return rnd.choice(REACTION.get(v or "neutre", ["shrug"]))

    def figurant(n, x, y, rot=0, faces=("blase",), geste=None, **kw):
        extra.append(_char(f"{pre}_f{n}", [x, y], rot, rnd, list(faces), **kw))
        joue(f"f{n}", geste or reaction(faces[0]), at=round(rnd.uniform(0.08, 0.35), 2), until=round(rnd.uniform(0.8, 0.97), 2))

    def parle(cible, repos, ouvert=None, at=0.05, until=0.9):
        ouvert = ouvert or bouche(repos)
        events.append({"type": "talk", "target": f"{pre}_{cible}", "rest": repos, "open": ouvert, "shot": sid,
                       "at": at, "until": until})

    def fond(n=4):
        """Derrière le sujet : la pièce (decor) ou la rue."""
        if dedans and decor == "ascenseur":     # dans la cabine : murs d'inox, l'étage affiché derrière
            extra.append({"type": "cabine", "id": f"{pre}_cabine", "at": [cx, cy + 1.0], "z": 0.1, "prof": 5.2, "larg": 6.6,
                          "texte": params.get("etage") or "1,5", **({"nuage": params["nuage"]} if params.get("nuage") else {})})
            return
        if dedans:
            extra.append({"type": "salon", "id": f"{pre}_salon", "at": [cx, cy + 0.6], "piece": decor,
                          **({"chez": params.get("chez") or sc.get("qui"), **({"trou": True} if arg == "lustre" else {})} if decor == "chambre" else {}),
                          **({"nuit": True} if params.get("nuit") else {})})
            return
        for i in range(n):
            side = -1 if i % 2 else 1
            kd = ("tree", "lamp", "flag", "bench")[i % 4]
            d = {"type": kd, "id": f"{pre}_deco{i}", "at": [round(cx + side * rnd.uniform(3.2, 6.5), 2),
                                                            round(cy + rnd.uniform(4.5, 8.5), 2)]}
            if kd == "tree":
                d.update(height=round(rnd.uniform(3.5, 5.5), 1), color=rnd.choice(["#4FA35A", "#6BBF59", "#3E8E4F"]))
            extra.append(d)

    def curieux(haut, milieu="f9"):
        """Des habitants (et le maire) passent la tête au-dessus d'un panneau ou d'un tableau : jamais un texte tout seul."""
        qui_ = [("f7", -1.75), ("f8", 1.75), (milieu, 0.0)]
        humeurs = rnd.sample(["choque", "blase", "colere", "content", "fatigue"], 3)
        for (nom_, x_), h_ in zip(qui_, humeurs):
            dc = _char(f"{pre}_{nom_}", [x_, 0.75, round(haut - (1.95 if nom_ == "maire" else 2.08), 2)], 0, rnd, [h_, bouche(h_)])
            if nom_ == "maire":
                dc.update({c_: v_ for c_, v_ in MAYORS[city].items() if c_ not in ("faces", "face", "at", "id", "type")})
                dc["skin"] = MAYORS[city].get("skin", "#E8B98F")       # jamais tirée au hasard : c'est le maire, le même partout
            dc["parent"] = principal
            extra.append(dc)
            joue(nom_, rnd.choice(["look_l", "look_r", "nod", "shake", "lean"]), at=round(rnd.uniform(0.15, 0.4), 2), until=0.95)
        parle(qui_[k % 3][0], humeurs[k % 3], at=0.3)

    principal = None                # l'élément qui tombe ou s'envole (effet)
    if kind == "fait":
        fc = sc.get("fait_carte") or {}
        extra.append({"type": "fait", "id": f"{pre}_fait", "at": [cx, cy + 1.0], **{k_: fc[k_] for k_ in
                      ("titre", "lignes", "chiffre", "detail", "source", "bg", "accent") if fc.get(k_)}})
        principal = f"{pre}_fait"
        fond(4)
        curieux(1.6 + _hauteur_fait(fc) + 0.15, "maire" if city in MAYORS else "f9")
        events.append({"type": "drop", "target": principal, "shot": sid, "at": 0.0, "height": 7.0, "dur": 0.26})
        # le panneau s'abat, puis on s'approche en biais : le chiffre reste entier dans le cadre
        vues = [_vue(cx, cy + 1.0, 2.6, 0, 7.8, 3.0, 24, d2=7.0),
                _vue(cx, cy + 1.0, 2.75, -17, 7.1, 1.9, 24, az2=-10, d2=6.7)]
        dof = False
        badges.append({"text": fc.get("badge") or "C'EST ARRIVÉ EN VRAI", "shot": sid, "y": 1290})
    elif kind == "objet":
        principal = f"{pre}_obj"
        o = {"type": arg, "id": principal, "at": [cx, cy]}
        o.update({k_: v for k_, v in params.items() if k_ not in ("type", "id", "at")})
        if arg == "eolienne":       # un champ d'éoliennes, pas une seule
            for i, (dx, dy) in enumerate(((-6, 4), (3, 10), (11, 18))):
                extra.append({"type": "eolienne", "id": f"{pre}_obj{i}", "at": [cx + dx, cy + dy], "phase": i * 0.7})
            principal = None
        else:
            extra.append(o)
        z, d, cz, lens = CADRE.get(arg, (2.0, 5.5, 2.4, 33))
        if params.get("ecrin"):               # sous cloche : plus bas dans le cadre, l'étiquette du prix reste au-dessus des sous-titres
            z -= 0.5
        if params.get("trio"):                # trois assiettes côte à côte : plus large
            z, d, cz = 1.75, 9.4, 2.6
        if params.get("piste"):               # la traînée de miettes se voit d'en haut
            z, d, cz = 1.9, 9.6, 4.6
        if params.get("jardin"):              # le potager : plus large
            z, d, cz = 2.1, 9.6, 3.4
        if arg == "homard" and params.get("piste"):       # sous la table, au ras du sol
            z, d, cz = 2.0, 7.6, 1.75
        if arg == "homard" and (params.get("saladier") or effet == "surgit"):
            z, d, cz = 2.95, 10.4, 3.5
        if params.get("tas"):                 # le tiroir : on regarde dedans
            z, d, cz = 1.35, 8.4, 3.7
        if not shots and arg in ("calendrier", "tableau", "telephone"):    # 1er plan : le texte passe sous le titre
            z, d = z + 0.4, d * 1.25
        ecart = {"dinde": 2.7, "gateau": 2.45, "addition": 2.0, "feu": 1.6, "panneaux": 2.3, "horloge": 1.75, "telephone": 1.6, "boussole": 2.0, "bureau": 2.5, "viennoiserie": 2.6, "fromage": 2.6, "galette": 2.9,
                 "thermostat": 2.4, "jeu": 2.75, "papier_toilette": 2.35, "part": 2.75, "fourchette": 1.9, "telecommande": 1.85, "tele": 3.1, "endive": 2.0, "boite": 2.75, "chou": 2.6, "ascenseur": 2.55, "boutons": 2.35, "homard": 2.9, "porte": 2.0, "mot": 3.1, "lustre": 2.5, "balai": 1.9}.get(arg, 1.9)
        if sc.get("seul") and QUI.get(sc.get("qui")):      # un seul personnage à côté de l'objet (qui=, tenue possible)
            lk = dict(QUI[sc["qui"]], **({"tenue": params["tenue"]} if params.get("tenue") else {}))
            if arg == "thermostat":           # de dos, face au mur : on regarde avec lui
                figurant(0, cx - 1.6, cy - 1.7, rot=165, faces=[visage or "blase"], geste=sc.get("geste"), **lk)
            else:
                figurant(0, cx - ecart, cy + 0.5, rot=22, faces=[visage or "blase"], geste=sc.get("geste"), **lk)
        if arg == "homard" and effet == "surgit":          # le homard, à part : il sort du saladier (caché dans le socle avant)
            extra.append({"type": "homard", "id": f"{pre}_hom", "at": [cx, cy, -3.1], "seul": True})
            events.append({"type": "move", "target": f"{pre}_hom", "to": [cx, cy, 0.55], "shot": sid, "at": 0.04, "dur": 0.38})
        elif arg == "homard" and params.get("saladier"):
            extra.append({"type": "homard", "id": f"{pre}_hom", "at": [cx, cy, 0.55], "seul": True})
        for i in range(0 if sc.get("seul") or params.get("piste") else FIGURANTS.get(arg, 0)):
            side = -1 if i % 2 == 0 else 1
            figurant(i, cx + side * (ecart + 0.3 * i), cy + 0.7 + 0.4 * i, rot=-side * 20,
                     faces=[visage or rnd.choice(["choque", "blase", "content"])],
                     **(QUI[{"ascenseur": ("tonton", "comptable"), "resto": ("maman", "boulanger")}.get(decor, ("tonton", "tante"))[i % 2]]
                        if decor in ("ascenseur", "resto", "chambre", "toit", "hall") else {}))
        if arg == "tele" and params.get("maire"):       # le maire parle DANS la télé (l'écran est creux)
            md = dict(MAYORS[city])
            fm = params.get("visage_maire") or "sourire_pro"
            md["faces"] = [fm, bouche(fm)]
            extra.append({"type": "char", "id": f"{pre}_maire", "at": [cx, cy + 0.42, -0.5], "rot": 0, **md, "scale": 1.42})
            parle("maire", fm)
            joue("maire", "arms_up" if fm == "fier" else "point", at=0.3, until=0.8)
        if arg == "ascenseur" and params.get("ouvert") and params.get("dedans"):       # les portes s'ouvrent : ils sont encore là
            for i, q in enumerate(params["dedans"][:3]):
                f_ = (params.get("visages") or {}).get(q) or "fatigue"
                extra.append(_char(f"{pre}_{q}", [cx + (0.0, -0.98, 1.0)[i], cy + (1.25, 2.25, 2.3)[i], 0.16], 0, rnd, list(dict.fromkeys([f_, bouche(f_)])),
                                   **{**dict(QUI.get(q) or {}), **({"porte": "boite"} if q == "mamie" else {})}))
                joue(q, "nod" if q == "mamie" else "lean", at=0.2 + 0.1 * i, until=0.95)
        if arg == "tableau":
            curieux(4.0 + float(params.get("z", 2.6)) - 2.6)
        if arg == "micro":          # tout le monde le veut
            extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy + 1.5], "count": 10, "cols": 5, "dx": 1.15,
                          "dy": 1.6, "rot": 0, "faces": [visage or "content"], "hand_up_ratio": 0.6, "seed": k + 21})
            joue("foule", sc.get("geste") or "arms_up", at=0.05, until=1.0)
        if arg not in ("hemicycle", "plateau_tv", "centrale", "pylones", "eolienne"):
            fond(3)
        a = 13 if arg in TEXTE else 27
        vues = [_vue(cx, cy, z, 2, d * 1.1, cz, lens, d2=d * 0.95),
                _vue(cx, cy, z + 0.1, -a, d * 0.92, max(0.9, cz * 0.62), lens, az2=-a * 0.4, d2=d * 0.86),
                _vue(cx, cy, z, a * 1.3, d * 0.95, cz * 1.25, lens, az2=a * 0.6, d2=d * 0.84)]
        dof = d < 8
        if arg == "rond_point" and params.get("sortie"):      # la conductrice de près, puis elle sort vers nous
            events.append({"type": "sortie", "target": principal, "shot": sid, "at": 0.24, "part": 0.7, "until": 1.0})
            vues = [_vue(cx - 2.2, cy - 2.6, 1.25, 38, 5.0, 2.3, 34, az2=30, d2=4.3),
                    _vue(cx, cy - 2.2, 0.9, 8, 10.5, 5.0, 28, az2=3, d2=9.6)]
        if arg == "thermostat" and sc.get("seul"):
            vues = [_vue(cx - 0.35, cy, 2.2, 3, 8.8, 3.0, 32, d2=7.9), _vue(cx - 0.2, cy, 2.3, 15, 8.0, 2.2, 32, az2=10, d2=7.0)]
        if arg == "bureau" and params.get("cale"):      # insert : le bulletin sous le pied
            vues[1:] = [_vue(cx + 1.45, cy - 0.7, 0.95, -14, 3.9, 1.5, 34, az2=-6, d2=3.2)]
        if effet == "envol":        # l'objet s'envole et découvre la foule qui était cachée derrière
            extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy + 1.6], "count": 10, "cols": 5, "dx": 1.3,
                          "dy": 1.7, "rot": 0, "faces": [visage or "content"], "hand_up_ratio": 0.4, "seed": k + 15})
            joue("foule", "panic" if visage in ("choque", "colere") else "cheer", at=0.05, until=1.0)
            vues[1:] = [_portrait(cx, cy + 1.6, -14, 4.6, 34, haut=0.2, az2=-6), _portrait(cx + 1.3, cy + 1.6, 16, 3.8, 36, haut=0.2)]
            dof = False
        if arg == "plateau_tv":     # le présentateur (ou le maire) derrière le bureau
            if sc.get("qui") == "maire":
                md = dict(MAYORS[city])
                extra.append({"type": "char", "id": f"{pre}_maire", "at": [cx, cy + 0.5], "rot": 0, **md})
                parle("maire", md["faces"][0])
            else:
                extra.append(_char(f"{pre}_pres", [cx, cy + 0.5], 0, rnd, ["sourire_pro", "parle"],
                                   suit=True, shirt="#22306B", pants="#22306B"))
                parle("pres", "sourire_pro")
    elif kind == "lieu":
        dof = False
        if arg in ("boulangerie", "guichet"):   # une boutique (ou le guichet de la mairie) et la file devant
            long_ = arg == "guichet"
            extra.append({"type": "shop", "id": f"{pre}_shop", "at": [cx, cy + 5],
                          "name": (sc.get("ecran") or "GUICHET").upper()[:16] if long_ else "BOULANGERIE",
                          "color": "#E9EEF5" if long_ else "#F3E4C8", "enseigne_avant": True})
            n, pas, qx = (12, 0.95, cx - 2.5) if long_ else (7, 1.05, cx - 1.6)
            extra.append({"type": "crowd", "id": f"{pre}_queue", "at": [qx, cy - 1.2], "count": n, "cols": n, "dx": pas,
                          "dy": 1.0, "rot": 62, "faces": [visage or "blase"], "seed": k + 5})
            if visage in ("choque", "colere"):   # la file dégénère
                joue("queue", "panic" if visage == "choque" else "shake", at=0.1, until=0.95)
            else:                                 # la file avance d'un pas
                events.append({"type": "walk", "target": f"{pre}_queue", "shot": sid, "at": 0.3, "by": [0.55, 0],
                               "dur": 0.7, "turn": False})
            vues = [_vue(cx - 0.4, cy + 0.5, 2.0, 16, 9.6, 3.1, 27, az2=8, d2=8.4),
                    _vue(qx - 1.6, cy - 1.2, _tete(3.9, 34, 0.2), 6, 3.9, 2.6, 34, az2=6, d2=3.7, dx2=2.6),
                    _vue(cx - 1.5, cy - 1.2, 1.9, 62, 5.6, 2.3, 30, az2=54, d2=5.0)]
        elif arg == "assemblee":
            extra.append({"type": "hemicycle", "id": f"{pre}_hemi", "at": [cx, cy]})
            vues = [_vue(cx, cy + 6, 2.2, 0, 12.4, 5.5, 24), _vue(cx, cy + 6, 2.4, -18, 9.6, 3.4, 28, az2=-8)]
        elif arg == "plateau_tv":
            extra.append({"type": "plateau_tv", "id": f"{pre}_plat", "at": [cx, cy],
                          "texte": sc.get("ecran") or "FLASH SPÉCIAL"})
            extra.append(_char(f"{pre}_pres", [cx, cy + 0.5], 0, rnd, ["sourire_pro", "parle"]))
            parle("pres", "sourire_pro")
            vues = [_vue(cx, cy, 2.0, 0, 7.2, 2.4, 30), _portrait(cx, cy + 0.5, -14, 3.9, 36)]
        elif arg == "ecole":
            extra.append({"type": "tableau", "id": f"{pre}_tab", "at": [cx, cy + 3.0], "z": 4.1,
                          "lignes": [x for x in [sc.get("ecran")] if x] or ["LEÇON DU JOUR"]})
            extra.append({"type": "crowd", "id": f"{pre}_eleves", "at": [cx, cy - 1.2], "count": 6, "cols": 3,
                          "dx": 1.7, "dy": 1.6, "rot": 0, "faces": [visage or "blase"], "seed": k + 7})
            joue("eleves", reaction(visage or "blase"), at=0.15)
            vues = [_vue(cx, cy + 1.0, 2.5, 4, 7.8, 3.0, 26), _portrait(cx - 1.7, cy - 1.2, -12, 3.7, 36, haut=0.2),
                    _portrait(cx + 1.7, cy - 1.2, 14, 3.7, 36, haut=0.2)]
        elif arg == "chantier":
            extra.append({"type": "travaux", "id": f"{pre}_trav", "at": [cx, cy + 1], "texte": sc.get("ecran") or "TRAVAUX"})
            for i in range(3):
                figurant(i, cx + (i - 1) * 2.0, cy + 2.6, rot=0, faces=[visage or "fatigue"], shirt="#FF6A13")
            vues = [_vue(cx, cy + 1.2, 1.7, 0, 7.6, 2.4, 29), _portrait(cx, cy + 2.6, -16, 4.6, 34, h=1.9)]
        elif arg == "reveillon":     # la table du réveillon : quatre convives face caméra, dinde, sapin
            extra.append({"type": "salon", "id": f"{pre}_salon", "at": [cx, cy + 0.4], "piece": "noel"})
            extra.append({"type": "table_noel", "id": f"{pre}_table", "at": [cx, cy], **{c_: params[c_] for c_ in ("plat", "texte") if params.get(c_)}})
            conv = [("petit_fils", -1.6), ("gendre", -0.5), ("mamie", 0.55), ("tonton", 1.65)]
            fv = {"mamie": sc.get("visage_mamie") or "blase"}
            for i, (q, x) in enumerate(conv):
                f_ = fv.get(q) or visage or ("fier", "sourire_pro", "blase", "colere")[i]
                extra.append(_char(f"{pre}_{q}", [cx + x, cy + 1.3 + (0.55 if i % 2 else 0)], 0, rnd,
                                   list(dict.fromkeys([f_, bouche(f_)])), **QUI[q]))
                if q != "mamie":
                    parle(q, f_, at=round(0.05 + 0.12 * i, 2), until=0.95)
                    joue(q, ("point", "arms_up", None, "shake")[i], at=0.1 + 0.08 * i)
            joue("mamie", "look_l", at=0.3, until=0.8)
            vues = [_vue(cx, cy + 1.0, 1.55, 0, 7.2, 3.0, 29, d2=6.3),
                    _portrait(cx + 0.55, cy + 1.3, 6, 3.7, 38, h=2.6),
                    _vue(cx, cy + 1.2, 1.9, -30, 5.4, 2.5, 30, az2=-14, d2=4.9)]
        elif arg == "canape":        # le salon : qui est assis, qui cherche debout (feuilletons, 28/12)
            extra.append({"type": "salon", "id": f"{pre}_salon", "at": [cx, cy + 1.0], "piece": "noel"})
            extra.append({"type": "canape", "id": f"{pre}_canape", "at": [cx, cy],
                          **{c_: params[c_] for c_ in ("fouille", "telecommande") if params.get(c_)}})
            xs = (-1.46, 0.0, 1.46)
            tete, mine = {}, {"ministre": "blase"}

            def assis(q, i):
                f_ = (params.get("visages") or {}).get(q) or visage or "blase"
                look = {c_: v_ for c_, v_ in MAYORS[city].items() if c_ not in ("faces", "scale")} if q == "maire" else dict(QUI.get(q) or {})
                if q == "maire":
                    look.setdefault("skin", "#E8B98F")      # la peau du maire à sa tribune : le même homme d'un plan à l'autre
                extra.append(_char(f"{pre}_{q}", [cx + xs[i], cy - 0.12, -0.06], 0, rnd, list(dict.fromkeys([f_, bouche(f_)])), seated=True, **look))
                tete[q], mine[q] = (cx + xs[i], cy - 0.12), f_
                joue(q, (params.get("gestes") or {}).get(q) or reaction(f_), at=round(rnd.uniform(0.1, 0.35), 2), until=0.9)
            for i, q in enumerate((params.get("assis") or ["maire", None, None])[:3]):
                if q:
                    assis(q, i)
            if params.get("ministre"):      # sous le coussin du milieu : un Premier ministre oublié, en costume
                extra.append(_char(f"{pre}_ministre", [cx, cy - 0.12, -1.28], 0, rnd, ["blase", "parle_blase"], suit=True, shirt="#2B2F3A",
                                   pants="#2B2F3A", tie="#8E1B32", hair="plaque", hair_color="#4A3626", skin="#F1C9A5"))
                tete["ministre"] = (cx, cy - 0.12)
                parle("ministre", "blase", at=0.35)
            for i, q in enumerate(params.get("debout") or []):       # ils cherchent, autour et derrière
                x_, y_ = ((-2.35, 1.75), (2.35, 1.75), (0.75, 1.9), (-0.8, 1.9), (2.75, -0.6), (-2.9, -0.7))[i % 6]
                f_ = (params.get("visages") or {}).get(q) or visage or "choque"
                extra.append(_char(f"{pre}_{q}", [cx + x_, cy + y_], -14 if x_ > 0 else 14, rnd, list(dict.fromkeys([f_, bouche(f_)])), **dict(QUI.get(q) or {})))
                tete.setdefault(q, (cx + x_, cy + y_))
                mine.setdefault(q, f_)
                joue(q, (params.get("gestes") or {}).get(q) or reaction(f_), at=round(rnd.uniform(0.05, 0.3), 2), until=0.95)
            if params.get("candidats"):     # ils se jettent tous sur le canapé
                extra.append({"type": "crowd", "id": f"{pre}_cand", "at": [cx, cy + 1.55], "count": 15, "cols": 5, "dx": 1.15, "dy": 0.62,
                              "rot": 0, "faces": ["colere", "choque", "content"], "hand_up_ratio": 0.7, "tenue": "cravate",
                              "shirts": ["#22306B", "#2B2F3A", "#7A1F2B", "#2F6B4F", "#5B6068"], "seed": k + 31})
                joue("cand", "arms_up", at=0.0, until=1.0)
                vestes = ("#22306B", "#7A1F2B", "#2F6B4F", "#2B2F3A", "#5B6068", "#1F3B73", "#8E1B32")
                for i, (x_, y_, z_, r_) in enumerate(((-1.55, -0.1, 0.82, 12), (-0.5, 0.05, 0.82, -8), (0.55, -0.1, 0.82, 10), (1.6, 0.05, 0.82, -14),
                                                      (-2.45, 0.1, 1.28, 18), (2.45, 0.1, 1.28, -18))):
                    f_ = ("colere", "content", "choque")[i % 3]
                    extra.append(_char(f"{pre}_k{i}", [cx + x_, cy + y_, z_], r_, rnd, [f_, bouche(f_)], suit=True, shirt=vestes[i], pants=vestes[i],
                                       tie=("#F2B134", "#FFFDF7", "#EF233C")[i % 3]))
                    joue(f"k{i}", ("arms_up", "cheer", "jump", "panic")[i % 4], at=0.02 * i, until=1.0)
                tete["k1"], mine["k1"] = (cx - 0.5, cy + 0.05), "content"
            foc = params.get("focus") if params.get("focus") in tete else next(iter(tete), None)
            fx_, fy_ = tete.get(foc, (cx, cy))
            zf = {"ministre": 1.25, "k1": 3.3}.get(foc, 2.43 if foc in (params.get("assis") or []) else 2.49)
            if foc and foc != "ministre" and sc.get("bulle"):
                parle(foc, mine[foc], at=0.08)
            large = _vue(cx, cy + 0.2, 1.75, 0, 9.3, 2.9, 29, d2=8.3)
            serre = _vue(fx_, fy_, _tete(4.3, 38, 0.2, zf), -8, 4.3, 2.5, 38, az2=-2, d2=3.5, z2=_tete(3.5, 38, 0.18, zf))
            if params.get("candidats"):      # la mêlée entière, plus près : jamais une seule tête coupée derrière sa bulle
                serre = _vue(cx, cy + 0.05, _tete(6.4, 36, 0.1, 3.3), -12, 6.4, 2.6, 36, az2=-5, d2=5.6, z2=_tete(5.6, 36, 0.09, 3.3))
            vues = [large, serre, _vue(cx, cy + 0.3, 1.9, 26, 7.6, 2.4, 29, az2=14, d2=6.8)]
            if params.get("serre"):          # directement sur le visage
                vues = [_vue(fx_, fy_, _tete(5.4, 37, 0.17, zf), 7, 5.4, 2.6, 37, az2=2, d2=4.4, z2=_tete(4.4, 37, 0.18, zf)), serre]
        elif arg == "ascenseur":     # la cabine coincée entre deux étages (feuilleton du 29/12)
            z0 = 2.6
            extra.append({"type": "cabine", "id": f"{pre}_cabine", "at": [cx, cy], "z": z0, "texte": params.get("etage") or "1,5",
                          "nuage": int(params.get("nuage", 1))})
            place = ((-1.55, 0.35, 0.0), (0.0, 0.95, 0.16), (1.55, 0.4, 0.0), (-0.78, -0.62, 0.0), (0.86, -0.98, 0.0))
            tete, mine = {}, {}
            qui_ = list(params.get("dedans") or ["tonton", "agent", "comptable", "mamie", "maman"])[:5]
            if params.get("focus") in qui_[:3] and len(qui_) == 5:       # celui qui parle passe devant (Mamie garde sa place)
                j = qui_.index(params["focus"])
                qui_[j], qui_[4] = qui_[4], qui_[j]
            for i, q in enumerate(qui_):
                if not q:
                    continue
                x_, y_, dz = place[i]
                f_ = (params.get("visages") or {}).get(q) or visage or "blase"
                look = dict(QUI.get(q) or {})
                if q == "mamie":             # l'indice : elle tient la boîte depuis le début
                    look["porte"] = "boite"
                extra.append(_char(f"{pre}_{q}", [cx + x_, cy + y_, z0 + dz], 0, rnd, list(dict.fromkeys([f_, bouche(f_)])), **look))
                tete[q], mine[q] = (cx + x_, cy + y_), f_
                g_ = (params.get("gestes") or {}).get(q) or ("nod" if q == "mamie" else reaction(f_))
                if effet == "secousse" and q != "mamie":      # la cabine se bloque : tout le monde sursaute
                    g_ = "panic"
                joue(q, g_, at=0.0 if effet == "secousse" else round(rnd.uniform(0.06, 0.3), 2), until=0.6 if effet == "secousse" else 0.95)
            foc = params.get("focus") if params.get("focus") in tete else next(iter(tete), None)
            fx_, fy_ = tete.get(foc, (cx, cy))
            zf = 2.49 + z0
            if foc and sc.get("bulle"):
                parle(foc, mine[foc], at=0.08)
            large = _vue(cx, cy, z0 + 1.7, 0, 11.6, z0 + 2.3, 29, d2=9.8)
            tous = _vue(cx, cy, z0 + 1.45, -7, 7.6, z0 + 2.5, 30, az2=4, d2=7.0)
            serre = _vue(fx_, fy_, _tete(5.0, 37, 0.17, zf), 8 if fx_ > cx else -8, 5.0, z0 + 2.75, 37, az2=2 if fx_ > cx else -2, d2=4.1,
                         z2=_tete(4.1, 37, 0.17, zf))
            vues = [large, serre, tous] if foc and params.get("focus") else [large, tous, serre]
            if params.get("serre"):          # tout de suite dans la cabine
                vues = [tous, serre]
        elif arg == "restaurant":    # la table de six, vue par le bout (feuilleton du 30/12)
            extra.append({"type": "salon", "id": f"{pre}_salon", "at": [cx, cy + 4.3], "piece": "resto", "ardoise": -2.3})
            pl = ((-1.98, 0.0, 44), (1.98, 0.0, -44), (-1.9, 2.0, 40), (1.9, 2.0, -40), (-0.68, 4.75, 6), (0.68, 4.75, -6))
            qui_ = list(params.get("assis") or ["tonton", "comptable", "maman", "boulanger", "papa", "gendre"])[:6]
            absent = params.get("vide")
            extra.append({"type": "tablee", "id": f"{pre}_table", "at": [cx, cy], "pain": not params.get("sans_pain"),
                          "places": [[*pl[i], {"comptable": "salade", "tonton": "pastis"}.get(q, "menu")] for i, q in enumerate(qui_)]})
            tete, mine, tourne = {}, {}, {}
            for i, q in enumerate(qui_):
                if q == absent:
                    continue
                x_, y_, a_ = pl[i]
                f_ = (params.get("visages") or {}).get(q) or visage or "blase"
                extra.append(_char(f"{pre}_{q}", [cx + x_, cy + y_, -0.12], a_, rnd, list(dict.fromkeys([f_, bouche(f_)])), seated=True, **dict(QUI.get(q) or {})))
                tete[q], mine[q], tourne[q] = (cx + x_, cy + y_), f_, a_
                sursaut = effet == "glisse" and q != "comptable"
                g_ = "panic" if sursaut else (params.get("gestes") or {}).get(q) or reaction(f_)
                joue(q, g_, at=0.12 if sursaut else round(rnd.uniform(0.06, 0.3), 2), until=0.7 if sursaut else 0.95)
            if params.get("serveur"):
                f_ = (params.get("visages") or {}).get("serveur") or "blase"
                extra.append(_char(f"{pre}_serveur", [cx - 0.62, cy + 6.0, 0.1], 4, rnd, list(dict.fromkeys([f_, bouche(f_)])), **QUI["serveur"]))
                tete["serveur"], mine["serveur"], tourne["serveur"] = (cx - 0.62, cy + 6.0), f_, 4
                joue("serveur", (params.get("gestes") or {}).get("serveur") or "point", at=0.2, until=0.95)
            if params.get("ticket", True):
                principal = f"{pre}_ticket"
                extra.append({"type": "ticket", "id": principal, "at": [cx, cy - (5.2 if effet == "glisse" else 0.0)]})
                if effet == "glisse":        # la note arrive de notre côté et file entre les assiettes
                    events.append({"type": "move", "target": principal, "to": [cx, cy, 0], "shot": sid, "at": 0.0, "dur": 0.55})
            foc = params.get("focus") if params.get("focus") in tete else next(iter(tete), None)
            fx_, fy_ = tete[foc]
            zf = 2.5 if foc == "serveur" else 2.36
            if sc.get("bulle"):
                parle(foc, mine[foc], at=0.08)
            large = _vue(cx, cy + 1.5, 0.95, 0, 9.4, 7.0, 30, d2=8.5, h2=6.5)
            tous = _vue(cx, cy + 1.6, 1.25, -8, 8.3, 5.4, 29, az2=5, d2=7.7)
            az = tourne[foc] * 0.55
            if foc == "comptable":           # sa salade reste dans le cadre
                fx_ -= 0.5
            serre = _vue(fx_, fy_, _tete(5.2, 37, 0.2, zf), az, 5.2, 3.3, 37, az2=az * 0.6, d2=4.3, z2=_tete(4.3, 37, 0.2, zf))
            vues = [large, serre, tous] if params.get("focus") else [large, tous, serre]
            if params.get("serre"):
                vues = [serre, large] if params.get("focus") else [tous, serre]
            if params.get("assiette"):       # la preuve : la pince, en gros
                vues = [_vue(cx + 0.95, cy - 0.3, 1.85, -6, 5.0, 3.2, 38, d2=3.7, h2=2.8), serre]
        elif arg == "immeuble":      # l'immeuble coupé en deux, la nuit (feuilleton du 31/12)
            hf = _OBJ.HF
            noms = {"mamie": "RDC", "tonton": "1ER", "tante": "2E", "maire": "3E"}
            hab = [q for q in ("mamie", "tonton", "tante", "maire") if q != params.get("sans")]
            chez, absents = params.get("chez") or {}, set(params.get("vide") or [])
            extra.append({"type": "immeuble", "id": f"{pre}_imm", "at": [cx, cy],
                          "etages": [{"q": q, "n": noms[q], **({"eteint": True} if q in absents and not chez else {}),
                                      **({"rideau": True} if q == params.get("rideau") else {})} for q in hab]})
            tete, mine = {}, {}

            def loge(q, i, x_, y_=-0.25):
                f_ = (params.get("visages") or {}).get(q) or visage or "blase"
                extra.append(_char(f"{pre}_{q}", [cx + x_, cy + y_, 0.35 + i * hf], 0, rnd, list(dict.fromkeys([f_, bouche(f_)])),
                                   **pyjama(q, city, q not in (params.get("sans_balai") or []))))
                tete[q], mine[q] = (cx + x_, cy + y_, 0.35 + i * hf), f_
            for i, q in enumerate(hab):
                if q not in absents and q != params.get("rideau") and q not in (chez.get("qui") or []):
                    loge(q, i, 0.45)
            for j, q in enumerate(chez.get("qui") or []):        # tout le monde chez le même
                loge(q, hab.index(chez["ou"]), (-2.6, 2.35, -1.1)[j], (-0.35, -0.3, 0.5)[j])
            tapent = [q for q in (params.get("tape") or (["mamie"] if effet == "toc" else [])) if q in tete]
            enchaine = params.get("chaine")
            for j, q in enumerate(tapent):
                events.append({"type": "tape", "target": f"{pre}_{q}", "shot": sid, "at": round(0.03 + (0.24 * j if enchaine else 0.0), 3), "coups": 3, "pas": 0.26})
                if not enchaine:             # une deuxième série, pour ceux qui n'ont pas regardé
                    events.append({"type": "tape", "target": f"{pre}_{q}", "shot": sid, "at": 0.55, "coups": 3, "pas": 0.26})
            for q in tete:
                if q not in tapent:
                    joue(q, (params.get("gestes") or {}).get(q) or rnd.choice(["look_l", "look_r", "nod"]), at=round(rnd.uniform(0.1, 0.3), 2), until=0.95)
            foc = params.get("focus") if params.get("focus") in tete else None
            haut_ = 0.35 + len(hab) * hf
            large = _vue(cx, cy, haut_ / 2 - 0.75, 0, 21.4, haut_ / 2 + 0.2, 30, d2=20.0)      # le rez-de-chaussée reste au-dessus de la légende d'Instagram
            bas, faite = _vue(cx, cy, 3.4, -5, 11.0, 4.2, 30, az2=4, d2=10.2), _vue(cx, cy, haut_ - 3.4, 6, 11.4, haut_ - 1.6, 30, az2=-3, d2=10.4)
            vues = [large, faite, bas]
            if foc:
                fx_, fy_, z_ = tete[foc]
                if sc.get("bulle") and foc != "maire":
                    parle(foc, mine[foc], at=0.08)
                serre = _vue(fx_, fy_, z_ + 1.95, -8, 7.6, z_ + 2.5, 35, az2=3, d2=6.4)
                vues = [serre, large] if params.get("serre") else [large, serre]
            if enchaine:                     # la caméra monte avec le bruit, étage par étage
                vues = [_vue(cx, cy, 2.7, -4, 11.2, 3.2, 30, az2=3, d2=11.2, h2=haut_ - 2.6, z2=haut_ - 3.0)]
            if params.get("descend"):        # on redescend : vide, vide, vide… et une lumière en bas
                vues = [_vue(cx, cy, haut_ - 2.6, 4, 11.0, haut_ - 2.0, 30, az2=-3, d2=10.2, h2=3.4, z2=2.9)]
        elif arg == "toit":          # tout l'immeuble sur le toit
            extra.append({"type": "salon", "id": f"{pre}_salon", "at": [cx, cy + 1.6], "piece": "toit"})
            la = list(params.get("la") or ["tonton", "maire", "tante"])[:5]
            pl = {3: ((-1.25, 0.1), (0.05, 0.8), (1.3, 0.0)), 5: ((-1.85, 0.7), (-0.95, -0.35), (0.05, 1.0), (1.0, -0.3), (1.9, 0.75))}.get(len(la)) \
                or tuple((-1.3 + 1.3 * i, 0.4 * (i % 2)) for i in range(len(la)))
            for i, q in enumerate(la):
                f_ = (params.get("visages") or {}).get(q) or visage or "blase"
                extra.append(_char(f"{pre}_{q}", [cx + pl[i][0], cy + pl[i][1], 0.14], (12, 5, 0, -5, -12)[i] if len(la) == 5 else (12, 0, -12)[i % 3], rnd,
                                   list(dict.fromkeys([f_, bouche(f_)])), **pyjama(q, city, q in ("tonton", "tante", "maire"))))
                joue(q, (params.get("gestes") or {}).get(q) or rnd.choice(["look_l", "look_r", "nod"]), at=round(rnd.uniform(0.08, 0.3), 2), until=0.95)
                if i % 2 == 0 and q != "maire":
                    parle(q, f_, at=round(0.1 + 0.1 * i, 2))
            p1, p2 = (pl[1], pl[3]) if len(la) == 5 else (pl[0], pl[-1])       # à cinq, ce sont ceux de devant qu'on voit de près
            vues = [_vue(cx, cy + 0.3, 2.35, -7, 9.4, 2.4, 31, az2=5, d2=8.2), _vue(cx + p1[0], cy + p1[1], _tete(4.9, 36, 0.2), 12, 4.9, 2.7, 36, az2=5, d2=4.2),
                    _vue(cx + p2[0], cy + p2[1], _tete(4.9, 36, 0.2), -13, 4.9, 2.6, 36, az2=-6, d2=4.2)]
        else:                       # rue / place : la ville habitée
            extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy + 0.6], "count": 14, "cols": 5,
                          "dx": 1.7, "dy": 2.0, "rot": 0, "faces": [visage or rnd.choice(["blase", "content"])],
                          "hand_up_ratio": 0.15, "seed": k + 9})
            if arg == "place":
                extra.append({"type": "fountain", "id": f"{pre}_fontaine", "at": [cx + 4.5, cy + 9]})
            for i in range(2):      # deux voitures traversent devant et derrière la foule
                s_ = -1 if i else 1
                y = cy + (-1.9 if i == 0 else 7.5)
                extra.append({"type": "car", "id": f"{pre}_car{i}", "at": [cx - s_ * 9, y], "rot": 90 * s_,
                              "color": rnd.choice(["#EF233C", "#1649FF", "#F2B134", "#FFFFFF"])})
                events.append({"type": "move", "target": f"{pre}_car{i}", "to": [cx + s_ * 11, y, 0], "shot": sid,
                               "at": 0.0, "dur": 2.4 + i, "muet": True, "interp": "LINEAR"})
            joue("foule", sc.get("geste") or reaction(visage or "blase"), at=0.2)
            fond(3)
            vues = [_vue(cx, cy + 1.5, 1.6, 14, 8.6, 3.4, 29, az2=6, d2=7.6),
                    _portrait(cx, cy + 0.6, -10, 4.2, 36, haut=0.2),
                    _vue(cx - 0.6, cy + 1.6, 2.1, -30, 6.4, 1.2, 28, az2=-20)]
    elif kind in ("maire", "rival"):
        ville = (sc.get("rival") or ctx.get("rival") or city) if kind == "rival" else city
        md = dict(MAYORS.get(ville) or MAYORS[city])
        md["faces"] = list(dict.fromkeys(([visage] if visage else []) + md["faces"] + ["parle"]))
        md["faces"] = list(dict.fromkeys(md["faces"] + [bouche(md["faces"][0])]))
        if params.get("holo"):      # le maire n'est pas là : c'est son hologramme
            md["holo"] = True
        geant = effet == "geant"
        e = 2.6 if geant else 1.0
        my = cy + (3.2 if geant else 2.0)
        extra.append({"type": "char", "id": f"{pre}_maire", "at": [cx, my], "rot": 0, **md, "scale": md.get("scale", 1.0) * e})
        if geant:                   # le maire est devenu plus haut que les maisons : la foule court à ses pieds
            extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy - 1.0], "count": 8, "cols": 4, "dx": 1.7,
                          "dy": 1.6, "rot": 0, "faces": ["choque"], "seed": k + 3})
            events.append({"type": "gesture", "target": f"{pre}_foule", "kind": "panic", "shot": sid, "at": 0.0, "until": 1.0})
        elif sc.get("vide"):        # la tribune sans personne (« plus de maire »)
            extra.pop()
            extra.append({"type": "tribune", "id": f"{pre}_pupitre", "at": [cx, cy + 0.9], "scale": 1.25,
                          "color": "#1649FF", "label": "MAIRE ?"})
            for i, s_ in enumerate(() if sc.get("seul") else (-1, 1)):    # deux habitants regardent la place vide
                figurant(i, cx + s_ * 1.9, cy + 2.0, rot=-s_ * 35, faces=["choque" if i else "blase"], geste="shrug")
        else:
            extra.append({"type": "tribune", "id": f"{pre}_pupitre", "at": [cx, cy + 0.9], "scale": 1.25,
                          "color": "#1649FF" if kind == "maire" else "#5A1E2C",
                          "label": "MAIRE"})      # le rival : pupitre bordeaux, et le badge dit sa ville
        if not dedans:
            extra.append(affiche(ville if ville in MAYORS else city, f"{pre}_aff", [cx - 1.8, cy + 9.0]))
        fond(3)
        if not sc.get("vide"):
            parle("maire", md["faces"][0], until=0.92)
            joue("maire", sc.get("geste") or rnd.choice(["point", "arms_up", "cross_arms"]), at=0.25, until=0.75)
        ms = md.get("scale", 1.0) * e
        if geant:
            vues = [_vue(cx, my, 4.7, 10, 12.0, 1.4, 25, az2=4, d2=10.6), _vue(cx, my, 5.3, -20, 9.4, 1.2, 28, az2=-10)]
        else:
            vues = [_portrait(cx, cy + 2.0, 8, 5.4, 37, haut=0.16, ech=ms, az2=3),
                    _portrait(cx, cy + 2.0, -26, 4.1, 38, h=2.0, haut=0.2, ech=ms, az2=-18),
                    _portrait(cx, cy + 2.0, 20, 3.5, 40, h=2.6, haut=0.18, ech=ms, az2=12)]
        if sc.get("vide"):
            vues = [_vue(cx, cy + 1.2, 1.9, 5, 6.6, 2.7, 32, d2=5.6), _vue(cx, cy + 1.2, 1.9, -16, 5.4, 2.4, 31, az2=-8)]
        if kind == "rival":
            badges.append({"text": sc.get("badge") or "PENDANT CE TEMPS, LA VILLE D'À CÔTÉ", "shot": sid})
    elif kind == "foule":
        fx = visage or rnd.choice(["colere", "choque", "content"])
        extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy], "count": 18, "cols": 6,
                      "dx": 1.35, "dy": 1.7, "rot": 0, "hold": "pancarte" if sc.get("ecran") else None,
                      "hold_ratio": 0.5, "sign_texts": [sc["ecran"]] if sc.get("ecran") else None,
                      "faces": [fx], "hand_up_ratio": 0.3, "seed": k + 11})
        joue("foule", sc.get("geste") or reaction(fx), at=0.05, until=0.98)
        fond(4)
        dof = False
        vues = [_vue(cx, cy + 1.6, 1.8, 18, 8.8, 4.2, 29, az2=8, d2=7.2, h2=3.2),
                _portrait(cx - 0.7, cy, -8, 4.0, 36, haut=0.18),
                _vue(cx, cy + 1.5, 2.4, -24, 6.6, 1.0, 28, az2=-14)]
    elif kind == "ville":
        vues = [{"keys": [{"t": 0, "loc": [10, -40, 14], "look": [0, -10, 3]},
                          {"t": 1, "loc": [12, -62, 46], "look": [0, -5, 2]}], "lens": 24}]
        dof = False
    else:                           # perso : un habitant, deux autres derrière (profondeur)
        q = sc.get("qui")
        look = dict(QUI.get(q) or ctx.get("hero_look") or {})
        f_ = visage or "choque"
        if params.get("tenue"):
            look["tenue"] = params["tenue"]
        if decor in NUIT:                      # la nuit, tout le monde est en pyjama ; ceux de l'immeuble ont leur balai
            look = pyjama(q, city, bool(params.get("balai", q in ("mamie", "tonton", "tante"))), look)
        if params.get("boite"):                # Mamie et sa boîte, à deux mains
            look["porte"] = "boite"
        if params.get("holo"):                 # c'est son hologramme (bleu, translucide)
            look["holo"] = True
        if params.get("table"):                # il est sous la table (le plus jeune, à la galette)
            extra.append({"type": "dessous_table", "id": f"{pre}_table", "at": [cx, cy + 0.1],
                          **({"butin": True} if params.get("butin") else {})})
        double = bool(params.get("double"))    # lui en vrai à gauche, son hologramme à droite
        hero = _char(f"{pre}_hero", [cx - 1.05 if double else cx, cy], 0, rnd, list(dict.fromkeys([f_, bouche(f_)])), **look)
        extra.append(hero)
        if double:
            fh = params.get("visage_holo") or "sourire_pro"
            extra.append({**hero, "id": f"{pre}_holo", "at": [cx + 1.1, cy], "holo": True, "faces": list(dict.fromkeys([fh, bouche(fh)]))})
            joue("holo", "bow", at=0.45, until=0.9)
        ech = look.get("scale", 1.0)
        entre = sc.get("entre")
        if entre in ("gauche", "droite"):      # il arrive dans le champ, en marchant (ou en courant s'il est choqué)
            events.append({"type": "walk", "target": f"{pre}_hero", "shot": sid, "at": 0.0,
                           "from": [-3.4 if entre == "gauche" else 3.4, 0.4], "dur": 0.75, "run": True})
        if sc.get("bulle"):
            parle("hero", f_, at=0.3 if entre else 0.08, until=0.92)
        joue("hero", sc.get("geste") or reaction(f_), at=0.42 if entre else 0.18, until=0.88)
        if decor == "ascenseur" and not sc.get("seul"):      # derrière lui : les autres passagers, toujours les mêmes (Mamie et sa boîte)
            autres = [x for x in ("mamie", "tonton", "comptable", "maman", "agent") if x != q][:2]
            for i, x in enumerate(autres):
                figurant(i, cx + (1.45, -1.5)[i], cy + (1.35, 1.7)[i], rot=(-10, 14)[i], faces=["blase" if x == "mamie" else (visage or "blase")],
                         geste="nod" if x == "mamie" else None, **{**QUI[x], **({"porte": "boite"} if x == "mamie" else {})})
        elif decor == "chambre":             # il est chez lui, il est tout seul
            pass
        elif decor == "toit" and not sc.get("seul"):         # derrière : les voisins, avec leur balai
            autres = [x for x in ("tonton", "tante", "maman") if x != q][:2]
            for i, x in enumerate(autres):
                figurant(i, cx + (-1.75, 1.85)[i], cy + (2.2, 2.0)[i], rot=(22, -24)[i], faces=[visage or "blase"], geste="nod", **pyjama(x, city, x != "maman"))
        elif decor == "resto" and not sc.get("seul"):        # derrière : la même tablée, d'un plan à l'autre
            autres = [x for x in ("maman", "gendre", "tonton", "boulanger") if x != q][:2]
            for i, x in enumerate(autres):
                figurant(i, cx + (-1.75, 1.85)[i], cy + (2.2, 2.0)[i], rot=(22, -24)[i], faces=[visage or "blase"], **QUI[x])
        elif not sc.get("seul"):
            figurant(0, cx - 1.75, cy + 2.2, rot=22, faces=[rnd.choice(["blase", "content", "neutre"])])
            figurant(1, cx + 1.85, cy + 2.0, rot=-24, faces=[rnd.choice(["blase", "fier", "choque"])])
        fond(3)
        vues = [_portrait(cx, cy, 6, 4.9, 38, ech=ech, az2=2),
                _portrait(cx, cy, -18, 3.4, 40, haut=0.16, ech=ech, az2=-10),
                _portrait(cx, cy, 24, 4.0, 38, h=2.0, haut=0.2, ech=ech, az2=15)]
        if params.get("butin"):                # d'abord la table entière et le tas, puis son sourire
            vues = [_vue(cx, cy - 0.5, 1.5, 7, 8.4, 2.1, 32, az2=2, d2=7.2), _portrait(cx, cy, -14, 3.9, 38, haut=0.18, ech=ech, az2=-7)]
        if double:
            vues = [_portrait(cx, cy, 5, 7.6, 36, haut=0.14, ech=ech, az2=0),
                    _portrait(cx + 1.1, cy, 14, 4.2, 38, haut=0.18, ech=ech, az2=8),
                    _portrait(cx - 1.05, cy, -14, 4.2, 38, haut=0.18, ech=ech, az2=-8)]
    # ------------------------------------------------------------------ effets (énormes, sans explosion)
    premiere = not shots
    if effet == "toc":              # trois coups au plafond : l'image tressaute, le son est calé sur les coups
        if kind == "perso" and any(e["type"] == "char" and e.get("porte") == "balai" and e["id"] == f"{pre}_hero" for e in extra[n_avant:]):
            for at_ in (0.03, 0.55):
                events.append({"type": "tape", "target": f"{pre}_hero", "shot": sid, "at": at_, "coups": 3, "pas": 0.26})
        elif image != "lieu:immeuble":
            events.append({"type": "toc", "shot": sid, "at": float(params.get("quand", 0.05)), "coups": 3, "pas": 0.26})
        for v in vues[:1]:
            v["shake"] = 0.7
    if (decor in NUIT or params.get("nuit")) and kind in ("perso", "objet") or image in ("lieu:immeuble", "lieu:toit"):
        events.append({"type": "nuit", "shot": sid, "at": 0.0, **({"sans_rue": True} if kind == "lieu" else {})})
    if effet == "secousse":         # tout s'arrête d'un coup sec
        for v in vues[:1]:
            v["shake"] = 1.8
    if effet == "tombe" and principal:
        events[:] = [e for e in events if not (e["type"] == "drop" and e["target"] == principal)]
        events.append({"type": "drop", "target": principal, "shot": sid, "at": 0.0, "height": 2.6 if premiere else 9.0,     # 1re image : déjà dans le cadre, en train de tomber
                       "dur": 0.3 if premiere else 0.42, "lourd": True})
        for e in events:            # l'impact : tout le monde sursaute
            if e.get("shot") == sid and e["type"] == "gesture" and f"{pre}_f" in e["target"]:
                e.update(kind="panic", at=0.0, until=0.6)
        for v in vues[:1]:
            v["shake"] = 1.6
    elif effet == "envol" and principal:
        events.append({"type": "move", "target": principal, "to": [cx + 0.6, cy + 1.0, 16.0], "shot": sid,
                       "at": 0.3 if premiere else 0.5, "dur": 0.9})
    elif effet == "pluie":
        genres = {"cartes": ((0.5, 0.75), ["#EF233C", "#1649FF", "#FFFDF7", "#F2B134"]),
                  "bulletins": ((0.42, 0.6), ["#FFFDF7", "#F4F1E8"]), "billets": ((0.75, 0.36), ["#5FA36A", "#7BC47F"]),
                  "papiers": ((0.45, 0.62), ["#FFFDF7", "#DDE6F0", "#F4E9CF"])}
        t_, c_ = genres.get(effet_arg, genres["papiers"])
        events.append({"type": "pluie", "pos": [cx, cy], "shot": sid, "at": 0.0, "n": 70, "taille": list(t_), "couleurs": c_,
                       "seed": k + 2})
    elif effet == "confettis":
        events.append({"type": "confettis", "pos": [cx, cy + 0.5], "shot": sid, "at": 0.08, "seed": k + 3, "n": 90})
    elif effet == "course":         # la foule traverse le cadre en courant, dès la première image
        y_c = cy + 1.5 if kind in ("perso", "maire", "objet") else cy - 1.3     # derrière un gros plan, devant une foule
        extra.append({"type": "crowd", "id": f"{pre}_course", "at": [cx + 5.5, y_c], "count": 8, "cols": 4, "dx": 1.5,
                      "dy": 1.2, "rot": 0, "faces": ["choque"], "seed": k + 13})
        events.append({"type": "walk", "target": f"{pre}_course", "shot": sid, "at": 0.0, "by": [-15, 0], "dur": 3.2, "run": True})
        events.append({"type": "gesture", "target": f"{pre}_course", "kind": "arms_up", "shot": sid, "at": 0.0, "until": 1.0})
    if sc.get("bulle"):
        bubbles.append({"text": str(sc["bulle"])[:40], "shot": sid, "at": 0.1, "until": 0.99, "x": 540, "y": 400,
                        "tail": [540, 545]})
    if sc.get("badge") and kind not in ("fait", "rival") and not premiere:     # 1er plan : la place est au titre
        badges.append({"text": sc["badge"], "shot": sid, "y": 245 if sc.get("bulle") else 300})
    for x in extra[n_avant:]:       # distribution choisie de la foule (peaux, cheveux, coiffures, tenue), jamais au hasard
        if x.get("type") == "crowd":
            x.update({c_: params[c_] for c_ in ("peaux", "cheveux", "coiffures", "tenue", "shirts", "holo") if params.get(c_)})
    for x in extra[n_avant:]:       # ce décor n'existe que pendant ce plan (emplacements partagés entre scènes)
        x["seul_plan"] = sid
    n = nb_angles(int(sc.get("mots") or 9), len(vues))
    if sc.get("bulle") and kind == "perso" and n > 1:      # la réplique se lit : au plus deux angles, le serré ensuite
        n = 2
    vues = vues[:n]
    for v in vues:
        v.update(dof=v.get("dof", dof), fstop=2.8)
    shot = {"id": sid, "narration_ids": list(sc.get("narration_ids") or []), "keys": vues[0]["keys"],
            "lens": vues[0]["lens"], "lead_in": 0.08 if shots else 0.05, "tail": 0.12, "dof": dof, "fstop": 2.8,
            "comic_action": sc.get("comic_action", ""), "effet": effet or None,
            "cadre_voulu": kind in ("fait", "objet") or bool(dedans) or image in ("lieu:immeuble", "lieu:toit"), "image": kind}   # remplit l'image exprès
    if n > 1 or vues[0].get("shake"):
        shot["plans"] = [{"a": round(i / n, 4), "b": round((i + 1) / n, 4), **v} for i, v in enumerate(vues)]
    shots.append(shot)
