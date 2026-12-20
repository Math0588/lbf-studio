"""Format « histoire » (20/12, retour du propriétaire : « ça va trop vide les vidéos, pk c tjrs le même scénario,
et ya tjrs un truc qui explose ») — modèle : les reels « une ville par candidat » racontés comme une série
(« Partie 3 : la grande panne »), où CHAQUE PLAN MONTRE CE QUE DIT LA VOIX.

Une réplique = une image (champ « image » du script) :
  fait            grand panneau « c'est arrivé en vrai » (titre, lignes, chiffre, source) — les vrais repères
  objet:<nom>     insert sur un objet qui illustre la phrase (boussole, éolienne, urne, billets… blender/objets.py)
  lieu:<nom>      un lieu habité (rue, boulangerie, assemblée, plateau télé, école, chantier, place)
  perso           un habitant en gros plan, sa réplique dans une bulle (« QUELQU'UN A UN CHARGEUR ? »)
  maire           le maire (caricature du candidat) à sa tribune, bulle possible
  rival           le maire de la ville d'à côté (un autre candidat, sa vraie position)
  foule           la ville entière (pancartes)
  ville           plan aérien de la ville (fin)
Un seul plan par réplique, tenu (pas de découpage en rafale : 3-4 coupes / 10 s comme la référence), caméra qui
avance doucement. Petit bandeau en haut (« C'EST ARRIVÉ EN VRAI », « PENDANT CE TEMPS… ») : champ « badge ».
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("lbf_objets", Path(__file__).resolve().parents[1] / "blender" / "objets.py")
_OBJ = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_OBJ)
OBJETS = set(_OBJ.OBJETS) - {"fait"}
LIEUX = {"rue", "boulangerie", "guichet", "assemblee", "plateau_tv", "ecole", "chantier", "place"}
SIMPLES = {"fait", "perso", "maire", "rival", "foule", "ville"}

# cadrage des inserts : hauteur visée, distance, hauteur caméra, focale, et figurants autour
CADRE = {
    "boussole": (3.2, 6.6, 3.2, 35), "horloge": (4.0, 7.0, 3.6, 35), "ampoule": (3.6, 5.8, 3.3, 35),
    "bougies": (1.7, 4.6, 2.4, 35), "urne": (2.0, 5.0, 2.6, 35), "billets": (1.0, 5.4, 3.0, 32),
    "piece": (1.8, 4.6, 2.0, 35), "calendrier": (2.8, 5.0, 2.8, 35), "valise": (1.1, 4.6, 1.9, 32),
    "cartons": (1.3, 5.6, 2.3, 32), "fusee": (4.5, 11.0, 2.0, 30), "ovni": (4.6, 12.0, 1.8, 28),
    "tableau": (2.5, 5.6, 2.6, 33), "telephone": (2.4, 4.6, 2.4, 35), "caddie": (1.4, 4.6, 2.2, 33),
    "trophee": (1.9, 4.6, 2.1, 35), "micro": (2.1, 3.6, 2.3, 38), "travaux": (1.3, 6.2, 2.0, 30),
    "panneau_solaire": (1.0, 9.0, 4.6, 28), "eolienne": (7.0, 16.0, 2.2, 28), "centrale": (7.0, 26.0, 3.0, 30),
    "pylones": (6.0, 10.0, 2.0, 26), "plateau_tv": (2.1, 6.6, 2.4, 30), "hemicycle": (2.5, 6.0, 5.5, 24),
}
FIGURANTS = {"bougies": 2, "panneau_solaire": 2, "valise": 1, "caddie": 1, "tableau": 1, "ovni": 4, "urne": 1,
             "travaux": 2, "billets": 0, "telephone": 0}


def _push(cx, cy, look_z, d, cam_z, lens, dx=0.6, recul=1.12):
    """Travelling avant lent face au sujet (la caméra ne coupe pas : elle s'approche)."""
    return [{"t": 0, "loc": [cx + dx, cy - d * recul, cam_z + 0.15], "look": [cx, cy, look_z], "lens": lens},
            {"t": 1, "loc": [cx + dx * 0.6, cy - d * 0.94, cam_z], "look": [cx, cy, look_z], "lens": lens}]


def valide(image: str) -> bool:
    k, _, a = str(image or "").partition(":")
    return (k in SIMPLES and not a) or (k == "objet" and a in OBJETS) or (k == "lieu" and a in LIEUX)


def scene(ctx: dict, sc: dict, k: int, cx: float, cy: float) -> None:
    """Pose le décor et LE plan de la réplique k (ids « <scène>a », éléments « <scène>_… »)."""
    from .planner_v2 import MAYORS, _char, affiche
    city, rnd = ctx["city"], ctx["rnd"]
    extra, events, bubbles, badges, shots = ctx["extra"], ctx["events"], ctx["bubbles"], ctx["badges"], ctx["shots"]
    sid, pre = f"{sc['id']}a", sc["id"]
    image = sc.get("image") or "perso"
    kind, _, arg = image.partition(":")
    look = dict(ctx.get("hero_look") or {})
    keys, lens, dof = None, 35, True
    n_avant = len(extra)
    visage = (sc.get("visage") or "").strip() or None

    def figurant(n, x, y, rot=0, faces=("blase",), **kw):
        extra.append(_char(f"{pre}_f{n}", [x, y], rot, rnd, list(faces), **kw))

    def deco_fond(n=4):
        for i in range(n):
            side = -1 if i % 2 else 1
            kd = ("tree", "lamp", "flag", "bench")[i % 4]
            d = {"type": kd, "id": f"{pre}_deco{i}", "at": [round(cx + side * rnd.uniform(4.5, 8.5), 2),
                                                            round(cy + rnd.uniform(5.0, 10.0), 2)]}
            if kd == "tree":
                d.update(height=round(rnd.uniform(3.5, 5.5), 1), color=rnd.choice(["#4FA35A", "#6BBF59", "#3E8E4F"]))
            extra.append(d)

    if kind == "fait":
        fc = sc.get("fait_carte") or {}
        extra.append({"type": "fait", "id": f"{pre}_fait", "at": [cx, cy + 1.0], **{k_: fc[k_] for k_ in
                      ("titre", "lignes", "chiffre", "detail", "source", "bg", "accent") if fc.get(k_)}})
        deco_fond(4)
        keys, lens, dof = _push(cx, cy + 1.0, 3.2, 8.0, 3.0, 24, dx=0.0, recul=1.06), 24, False  # panneau de 5,5 m en entier
        badges.append({"text": fc.get("badge") or "C'EST ARRIVÉ EN VRAI", "shot": sid})
    elif kind == "objet":
        o = {"type": arg, "id": f"{pre}_obj", "at": [cx, cy]}
        o.update({k_: v for k_, v in (sc.get("objet_params") or {}).items() if k_ not in ("type", "id", "at")})
        if arg == "eolienne":       # un champ d'éoliennes, pas une seule
            for i, (dx, dy) in enumerate(((-6, 4), (3, 10), (11, 18))):
                extra.append({"type": "eolienne", "id": f"{pre}_obj{i}", "at": [cx + dx, cy + dy], "phase": i * 0.7})
        else:
            extra.append(o)
        z, d, cz, lens = CADRE.get(arg, (2.0, 5.5, 2.4, 33))
        for i in range(FIGURANTS.get(arg, 0)):
            side = -1 if i % 2 == 0 else 1
            figurant(i, cx + side * (1.9 + 0.5 * i), cy + 1.2 + 0.4 * i, rot=-side * 20,
                     faces=[visage or rnd.choice(["choque", "blase", "content"])])
        if arg not in ("hemicycle", "plateau_tv", "centrale", "pylones", "eolienne"):
            deco_fond(3)
        keys = _push(cx, cy, z, d, cz, lens, dx=0.4)
        dof = d < 8
        if arg == "plateau_tv":     # le présentateur (ou le maire) derrière le bureau
            if sc.get("qui") == "maire":
                md = dict(MAYORS[city])
                extra.append({"type": "char", "id": f"{pre}_maire", "at": [cx, cy + 0.5], "rot": 0, **md})
            else:
                extra.append(_char(f"{pre}_pres", [cx, cy + 0.5], 0, rnd, ["sourire_pro", "parle"],
                                   suit=True, shirt="#22306B", pants="#22306B"))
    elif kind == "lieu":
        if arg in ("boulangerie", "guichet"):   # une boutique (ou le guichet de la mairie) et la file devant
            long_ = arg == "guichet"
            extra.append({"type": "shop", "id": f"{pre}_shop", "at": [cx, cy + 5],
                          "name": (sc.get("ecran") or "GUICHET").upper()[:16] if long_ else "BOULANGERIE",
                          "color": "#E9EEF5" if long_ else "#F3E4C8"})
            n = 12 if long_ else 7
            # la file est centrée sur « at » : celle du guichet déborde à gauche du cadre (elle n'en finit pas)
            extra.append({"type": "crowd", "id": f"{pre}_queue", "at": [cx - (2.5 if long_ else 3.0), cy - 1.2],
                          "count": n, "cols": n, "dx": 0.95 if long_ else 1.05, "dy": 1.0, "rot": 80,
                          "faces": [visage or "blase"], "seed": k + 5})
            if long_:
                keys, lens = _push(cx - 1.0, cy + 0.5, 1.9, 10.0, 2.8, 26, dx=3.5), 26
            else:
                keys, lens = _push(cx, cy + 1.5, 2.2, 11.0, 3.2, 28, dx=2.0), 28
        elif arg == "assemblee":
            extra.append({"type": "hemicycle", "id": f"{pre}_hemi", "at": [cx, cy]})
            z, d, cz, lens = CADRE["hemicycle"]
            keys = _push(cx, cy + 6, z, d + 6, cz, lens, dx=0.0)
        elif arg == "plateau_tv":
            extra.append({"type": "plateau_tv", "id": f"{pre}_plat", "at": [cx, cy],
                          "texte": sc.get("ecran") or "FLASH SPÉCIAL"})
            extra.append(_char(f"{pre}_pres", [cx, cy + 0.5], 0, rnd, ["sourire_pro", "parle"]))
            z, d, cz, lens = CADRE["plateau_tv"]
            keys = _push(cx, cy, z, d, cz, lens, dx=0.0)
        elif arg == "ecole":
            extra.append({"type": "tableau", "id": f"{pre}_tab", "at": [cx, cy + 3.0],
                          "lignes": [x for x in [sc.get("ecran")] if x] or ["LEÇON DU JOUR"]})
            extra.append({"type": "crowd", "id": f"{pre}_eleves", "at": [cx, cy - 1.2], "count": 6, "cols": 3,
                          "dx": 1.7, "dy": 1.6, "rot": 180, "faces": [visage or "blase"], "seed": k + 7})
            keys, lens = [{"t": 0, "loc": [cx + 0.4, cy - 6.4, 5.2], "look": [cx, cy + 3, 2.6], "lens": 28},
                          {"t": 1, "loc": [cx + 0.2, cy - 5.0, 4.7], "look": [cx, cy + 3, 2.6], "lens": 28}], 28
        elif arg == "chantier":
            extra.append({"type": "travaux", "id": f"{pre}_trav", "at": [cx, cy + 1], "texte": sc.get("ecran") or "TRAVAUX"})
            for i in range(3):
                figurant(i, cx + (i - 1) * 2.2, cy + 3.2, rot=0, faces=[visage or "fatigue"], shirt="#FF6A13")
            keys, lens = _push(cx, cy + 1.5, 1.6, 8.0, 2.4, 30), 30
        else:                       # rue / place : la ville habitée
            extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy + 1.0], "count": 14, "cols": 5,
                          "dx": 2.3, "dy": 2.4, "rot": 0, "faces": [visage or rnd.choice(["blase", "content"])],
                          "hand_up_ratio": 0.2, "seed": k + 9})
            if arg == "place":
                extra.append({"type": "fountain", "id": f"{pre}_fontaine", "at": [cx + 5, cy + 8]})
            for i in range(2):
                extra.append({"type": "car", "id": f"{pre}_car{i}", "at": [cx + (-7 if i else 7), cy + 4 + 3 * i],
                              "rot": 90, "color": rnd.choice(["#EF233C", "#1649FF", "#F2B134", "#FFFFFF"])})
            deco_fond(4)
            keys, lens = _push(cx, cy + 1.5, 1.7, 8.5, 2.9, 30, dx=1.5), 30
        dof = False
    elif kind in ("maire", "rival"):
        ville = (sc.get("rival") or ctx.get("rival") or city) if kind == "rival" else city
        md = dict(MAYORS.get(ville) or MAYORS[city])
        md["faces"] = list(dict.fromkeys(([visage] if visage else []) + md["faces"]))
        extra.append({"type": "tribune", "id": f"{pre}_pupitre", "at": [cx, cy + 0.9], "scale": 1.25,
                      "color": "#1649FF" if kind == "maire" else "#5A1E2C",
                      "label": "MAIRE" if kind == "maire" else "VILLE D'À CÔTÉ"})
        extra.append({"type": "char", "id": f"{pre}_maire", "at": [cx, cy + 2.0], "rot": 0, **md})
        extra.append(affiche(ville if ville in MAYORS else city, f"{pre}_aff", [cx - 1.8, cy + 9.0]))
        deco_fond(3)
        keys, lens = _push(cx, cy + 2.0, 3.0, 4.3, 2.6, 38, dx=0.5), 38
        events.append({"type": "talk", "target": f"{pre}_maire", "rest": md["faces"][0], "open": "parle",
                       "shot": sid, "at": 0.05, "until": 0.9})
        if kind == "rival":
            badges.append({"text": sc.get("badge") or "PENDANT CE TEMPS, LA VILLE D'À CÔTÉ", "shot": sid})
    elif kind == "foule":
        extra.append({"type": "crowd", "id": f"{pre}_foule", "at": [cx, cy], "count": 18, "cols": 6,
                      "dx": 1.8, "dy": 1.9, "rot": 0, "hold": "pancarte" if sc.get("ecran") else None,
                      "hold_ratio": 0.5, "sign_texts": [sc["ecran"]] if sc.get("ecran") else None,
                      "faces": [visage or rnd.choice(["colere", "choque", "content"])], "hand_up_ratio": 0.35,
                      "seed": k + 11})
        deco_fond(4)
        keys, lens, dof = [{"t": 0, "loc": [cx + 2.5, cy - 9.5, 3.8], "look": [cx, cy + 2, 2.0], "lens": 30},
                           {"t": 1, "loc": [cx + 1.5, cy - 7.8, 3.3], "look": [cx, cy + 2, 2.1], "lens": 30}], 30, False
    elif kind == "ville":
        keys = [{"t": 0, "loc": [10, -40, 14], "look": [0, -10, 3]},
                {"t": 1, "loc": [12, -62, 46], "look": [0, -5, 2]}]
        lens, dof = 24, False
    else:                           # perso : un habitant en gros plan, deux autres derrière (profondeur)
        extra.append(_char(f"{pre}_hero", [cx, cy], 0, rnd, list(dict.fromkeys([visage or "choque", "blase"])),
                           **look))
        figurant(0, cx - 2.4, cy + 2.6, rot=15, faces=[rnd.choice(["blase", "content", "neutre"])])
        figurant(1, cx + 2.6, cy + 2.2, rot=-20, faces=[rnd.choice(["blase", "fier", "choque"])])
        deco_fond(3)
        keys, lens = _push(cx, cy, 2.6, 4.4, 2.7, 40, dx=0.4), 40
    if sc.get("bulle"):
        bubbles.append({"text": str(sc["bulle"])[:40], "shot": sid, "at": 0.12, "until": 0.98, "x": 540, "y": 400,
                        "tail": [540, 560]})
    if sc.get("badge") and kind not in ("fait", "rival"):
        badges.append({"text": sc["badge"], "shot": sid})
    for x in extra[n_avant:]:       # ce décor n'existe que pendant ce plan (emplacements partagés entre scènes)
        x["seul_plan"] = sid
    shots.append({"id": sid, "narration_ids": list(sc.get("narration_ids") or []), "keys": keys, "lens": lens,
                  "lead_in": 0.08 if shots else 0.05, "tail": 0.12, "dof": dof, "fstop": 2.8,
                  "comic_action": sc.get("comic_action", ""),
                  "cadre_voulu": kind in ("fait", "objet"), "image": kind})   # l'objet remplit l'image exprès : pas de recadrage auto
