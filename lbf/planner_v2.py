"""Planificateur v2 — script → épisode au format des Reels viraux (personnages cubiques expressifs, coupes de
1,5–3 s, sous-titres mot à mot, étiquettes, bulles du maire, carte de fin).

Règles appliquées (docs/TENDANCES_VIRALES.md, docs/VIRALITE_SCIENCE.md) : un visage dès la 1re seconde, un plan
par phrase, alternance plan large / gros plan, texte écran du script → étiquette rouge inclinée, réplique entre
guillemets → bulle, fin sur « ABONNE-TOI » + teaser de la ville suivante. Le maire est un personnage cubique
générique (jamais un visage réaliste) ; ses bulles ne sont jamais présentées comme des citations réelles."""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from . import config
from .planner import CATALOG, SHOP_SPOT, _wrap_lines

PASTEL = ["#F6E3C5", "#DDEBF7", "#F7D9D9", "#E3F2D9", "#FFF1B8", "#E8DDF5", "#FCE1C8"]

# Maires : silhouettes génériques par ville (couleurs, coiffure) — choix de fiction, pas des portraits.
MAYORS = {
    "bardellaville": {"suit": True, "sash": True, "shirt": "#1B2A4A", "pants": "#1B2A4A", "tie": "#1649FF",
                      "hair": "plaque", "hair_color": "#1C1C1C", "faces": ["sourire_pro", "parle_fier", "fier"]},
    "melenchonville": {"suit": True, "sash": True, "col_mao": True, "shirt": "#2F3138", "pants": "#2B2B2B", "tie": "#B01E2F",
                       "hair": "chauve_cotes", "hair_color": "#BDBDBD", "glasses": True,
                       "faces": ["colere", "parle", "fier"]},
    "macronville": {"suit": True, "sash": True, "shirt": "#1F3B73", "pants": "#1F3B73", "tie": "#0B1B3F",
                    "hair": "court", "hair_color": "#6B4A2F", "iris": "bleu", "faces": ["sourire_pro", "parle", "fier"]},
    "zemmourville": {"suit": True, "sash": True, "shirt": "#2B2B33", "pants": "#2B2B33", "tie": "#5A1E2C",
                     "hair": "chauve_cotes", "hair_color": "#3A3A3A", "glasses": False,
                     "faces": ["blase", "parle", "colere"]},
    "marineville": {"suit": True, "sash": True, "shirt": "#22306B", "pants": "#22306B", "tie": "#22306B",
                    "hair": "long", "hair_color": "#E2C27A", "iris": "bleu", "faces": ["sourire_pro", "parle", "fier"]},
    "glucksmannville": {"suit": True, "sash": True, "open_collar": True, "shirt": "#2E3A4F", "pants": "#2E3A4F", "tie": "#B9A68A",
                        "hair": "meche", "hair_color": "#4A3626", "iris": "bleu", "faces": ["neutre", "parle", "blase"]},
    # Sylvain Durif, « le Christ cosmique » : tunique blanche, cheveux longs blancs
    "durifville": {"suit": False, "sash": True, "shirt": "#FFFDF7", "pants": "#FFFDF7", "hair": "long",
                   "hair_color": "#EDEDED", "beard": True, "beard_color": "#EDEDED", "iris": "bleu",
                   "faces": ["content", "parle", "fier"]},
    # Teddy Riner : judogi blanc, ceinture noire (cravate), grand gabarit
    "rinerville": {"suit": False, "sash": True, "shirt": "#FFFDF7", "pants": "#FFFDF7", "tie": "#111827",
                   "hair": "court", "hair_color": "#1C1C1C", "skin": "#8D5524", "scale": 1.25,
                   "faces": ["fier", "parle", "content"]},
    # David Lisnard, maire de Cannes : costume bleu nuit, écharpe de maire
    "lisnardville": {"suit": True, "sash": True, "shirt": "#1F2E4D", "pants": "#1F2E4D", "tie": "#B3122E",
                     "hair": "court", "hair_color": "#5B5148", "faces": ["sourire_pro", "parle", "fier"]},
}
NEXT_CITY = {"bardellaville": "Macronville", "macronville": "Mélenchonville", "melenchonville": "Zemmourville",
             "zemmourville": "Marineville", "marineville": "Glucksmannville", "glucksmannville": "Durifville",
             "durifville": "Rinerville", "rinerville": "Lisnardville", "lisnardville": "Bardellaville"}
SPOTS = [(0, -50), (0, 40), (-44, 0), (44, 0), (-40, -50), (0, -92)]
SHIRTS = ["#5B8DEF", "#F2B134", "#EF6F6C", "#7BC47F", "#B983FF", "#2EC4B6", "#F78FB3", "#FFFDF7"]
HAIRS = ["court", "meche", "herisse", "long", "chignon", "casquette", "beret"]
SKINS = ["#F1C9A5", "#E0AC7E", "#C68642", "#8D5524", "#F6D7B0"]


def mood_of(text: str) -> str:
    t = text.lower()
    if re.search(r"\?|quoi|comment|vraiment|pardon", t):
        return "choque"
    if re.search(r"fatigu|attend|toujours|encore|depuis|personne|rien|vide|dort|ennui", t):
        return "blase"
    if re.search(r"pire|marre|colère|scandale|non\b|interdit|refus", t):
        return "colere"
    if re.search(r"bravo|inaugur|fier|génial|parfait|offert|gagn|nouveau|record", t):
        return "fier"
    return "content"


def city_set_v2(city: str) -> dict:
    from .planner import STYLES
    st = STYLES[city]
    s = [{"type": "ground", "size": 320, "color": "#5DBB4A"},
         {"type": "roundabout", "id": "rp_central", "at": [0, 0], "radius": 12, "island": 6.5, "island_color": "#6ACB55"}]
    for a, b in (((0, 12), (0, 34)), ((0, -12), (0, -120)), ((12, 0), (120, 0)), ((-12, 0), (-120, 0))):
        s.append({"type": "road", "start": list(a), "end": list(b), "width": 8})
    s.append({"type": "car_orbit", "id": "orbit", "center": [0, 0], "radius": 9.3, "count": 6, "period": 20,
              "colors": ["#EF233C", "#FFFDF7", "#1649FF", "#F2B134", "#2E8B57", "#F78FB3"]})
    s.append({"type": "mairie", "id": "mairie", "at": [0, 54], "width": 20, "height": 11, "color": st["mairie"],
              "style": st["mairie_style"], "label": "MAIRIE", "struts": False})
    for i, y in enumerate(range(-24, -112, -13)):
        for side in (-1, 1):
            if abs(y + 50) < 7 or abs(y + 92) < 7:
                continue  # dégage les scènes de gag
            s.append({"type": "house", "at": [side * 14, y], "rot": 90 * side, "size": [8, 7, 4.6],
                      "color": PASTEL[(i * 2 + (side > 0)) % len(PASTEL)], "roof": "#D9483B"})
    for y in range(-20, -112, -18):
        for side in (-1, 1):
            s.append({"type": "flag", "at": [side * 6.2, y], "height": 5.5, "w": 1.8})
    bl = st["bld"]
    for i, (x, y, h) in enumerate([(-26, 24, 14), (26, 24, 12), (-66, 22, 11), (66, 22, 12), (-26, 66, 12),
                                   (26, 66, 13), (-66, -24, 14), (66, -26, 10)]):
        s.append({"type": "building", "at": [x, y], "size": [12, 10, h], "color": bl[i % len(bl)], "roof": "#7A6558"})
    s.append({"type": "shop", "id": "boutique", "at": [SHOP_SPOT[0], SHOP_SPOT[1] + 5], "size": [11, 7, 6.5],
              "name": "BOUTIQUE", "color": "#FFF3DC"})
    for (x, y) in [(-15, 15), (15, 15), (-15, -14), (15, -14), (-34, 8), (34, 8), (-10, 62), (10, 62)]:
        s.append({"type": "tree", "at": [x, y], "height": 4.8, "color": "#3FA34D"})
    sig = dict(st["signature"][0])
    sig.update(id="signature", at=[0, 0])
    s.append(sig)
    return {"city": city, "version": 2, "generated": True,
            "mood": {"view": "Standard", "sky": "#8CCBFF", "sky_strength": 0.9, "sun_energy": 3.4,
                     "sun_color": st.get("sun_color", "#FFF4E0"), "sun_rot": [45, 8, 38], "sun_soft": 6}, "set": s}


def ensure_set_v2(city: str) -> None:
    p = config.CONTENT / "sets" / f"{city}.json"
    if p.exists() and json.loads(p.read_text(encoding="utf-8")).get("version") == 2:
        return
    if p.exists():
        p.rename(p.with_name(f"{city}_v1.json"))
    p.write_text(json.dumps(city_set_v2(city), ensure_ascii=False, indent=1), encoding="utf-8")


def _char(cid, at, rot, rnd, faces, **kw):
    d = {"type": "char", "id": cid, "at": at, "rot": rot, "faces": faces, "shirt": rnd.choice(SHIRTS),
         "skin": rnd.choice(SKINS), "hair": rnd.choice(HAIRS), "iris": rnd.choice(["brun", "bleu", "vert"]),
         "hair_color": rnd.choice(["#2B1D14", "#6B4423", "#C9A15B", "#1C1C1C", "#8A8A8A", "#B5542C"])}
    d.update(kw)
    return d


TEE_LINES = ["LE PAYS BUGUE.", "MOI AUSSI."]

# Format v6 « Dans cette ville » (recette des vidéos à 2 M de vues, docs/RECETTE_2M.md) : un héros RÉCURRENT,
# toujours le même d'un épisode à l'autre (attachement, série reconnaissable), en sweat jaune moutarde.
HERO_V6 = {"prenom": "Enzo", "age": 14,
           "look": {"shirt": "#F2B134", "pants": "#2B3A55", "skin": "#F1C9A5", "hair": "herisse",
                    "hair_color": "#1C1C1C", "iris": "brun"}}
CARTES = {"nom", "temps", "compteur", "loi"}


def _wrap2(t: str, n: int = 16) -> list[str]:
    """Texte de panneau sur 1 ou 2 lignes équilibrées."""
    t = t.upper().strip()
    if len(t) <= n or " " not in t:
        return [t]
    ws = t.split()
    cut = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
    return [" ".join(ws[:cut]), " ".join(ws[cut:])]

# Actions jouées par les personnages (champ « actions » de chaque scène du script) : le personnage fait ce que dit
# la narration. who : maire (le politicien caricaturé) | perso (habitant au premier plan) | foule.
GESTES = {"point", "wave", "cheer", "facepalm", "shrug", "jump", "fall", "spin", "bow", "nod", "shake", "clap",
          "arms_up", "cross_arms", "cough", "manif"}
VISAGES = {"blase", "choque", "colere", "content", "dort", "fatigue", "fier", "neutre", "parle", "sourire_pro"}
OBJETS = {"phone", "verre", "baguette", "micro", "pancarte", "ring_light", "matcha", "brosse_a_dents", "billets"}
# Affiches de propagande de chaque ville (absurde assumé ; caricature cubique, jamais un vrai visage)
PROPAGANDE = {
    "melenchonville": {"bg": "#C8102E", "accent": "#F2B134", "slogans": ["TAXONS TOUT", "RÉPUBLIQUE DE MÉLUCHE", "LE BRUIT ET LA FUREUR"]},
    "bardellaville": {"bg": "#1649FF", "accent": "#FFFDF7", "slogans": ["TOUS AVEC JORDAN", "ZÉRO PLI", "TENUE CORRECTE EXIGÉE"]},
    "macronville": {"bg": "#0B1B3F", "accent": "#1649FF", "slogans": ["EN MÊME TEMPS", "TRAVERSE LA RUE", "FOR SURE"]},
    "glucksmannville": {"bg": "#E8C9C0", "accent": "#9BC46B", "slogans": ["MATCHA POUR TOUS", "UN CAP. PEUT-ÊTRE.", "NOTRE GAUCHE"]},
    "zemmourville": {"bg": "#6B5A3E", "accent": "#D8CCB2", "slogans": ["C'ÉTAIT MIEUX AVANT", "BEN VOYONS", "RETOUR EN 1965"]},
    "marineville": {"bg": "#22306B", "accent": "#FFFDF7", "slogans": ["NOUVEAU NOM", "MÊME PROGRAMME", "MARINE ET C'EST TOUT"]},
    "durifville": {"bg": "#7B4FD6", "accent": "#FFE066", "slogans": ["VOTEZ COSMIQUE", "LE GRAND MONARQUE", "VIBREZ FRANÇAIS"]},
    "rinerville": {"bg": "#1649FF", "accent": "#FFFDF7", "slogans": ["IPPON POUR TOUS", "TATAMI OBLIGATOIRE", "11 FOIS CHAMPION"]},
    "lisnardville": {"bg": "#B3122E", "accent": "#F6C445", "slogans": ["IL SE PASSE QUELQUE CHOSE", "ZÉRO NORME", "MOINS D'ÉTAT"]},
}


def _stable(x: str) -> int:
    import hashlib
    return int(hashlib.sha1(x.encode()).hexdigest(), 16)


def cine(kind: str, cx: float, cy: float) -> list | None:
    """Mouvements de caméra « cinématiques » pour les plans larges (orbite, grue, travelling avant, zoom)."""
    import math
    if kind == "orbit":
        keys = []
        for i, a in enumerate((-55, -20, 15, 50)):
            r = math.radians(a)
            keys.append({"t": i / 3, "loc": [cx + 13 * math.sin(r), cy - 13 * math.cos(r), 6.5], "look": [cx, cy, 1.8]})
        return keys
    if kind in ("descend", "crane"):
        return [{"t": 0, "loc": [cx + 3, cy - 12, 24], "look": [cx, cy, 0.5]},
                {"t": 1, "loc": [cx + 1.5, cy - 11, 5.6], "look": [cx, cy, 2.0]}]   # fin au-dessus des têtes
    if kind in ("dolly_in", "street_dolly"):
        return [{"t": 0, "loc": [cx + 0.5, cy - 24, 3.2], "look": [cx, cy, 2.2], "lens": 24},
                {"t": 1, "loc": [cx + 0.3, cy - 8, 2.8], "look": [cx, cy, 2.3], "lens": 35}]
    if kind == "whip":
        return [{"t": 0, "loc": [cx + 8, cy - 12, 5], "look": [cx + 18, cy + 4, 2]},
                {"t": 0.18, "loc": [cx + 6, cy - 11, 4.5], "look": [cx, cy, 2]},
                {"t": 1, "loc": [cx + 4, cy - 9, 4], "look": [cx, cy, 2.2]}]
    return None


def affiche(city: str, aid: str, at, texte: str | None = None, rot: float = 0) -> dict:
    pg = PROPAGANDE.get(city, {"bg": "#C8102E", "accent": "#F2B134", "slogans": [""]})
    m = MAYORS.get(city, {})
    return {"type": "affiche", "id": aid, "at": at, "rot": rot, "scale": 1.7, "bg": pg["bg"], "accent": pg["accent"],
            "texte": (texte or pg["slogans"][_stable(aid) % len(pg["slogans"])]), "hair": m.get("hair", "court"),
            "hair_color": m.get("hair_color", "#3A2A1F"), "iris": m.get("iris", "brun"), "face": "fier",
            "beard": m.get("beard", False), "beard_color": m.get("beard_color"), "glasses": m.get("glasses", False),
            "skin": m.get("skin", "#E8B98F")}
SURNAMES = {"bardellaville": "Bardella", "melenchonville": "Mélenchon", "macronville": "Macron",
            "zemmourville": "Zemmour", "marineville": "Marine|Le Pen", "glucksmannville": "Glucksmann",
            "durifville": "Durif", "rinerville": "Riner|Teddy", "lisnardville": "Lisnard"}


def product_for(script: dict) -> str:
    """T-shirt de l'épisode : celui du script s'il fait partie de la série « cauchemar », sinon celui qui vise
    le politicien de la ville (champ « cities » de content/products.json)."""
    pid = (script.get("cta_commercial") or {}).get("product_id") or ""
    try:
        prods = json.loads((config.CONTENT / "products.json").read_text(encoding="utf-8"))
    except Exception:
        return pid or "tee-pays-bugue"
    if any(p["id"] == pid and p.get("lines") for p in prods):
        return pid
    for p in prods:
        if script.get("city") in p.get("cities", []):
            return p["id"]
    return pid or "tee-pays-bugue"


def slogan_of(prod: str) -> list[str]:
    """Lignes du slogan d'un produit (porté par un personnage sur deux scènes : placement, pas matraquage)."""
    try:
        for p in json.loads((config.CONTENT / "products.json").read_text(encoding="utf-8")):
            if p["id"] == prod and p.get("lines"):
                return list(p["lines"])
            if p["id"] == prod:
                parts = [x.strip() for x in p["slogan"].replace(". ", ".|").split("|") if x.strip()]
                if len(parts) == 1:
                    w = parts[0].split()
                    parts = [" ".join(w[: (len(w) + 1) // 2]), " ".join(w[(len(w) + 1) // 2:])]
                return parts[:2]
    except Exception:
        pass
    return ["LE PAYS BUGUE.", "MOI AUSSI."]


def sticker_text(onscreen: str, segs: list[dict]) -> str:
    """Étiquette rouge cohérente avec ce qui est dit : le texte écran du script s'il partage au moins un mot fort
    avec la narration de la scène (ou contient un chiffre), sinon les mots d'accent de la scène."""
    from .antirepeat import words
    said = " ".join(s["text"] for s in segs)
    if onscreen and (set(words(onscreen)) & set(words(said)) or re.search(r"\d", onscreen)):
        return onscreen
    acc = [a for s in segs for a in s.get("accent_words", []) if a]
    return acc[-1].upper() if acc else ""


def _quote(text: str) -> str | None:
    m = re.search(r"«\s*([^»]{3,60})\s*»", text)
    return m.group(1).strip() if m else None



# ------------------------------------------------------------------ ce que dit la voix doit se voir
_ILLU_GAGS = [   # (motif dans la phrase, gag à montrer)
    (r"\bchats?\b", {"type": "animal", "espece": "chat"}), (r"\bpigeons?\b", {"type": "animal", "espece": "pigeon"}),
    (r"\bvaches?\b", {"type": "animal", "espece": "vache"}), (r"\btortues?\b", {"type": "animal", "espece": "tortue"}),
    (r"\bmoutons?\b", {"type": "animal", "espece": "mouton"}), (r"\bcanards?\b", {"type": "animal", "espece": "canard"}),
    (r"\bchiens?\b", {"type": "chien"}),
    (r"extraterrestre|\balien|soucoupe", {"type": "perso", "qui": "alien"}), (r"\brobots?\b", {"type": "perso", "qui": "robot"}),
    (r"\bbébés?\b", {"type": "perso", "qui": "bebe"}), (r"\bmamies?\b|grand-mère", {"type": "perso", "qui": "mamie"}),
    (r"gilets? jaunes?", {"type": "gilets_jaunes"}), (r"\baffiches?\b|\bportraits?\b|\bposters?\b", {"type": "affiche"}),
]
_ILLU_ACTS = [   # (motif, geste, visage) : le geste du personnage colle au verbe
    (r"\btouss|\btoux\b|raclement", "cough", "blase"), (r"applaudi|ovation|bravo", "clap", "content"),
    (r"manif|défil|cortège|\bgrève", "manif", "colere"), (r"\bfête|danse|célèbr|cotillon", "cheer", "content"),
    (r"\btomb|chute\b|s'effondr|trébuch", "fall", "choque"), (r"\bsaut|sursaut|bond", "jump", "choque"),
    (r"\bpleur|désespo|honte", "facepalm", "blase"), (r"\bsalue|bonjour|coucou", "wave", "sourire_pro"),
    (r"\bmontre\b|désigne|pointe", "point", "fier"), (r"\brefus|interdi|\bbanni|confisqu", "shake", "colere"),
    (r"\bdort|sommeil|endor", "shrug", "dort"),
]
_ILLU_OBJ = [(r"matcha", "matcha"), (r"\bbillets?\b|\beuros?\b|€|argent|\bbudget|\bbanque|milliard|impôt|taxe", "billets"),
             (r"selfie|téléphone|tiktok|\bstory\b|abonnés", "phone"), (r"\bmicro\b|discours|meeting|tribune", "micro"),
             (r"baguette|boulang|\bpain\b", "baguette"), (r"brosse à dents", "brosse_a_dents"),
             (r"ring light", "ring_light"), (r"pancarte|banderole", "pancarte"), (r"\bverres?\b", "verre")]


def illustrer(sc: dict, texte: str, maire_nomme: bool) -> dict:
    """Ajoute à la scène ce que la narration mentionne et que le moteur sait montrer (animal, perso, objet tenu,
    geste) s'il n'y est pas déjà : la voix et l'image racontent la même chose. Les éléments cités passent en
    premier (la scène n'en affiche que deux)."""
    t = texte.lower()
    gags = [g for g in sc.get("gags", []) if isinstance(g, dict)]
    acts = [a for a in sc.get("actions", []) if isinstance(a, dict)]
    cites = []
    for pat, g in _ILLU_GAGS:
        if re.search(pat, t):
            same = [x for x in gags if x.get("type") == g["type"] and x.get("espece") == g.get("espece")
                    and x.get("qui") == g.get("qui")]
            cites.append(same[0] if same else dict(g))
    if cites:
        gags = cites[:2] + [g for g in gags if g not in cites]
    who = "maire" if maire_nomme or any(a.get("who") == "maire" for a in acts) else "foule"
    for pat, geste, visage in _ILLU_ACTS:
        if re.search(pat, t) and not any(a.get("geste") == geste for a in acts):
            acts.append({"who": "foule" if geste in ("manif", "clap", "cheer") else who, "geste": geste,
                         "visage": visage, "quand": 0.35, "auto": True})
            break   # un geste ajouté par phrase suffit (lisibilité)
    for pat, obj in _ILLU_OBJ:
        if re.search(pat, t) and not any(a.get("objet") == obj for a in acts):
            tenant = next((a for a in acts if a.get("who") == who and not a.get("objet")), None)
            if tenant:
                tenant["objet"] = obj
            else:
                acts.append({"who": who, "geste": "nod", "visage": "fier", "quand": 0.1, "objet": obj, "auto": True})
            break
    return {**sc, "gags": gags, "actions": acts}

def _noms_maire(city: str) -> list[str]:
    """Nom du politicien de la ville, sans accents (macronville → macron, melenchonville → melenchon)."""
    nom = (city or "").replace("ville", "")
    return [x for x in (nom, "le maire", "la maire") if x]


def _sans_accents(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


# Tenue de l'épisode (champ « tenue » du lot) : l'objet de la blague porté par TOUS les personnages de tous les
# plans (maire, héros, foule, passants, statue de la ville) — l'image montre ce que dit la voix.
# Dessins : blender/engine.py (tenue_tete, tenue_costume, tenue_baskets, tenue_gant).
TENUES = ("couronne", "couronne_carton", "cravate", "haut_de_forme", "lunettes_soleil", "casque_vr", "baskets",
          "gants_boxe")
_ALIAS_TENUE = {"couronne_en_carton": "couronne_carton", "couronne_papier": "couronne_carton",
                "costume": "cravate", "costume_cravate": "cravate", "chapeau": "haut_de_forme",
                "lunettes": "lunettes_soleil", "lunettes_de_soleil": "lunettes_soleil", "casque": "casque_vr",
                "vr": "casque_vr", "gants": "gants_boxe", "gants_de_boxe": "gants_boxe", "sneakers": "baskets"}


def tenue_of(x) -> str | None:
    """Nom de tenue normalisé (accents, espaces, tirets) ; inconnue : refus explicite (le lot est refusé)."""
    if not x:
        return None
    t = re.sub(r"[\s\-']+", "_", _sans_accents(str(x)).strip().lower())
    t = _ALIAS_TENUE.get(t, t)
    if t not in TENUES:
        raise ValueError(f"tenue inconnue « {x} » (possibles : {', '.join(TENUES)})")
    return t


def habiller(extra: list, script: dict) -> None:
    """Pose la tenue de l'épisode sur chaque personnage et chaque foule du décor des scènes. Une scène peut la
    remplacer (« tenue » de la scène, None = personne ne la porte)."""
    tenue = tenue_of(script.get("tenue"))
    par_scene = {sc["id"]: (tenue_of(sc["tenue"]) if "tenue" in sc else tenue)
                 for sc in script.get("scenes", []) if sc.get("id")}
    for x in extra:
        if x.get("type") not in ("char", "crowd") or "tenue" in x:
            continue
        sid = next((k for k in par_scene if str(x.get("id", "")).startswith(k + "_")), None)
        t = par_scene[sid] if sid else tenue
        if t:
            x["tenue"] = t


def cine_v6(kind: str, lk: list) -> list:
    """Mouvements de caméra de cinéma autour d'un point visé (format v6) : travelling avant, travelling arrière
    qui révèle, travelling latéral, arc, grue, effet Vertigo (recul + zoom), contre-plongée héroïque."""
    import math
    x, y, z = lk
    if kind == "push_in":
        return [{"t": 0, "loc": [x + 0.7, y - 5.2, z + 0.5], "look": lk, "lens": 34},
                {"t": 1, "loc": [x + 0.3, y - 3.0, z + 0.2], "look": lk, "lens": 42}]
    if kind == "pull_out":
        return [{"t": 0, "loc": [x + 0.2, y - 2.7, z + 0.1], "look": lk, "lens": 45},
                {"t": 1, "loc": [x + 1.8, y - 8.0, z + 1.8], "look": lk, "lens": 26}]
    if kind in ("truck_l", "truck_r"):
        sgn = -1 if kind == "truck_l" else 1
        return [{"t": 0, "loc": [x - 2.6 * sgn, y - 4.2, z + 0.3], "look": [x - 0.6 * sgn, y, z], "lens": 36},
                {"t": 1, "loc": [x + 2.6 * sgn, y - 4.2, z + 0.3], "look": [x + 0.6 * sgn, y, z], "lens": 36}]
    if kind == "arc":
        keys = []
        for i, a in enumerate((-38, -10, 18)):
            r = math.radians(a)
            keys.append({"t": i / 2, "loc": [x + 4.6 * math.sin(r), y - 4.6 * math.cos(r), z + 0.7], "look": lk,
                         "lens": 36})
        return keys
    if kind == "crane_up":
        return [{"t": 0, "loc": [x + 0.6, y - 4.6, max(0.6, z - 1.3)], "look": lk, "lens": 30},
                {"t": 1, "loc": [x + 0.6, y - 6.0, z + 4.2], "look": lk, "lens": 30}]
    if kind == "vertigo":            # recul + zoom avant : le décor se déforme, le sujet reste à la même taille
        return [{"t": 0, "loc": [x, y - 2.9, z + 0.15], "look": lk, "lens": 24},
                {"t": 1, "loc": [x, y - 7.5, z + 0.35], "look": lk, "lens": 60}]
    if kind == "hero_low":
        return [{"t": 0, "loc": [x + 0.9, y - 3.9, max(0.5, z - 1.5)], "look": [x, y, z + 0.3], "lens": 30},
                {"t": 1, "loc": [x + 0.5, y - 3.1, max(0.5, z - 1.2)], "look": [x, y, z + 0.3], "lens": 32}]
    return []


CINE_CYCLE = ["push_in", "truck_r", "arc", "pull_out", "truck_l", "push_in", "crane_up"]


# ------------------------------------------------------------------ ville différente à chaque épisode (v6)
THEMES = [   # mots du script → commerces et accessoires liés au contenu
    (r"pain|boulang|baguette|croissant|farine", ["BOULANGERIE", "PÂTISSERIE", "FOURNIL"], ["table"]),
    (r"impôt|pognon|argent|euro|banque|crédit|loyer|amende|salaire", ["BANQUE", "IMPÔTS", "CRÉDIT FACILE"], ["screen"]),
    (r"école|collège|bac|prof|maths|élève|parcoursup", ["COLLÈGE", "LIBRAIRIE", "AUTO-ÉCOLE"], ["table"]),
    (r"tiktok|téléphone|iphone|vidéo|like|insta|x\b|youtube|filmer|caméra", ["TÉLÉPHONIE", "FIBRE 5G"], ["screen"]),
    (r"hôpital|urgence|dentiste|médecin|pharmac", ["PHARMACIE", "URGENCES", "DENTISTE"], []),
    (r"minitel|1960|avant|2cv|accordéon|encrier", ["DISQUAIRE", "TÉLÉCOM 1960", "MERCERIE"], ["car"]),
    (r"rue|traverse|bus|route|voiture|feu rouge|rond-point", ["AUTO-ÉCOLE", "GARAGE"], ["car", "bus", "traffic_light"]),
    (r"livre|lecture|lire", ["LIBRAIRIE", "BIBLIOTHÈQUE"], ["table"]),
    (r"hologramme|discours|meeting|micro", ["SALLE DES FÊTES", "ÉLECTRICITÉ"], ["screen", "banner"]),
    (r"nom|recensement|mariage|état civil", ["ÉTAT CIVIL", "SALLE DES MARIAGES"], ["banner"]),
    (r"bonbon|sucre|nounours|fraise", ["CONFISERIE", "BONBONS"], ["table"]),
    (r"chômage|emploi|travail|cdi|job|retraite", ["PÔLE EMPLOI", "AGENCE INTÉRIM"], []),
]
GENERIQUES = ["TABAC", "PMU", "KEBAB", "PHARMACIE", "COIFFEUR", "SUPÉRETTE", "BAR DU COIN", "LAVERIE"]
PALETTES = [["#F7D6BF", "#F9E79F", "#AED6F1", "#D7BDE2", "#A9DFBF", "#F5B7B1"],   # pastel
            ["#E74C3C", "#F1C40F", "#3498DB", "#2ECC71", "#E67E22", "#9B59B6"],   # vif
            ["#F6E7D2", "#E9C46A", "#F4A261", "#E76F51", "#FFFFFF", "#2A9D8F"],   # méditerranée
            ["#ECEFF4", "#88C0D0", "#81A1C1", "#D8DEE9", "#BF616A", "#A3BE8C"]]   # nordique
AMBIANCES = {   # toujours en plein jour (lisible, gai, saturé) : midi ou après-midi ensoleillé — jamais la nuit
    "midi": {"sun_rot": [35, 6, 30], "sun_color": "#FFF6E8", "sun_energy": 3.8, "hdri": "jour", "sky": "#8CCBFF"},
    "golden": {"sun_rot": [48, 8, 40], "sun_color": "#FFEBCF", "sun_energy": 3.8, "hdri": "jour", "sky": "#9CCBF5"},
}


EXPOSITION = -0.3
# Durifville : identité cosmique (planètes, antennes, cristaux) sous un ciel pastel de plein jour : la caméra voit
# un dégradé bleu → rose ; les visages sont éclairés par un ciel presque blanc (jamais teinté violet).
CIEL_COSMIQUE = {"sky": "#E4ECFF", "sky_strength": 1.0, "sky_top": "#8FCBFF", "sky_horizon": "#FFD6F0",
                 "sun_color": "#FFF4FB"}


def theme_of(script: dict) -> tuple[list, list]:
    """Commerces et accessoires liés au contenu de l'épisode (d'après les mots du script)."""
    txt = " ".join(n["text"] for n in script.get("narration_segments", [])).lower()
    shops, props = [], []
    hits = sorted(((len(re.findall(pat, txt)), i) for i, (pat, _, _) in enumerate(THEMES)), reverse=True)
    for n, i in hits:                                # le sujet principal (le plus cité) d'abord
        if n:
            shops += [x for x in THEMES[i][1] if x not in shops]
            props += [x for x in THEMES[i][2] if x not in props]
    return shops, props


def villes_brique() -> dict:
    """Identité des villes en style briques (données de blender/monde.py, lisibles hors de Blender)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lbf_monde", Path(__file__).resolve().parents[1] / "blender" / "monde.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.VILLES


def city_set_v3(city: str, seed: str, script: dict) -> dict:
    """Une ville différente à chaque épisode : ambiance, palette, hauteurs, densité, commerces liés au sujet,
    grand nom de la ville en lettres 3D. Même plan général (les scènes gardent leurs emplacements).
    Style « briques » (STYLE_VILLE=brique, pas encore activé en production : rendu 2× plus lent) : la ville du candidat — la France sous lui, exagérée —
    avec son monument, ses drapeaux, ses couleurs ; la graine de l'épisode choisit le quartier montré."""
    base = city_set_v2(city)
    r = random.Random("ville-" + seed)
    th = villes_brique().get(city) if config.get("STYLE_VILLE") == "brique" else None
    pal = th["couleurs"] if th else r.choice(PALETTES)
    shops, props = theme_of(script)
    noms = shops + [g for g in r.sample(GENERIQUES, len(GENERIQUES))]
    out = []
    for el in base["set"]:
        el = dict(el)
        if el["type"] == "house":
            if r.random() < 0.7 and noms:           # la plupart des maisons deviennent des commerces (sujet d'abord)
                el = {"type": "shop", "id": f"commerce_{len(out)}", "at": el["at"], "rot": el.get("rot", 0),
                      "size": [9, 7, round(r.uniform(5.5, 7.5), 1)], "name": noms.pop(0), "color": r.choice(pal)}
            else:
                el["color"] = r.choice(pal)
                el["roof"] = r.choice(["#D9483B", "#8E5B45", "#3B4A5A", "#C0392B"])
        elif el["type"] == "building":
            el["color"] = r.choice(pal)
            sz = list(el.get("size", [12, 10, 12]))
            sz[2] = round(r.uniform(9, 20), 1)
            el["size"] = sz
        elif el["type"] == "tree":
            el["height"] = round(r.uniform(4, 6.5), 1)
            el["color"] = r.choice(["#3FA34D", "#6BBF59", "#2E8B57", "#8BC34A"])
        elif el["type"] == "flag" and th:
            el["img"] = th["drapeaux"][len(out) % len(th["drapeaux"])]
            el["w"] = 2.4
        out.append(el)
    for y in range(-26, -112, -11):                  # avenue vivante : voitures garées, lampadaires, bancs
        for side in (-1, 1):
            if abs(y + 50) < 8 or abs(y + 92) < 8:
                continue
            roll = r.random()
            if roll < 0.35:
                out.append({"type": "car", "at": [side * 7.6, y + r.uniform(-2, 2)], "rot": 90 if side > 0 else -90,
                            "color": r.choice(["#EF233C", "#1649FF", "#F2B134", "#FFFFFF", "#2ECC71", "#FF6FB5", "#222831"])})
            elif roll < 0.65:
                out.append({"type": "lamp", "at": [side * 9.6, y]})
            elif roll < 0.8:
                out.append({"type": "bench", "at": [side * 9.8, y], "rot": 90 * side})
    for x in list(range(-110, -20, 12)) + list(range(22, 112, 12)):   # rues transversales animées aussi
        for side in (-1, 1):
            roll = r.random()
            if roll < 0.3:
                out.append({"type": "car", "at": [x + r.uniform(-2, 2), side * 7.6], "rot": 0 if side > 0 else 180,
                            "color": r.choice(["#EF233C", "#1649FF", "#F2B134", "#FFFFFF", "#2ECC71", "#222831"])})
            elif roll < 0.6:
                out.append({"type": "lamp", "at": [x, side * 9.6]})
            elif roll < 0.75:
                out.append({"type": "tree", "at": [x, side * 11.5], "height": round(r.uniform(4, 6), 1),
                            "color": r.choice(["#3FA34D", "#6BBF59", "#2E8B57"])})
    for i, pr in enumerate(props[:3]):              # accessoires du sujet sur la place
        out.append({"type": pr, "id": f"theme_{i}", "at": [(-1) ** i * (16 + 3 * i), 34 + 2 * i], "rot": 180})
    out.append({"type": "text3d", "id": "nom_ville", "text": city.upper(), "size": 4.2, "at": [-20, 96, 6],
                "color": "#FFFDF7", "emit": 0.4, "extrude": 0.35, "trot": [90, 0, 0]})
    amb = r.choice(list(AMBIANCES))
    mood = dict(base["mood"])
    mood.update(AMBIANCES[amb])
    mood["ambiance"] = amb
    # plein jour, couleurs franches (vue « Standard » : AgX délavait les couleurs) ; sans HDRI, ciel bleu dégradé
    mood.update(view="Standard", exposure=EXPOSITION, hdri_strength=0.85, sky_top="#4FA9FF", sky_horizon="#D4EEFF")
    if th:
        # villes en briques : ciel dégradé maîtrisé (jamais un ciel HDRI délavé ou sombre), le même en local et en
        # production ; l'éclairage vient du soleil, du ciel uni « sky », du contre-jour et de l'appoint des visages
        mood.update(hdri="", sky_strength=1.0)
        tenue = tenue_of(script.get("tenue"))      # la statue de la ville porte aussi la tenue de l'épisode
        out.append({"type": "monde", "id": "monde", "ville": city, "seed": seed,
                    "maire": {**MAYORS[city], "tenue": tenue} if tenue and city in MAYORS else MAYORS.get(city)})
        mood.update(style="brique", ville=city)
        if th.get("sepia"):        # Zemmourville : la France de 1965, ciel et soleil sépia
            # 23/12 : tout était ocre (galette orange sur ciel ocre, papier jaune) ; carte postale passée à la place :
            # ciel bleu-vert délavé, horizon crème, lumière chaude mais blancs lisibles
            mood.update(hdri="", sky="#E6DAC0", sky_strength=1.0, sun_color="#FFE0AE", sky_top="#8DBDBE",
                        sky_horizon="#F8E9C6")
        if th.get("cosmos"):       # Durifville : ciel pastel de plein jour (planètes géantes : blender/monde.py)
            mood.update(hdri="", **CIEL_COSMIQUE)
    return {"city": city, "version": 3, "generated": True, "mood": mood, "set": out}


def _cover_still(script, shots, events):
    """Couverture v6 : jamais le même plan d'une vidéo à l'autre (le héros en gros plan partout tuait la grille).
    On tourne entre l'explosion, le maire qui annonce le pire, le maire au micro (le fait réel) et sa fuite."""
    segs = {s["id"]: s["text"] for s in script.get("narration_segments", [])}

    def shot_of(pred):
        return next((sh["id"] for sh in shots if any(pred(segs.get(n, "")) for n in sh.get("narration_ids", []))), None)
    cands = []
    ex = next((e for e in events if e.get("type") == "explosion" and e.get("shot")), None)
    if ex:
        cands.append({"shot": ex["shot"], "at": min(0.95, ex.get("at", 0.3) + 0.12)})
    for pred, at in ((lambda t: "le pire" in t, 0.55), (lambda t: t.startswith("Pourquoi"), 0.5)):
        sid = shot_of(pred)
        if sid:
            cands.append({"shot": sid, "at": at})
    if len(shots) >= 4:
        cands.append({"shot": shots[-3]["id"], "at": 0.6})          # la chute ou la fuite du maire
    pick = cands[sum(map(ord, script["id"])) % len(cands)] if cands else {"shot": shots[0]["id"], "at": 0.6}
    return {"name": "still_cover", **pick}


def plan(script: dict) -> dict:
    city = script["city"]
    ensure_set_v2(city)
    rnd = random.Random(script["id"])
    segs = {s["id"]: s for s in script["narration_segments"]}
    extra, events, stickers, bubbles, shots, warnings = [], [], [], [], [], []
    global TEE_LINES
    PRODUCT = product_for(script)
    TEE_LINES = slogan_of(PRODUCT)
    mayor_spot = None
    v6 = bool(script.get("format_v6"))
    heros = {**HERO_V6, **(script.get("heros") or {})}
    hero_look = {**HERO_V6["look"], **(heros.get("look") or {})} if v6 else {}
    cartes = []
    n_sc = len(script["scenes"])
    first_close_done = False
    histoire = bool(script.get("format_histoire"))     # format histoire (20/12) : un plan = ce que dit la voix
    badges = []
    ctx_h = {"city": city, "rnd": rnd, "extra": extra, "events": events, "bubbles": bubbles, "badges": badges,
             "shots": shots, "hero_look": hero_look, "rival": script.get("rival"), "decor": script.get("decor")}
    for k, sc in enumerate(script["scenes"]):
        is_cta = k == n_sc - 1
        spot = SPOTS[k % len(SPOTS)]
        cx, cy = spot
        props = [p if isinstance(p, str) else p.get("type", "") for p in sc.get("set", [])]
        unknown = [p for p in props if p and p not in CATALOG]
        if unknown:
            warnings.append(f"{sc['id']} : accessoires hors catalogue ignorés {unknown}")
        text_all = " ".join(segs[n]["text"] for n in sc["narration_ids"] if n in segs)
        if histoire:
            from . import histoire as H
            sc["mots"] = len(text_all.split())          # la durée de la réplique décide du nombre d'angles
            H.scene(ctx_h, sc, k, cx, cy)
            ca = sc.get("carte")
            if isinstance(ca, dict) and ca.get("type") in CARTES and ca.get("texte"):
                cartes.append({"style": ca["type"], "text": str(ca["texte"]).upper()[:30], "scene": sc["id"]})
            continue
        has_mayor = bool({"tribune", "lift_tribune", "mairie"} & set(props)) or re.search(r"\bmaire\b", text_all, re.I)
        # décor de la scène : 1 à 2 accessoires du catalogue derrière les personnages
        for i, pn in enumerate([p for p in props if p in CATALOG and p not in
                                {"ground", "road", "roundabout", "building", "mairie", "shop", "lamp", "tree",
                                 "car_orbit", "facade_row", "person", "mascot", "tshirt", "text3d", "sign",
                                 "tribune", "lift_tribune"}][:2]):
            d = {"type": pn, "id": f"{sc['id']}_{pn}", "at": [cx + (-4.5 if i == 0 else 4.5), cy + 3.5]}
            if pn in ("screen", "gps"):
                d.update(text=sc.get("onscreen_text") or " ", z=2.6)
            if pn in ("banner", "scroll", "bus") and sc.get("onscreen_text"):
                d["text"] = sc["onscreen_text"].upper()[:30]
            if pn == "car":
                d["rot"] = 90
            extra.append(d)
        texte = " ".join(segs[n]["text"] for n in sc.get("narration_ids", []) if n in segs)
        sc = illustrer(sc, texte, any(k in _sans_accents(texte.lower()) for k in _noms_maire(city)))
        acts = [a for a in sc.get("actions", []) if isinstance(a, dict)]
        gags = [g for g in sc.get("gags", []) if isinstance(g, dict)]
        for gi, g in enumerate(gags[:2]):
            gx, gy = (cx + 3.6, cy + 4.5) if gi == 0 else (cx - 3.6, cy + 4.0)
            if g.get("type") == "affiche":
                extra.append(affiche(city, f"{sc['id']}_aff{gi}", [gx, gy], g.get("texte")))
            elif g.get("type") == "chien":
                extra.append({"type": "chien", "id": f"{sc['id']}_chien", "at": [cx + 1.6, cy - 1.8], "rot": -35,
                              "tee": g.get("tee") or SURNAMES.get(city, "").split("|")[0],
                              "tee_color": PROPAGANDE.get(city, {}).get("bg", "#1649FF")})
            elif g.get("type") == "animal" and g.get("espece") in ("chat", "pigeon", "vache", "tortue", "mouton", "canard"):
                big = g["espece"] == "vache"
                extra.append({"type": "animal", "id": f"{sc['id']}_ani{gi}", "espece": g["espece"],
                              "at": [cx + (3.2 if big else 1.7), cy - (0.5 if big else 1.6)], "rot": -40,
                              "tee": g.get("tee") or SURNAMES.get(city, "").split("|")[0],
                              "tee_color": PROPAGANDE.get(city, {}).get("bg", "#1649FF")})
            elif g.get("type") == "perso" and g.get("qui") in ("alien", "robot", "bebe", "mamie"):
                look = {"alien": {"skin": "#7BE07B", "hair": "chauve_cotes", "hair_color": "#7BE07B", "shirt": "#C0C7D1"},
                        "robot": {"skin": "#B8C0CC", "hair": "court", "hair_color": "#8A93A3", "shirt": "#8A93A3",
                                  "pants": "#5E6676"},
                        "bebe": {"scale": 0.55, "hair": "court", "hair_color": "#C9A15B", "shirt": "#F78FB3"},
                        "mamie": {"hair": "chignon", "hair_color": "#D9D9D9", "shirt": "#B983FF", "glasses": True}}[g["qui"]]
                extra.append(_char(f"{sc['id']}_{g['qui']}", [cx - 2.6, cy - 1.4], 25, rnd,
                                   ["content", "choque"], hold="pancarte" if g["qui"] in ("bebe", "mamie") else None, **look))
            elif g.get("type") == "gilets_jaunes":   # foule en gilet jaune (sur le rond-point si c'est la scène)
                extra.append({"type": "crowd", "id": f"{sc['id']}_gj", "at": [cx - 2, cy - 7], "count": 10, "cols": 5,
                              "dx": 1.7, "dy": 1.7, "rot": 180, "shirt": "#F2D300", "hold": "pancarte",
                              "sign_texts": ["MACRON DÉMISSION", "RIC", "ON LÂCHE RIEN"],
                              "hold_ratio": 0.4, "faces": ["colere"], "seed": k + 21})
            elif g.get("type") == "panneau" and g.get("texte"):    # la loi absurde, en grand derrière le héros
                lines = _wrap2(g["texte"][:34])
                # en hauteur : visible AU-DESSUS de la tête du héros en gros plan (jamais masqué)
                if v6 and k == 0:
                    events.append({"type": "drop", "target": f"{sc['id']}_loi{gi}", "shot": f"{sc['id']}a",
                                   "at": 0.0, "height": 9.0, "dur": 0.38})
                extra.append({"type": "sign", "id": f"{sc['id']}_loi{gi}", "at": [cx + 0.4, cy + 5.2], "w": 5.8,
                              "h": 1.1 + 0.7 * len(lines), "z": 4.7, "bg": "#D7263D",
                              "lines": [{"text": l, "size": 0.5, "color": "#FFFDF7", "emit": 0.6} for l in lines]})
            elif g.get("type") == "prix" and g.get("texte"):
                extra.append({"type": "sign", "id": f"{sc['id']}_prix{gi}", "at": [gx, gy - 1], "w": 3.4, "h": 1.3,
                              "z": 1.4, "bg": "#FFFDF7",
                              "lines": [{"text": g["texte"].upper()[:20], "size": 0.42, "color": "#C8102E", "emit": 0.4}]})
        if not any(g.get("type") in ("affiche", "panneau") for g in gags):
            extra.append(affiche(city, f"{sc['id']}_affbg", [cx + 3.8, cy + 4.6]))   # propagande en fond
        if v6:   # habillage : du décor vivant derrière chaque scène (jamais entre la caméra et le sujet)
            r2 = random.Random(f"{script['id']}-{sc['id']}")
            for n_, side in enumerate((-1, 1, -1, 1, -1, 1)[: r2.randint(4, 6)]):
                kd = r2.choice(["tree", "lamp", "bench", "bin", "flag", "car", "tree", "lamp"])
                d = {"type": kd, "id": f"{sc['id']}_deco{n_}",
                     "at": [round(cx + side * r2.uniform(3.8, 9.0), 2), round(cy + r2.uniform(5.5, 11.0), 2)]}
                if kd == "tree":
                    d.update(height=round(r2.uniform(3.5, 6.0), 1),
                             color=r2.choice(["#4FA35A", "#6BBF59", "#3E8E4F", "#8BC34A"]))
                elif kd == "bench":
                    d.update(rot=180)
                elif kd == "bin":
                    d.update(color=r2.choice(["#2E7D4F", "#1649FF", "#EF233C"]))
                elif kd == "car":
                    d.update(rot=r2.choice([0, 180]),
                             color=r2.choice(["#EF233C", "#1649FF", "#F2B134", "#FFFFFF", "#2ECC71", "#FF6FB5"]))
                elif kd == "flag":
                    d.update(height=round(r2.uniform(5.0, 7.0), 1))
                extra.append(d)
        acts_v6 = sc.get("action") or []
        acts_v6 = [acts_v6] if isinstance(acts_v6, str) else list(acts_v6)
        first_shot = f"{sc['id']}a"
        if v6 and set(acts_v6) & {"fuite", "poursuite", "envol"}:
            has_mayor = True                 # l'action a besoin du maire à l'image
        for act in acts_v6 if v6 else []:   # de vraies actions à l'image (pas seulement des gestes)
            if act == "explosion":
                events.append({"type": "explosion", "pos": [cx + 0.5, cy + 4.5, 2.2], "shot": first_shot, "at": 0.3,
                               "seed": k})
            elif act in ("fuite", "poursuite") and has_mayor:
                events.append({"type": "walk", "target": f"{sc['id']}_maire", "shot": first_shot, "at": 0.25,
                               "dur": 1.4, "by": [10, -1], "swing": 45})
                if act == "poursuite":
                    events.append({"type": "walk", "target": f"{sc['id']}_foule", "shot": first_shot, "at": 0.4,
                                   "dur": 1.8, "by": [10, 6], "swing": 40})
            elif act == "envol" and has_mayor:
                events.append({"type": "move", "target": f"{sc['id']}_maire", "shot": first_shot, "at": 0.3,
                               "to": [cx, cy + 2.0, 16.0], "dur": 1.8})
            elif act == "chute":
                events.append({"type": "gesture", "target": f"{sc['id']}_maire" if has_mayor else f"{sc['id']}_hero",
                               "kind": "fall", "shot": first_shot, "at": 0.3, "until": 0.95})
        if v6 and isinstance(sc.get("carte"), dict) and sc["carte"].get("type") == "compteur":
            events.append({"type": "confettis", "pos": [cx, cy], "shot": f"{sc['id']}a", "at": 0.0,
                           "n": 70, "seed": k})
        ca = sc.get("carte")
        if v6 and isinstance(ca, dict) and ca.get("type") in CARTES and ca.get("texte"):
            cartes.append({"style": ca["type"], "text": str(ca["texte"]).upper()[:30], "scene": sc["id"]})
        # le politicien est à l'écran quand on parle de lui (moquerie de la personne) ou quand il doit agir
        if any(a.get("who") == "maire" for a in acts) or (k > 0 and not is_cta and
                                                         re.search(SURNAMES.get(city, "^$"), text_all)):
            has_mayor = True
        hold_of = {a.get("who"): a["objet"] for a in acts if a.get("objet") in OBJETS}
        manif = any(a.get("geste") == "manif" for a in acts)
        if manif:
            extra.append({"type": "crowd", "id": f"{sc['id']}_manif", "at": [cx + 3, cy - 6], "count": 10, "cols": 5,
                          "dx": 1.8, "dy": 1.8, "rot": 90, "hold": "pancarte", "hold_ratio": 0.7,
                          "sign_texts": [x for x in [(sc.get("onscreen_text") or "")[:14]] if x]
                          + PROPAGANDE.get(city, {}).get("slogans", [])[:2],
                          "faces": [rnd.choice(["colere", "choque"])], "seed": k + 11})
        faces_of = {w: [a["visage"] for a in acts if a.get("who") == w and a.get("visage") in VISAGES]
                    for w in ("maire", "perso", "foule")}
        hero = f"{sc['id']}_hero"
        mood = mood_of(text_all)
        if has_mayor:
            mayor_spot = spot
            extra.append({"type": "tribune", "id": f"{sc['id']}_pupitre", "at": [cx, cy + 0.9], "scale": 1.25,
                          "color": "#1649FF", **({"label": "MAIRE"} if v6 else {})})
            md = dict(MAYORS[city])
            md.update(script.get("mayor_look") or {})   # apparence propre à l'histoire (ex. maire en sucre)
            md.update(sc.get("mayor_look") or {})       # … et propre à la scène (ex. il rapetisse en fondant)
            md["faces"] = list(dict.fromkeys(md["faces"] + faces_of["maire"]))
            if hold_of.get("maire"):
                md["hold"] = hold_of["maire"]
            extra.append({"type": "char", "id": f"{sc['id']}_maire", "at": [cx, cy + 2.0], **md})
            extra.append({"type": "crowd", "id": f"{sc['id']}_foule", "at": [cx, cy - 9], "count": 8, "cols": 4,
                          "dx": 1.9, "dy": 1.9, "rot": 180,
                          "faces": (faces_of["foule"][:1] or [rnd.choice(["colere", "choque", "blase"])]),
                          "hand_up_ratio": 0.5, "seed": k + 3})
            extra.append(_char(hero, [cx - 1.6, cy - 4.0], 182, rnd, list(dict.fromkeys([mood, "choque"] + faces_of["perso"])),
                               hand_up=not hold_of.get("perso"), **({"hold": hold_of["perso"]} if hold_of.get("perso") else {}),
                               **hero_look))
        else:
            extra.append(_char(hero, [cx, cy], 0, rnd,
                               list(dict.fromkeys([mood, "choque" if mood != "choque" else "blase"] + faces_of["perso"])),
                               hold=hold_of.get("perso") or (None if v6 else rnd.choice([None, None, "phone", "verre", "baguette"])),
                               **hero_look))
            wear = {} if (k % 2 or v6) else {"shirt": "#111827", "tee": {"lines": TEE_LINES, "ink": "#FFFDF7", "size": 0.13}}
            extra.append(_char(f"{sc['id']}_b", [cx - 2.4, cy + 1.6], 15, rnd, [rnd.choice(["blase", "content", "neutre"])],
                               **wear))
            extra.append(_char(f"{sc['id']}_c", [cx + 2.5, cy + 1.2], -20, rnd, [rnd.choice(["blase", "fier", "choque"])]))
        # un plan par phrase, alternance large / gros plan
        for j, nid in enumerate(sc["narration_ids"]):
            sid = f"{sc['id']}{'abcdefgh'[j]}"
            t = segs[nid]["text"] if nid in segs else ""
            wide = (j % 2 == 0 and (k == 0 or sc.get("camera") in ("descend", "orbit", "street_dolly"))) and not (k == 0 and j == 0 and first_close_done)
            if k == 0 and j == 0:
                wide = False  # un visage dès la première seconde
                first_close_done = True
            cin = cine(sc.get("camera") or ["orbit", "dolly_in", "descend", "whip"][k % 4], cx, cy + 1)
            if has_mayor and j == 0 and k % 2 == 1 and k > 0 and cin:
                keys, wide = cin, True     # une scène sur deux : plan cinématique large, le maire dans le décor
            elif has_mayor:
                if j % 2 == 0 and v6:          # contre-plongée sur le maire (le pouvoir… avant la chute)
                    keys = [{"t": 0, "loc": [cx + 0.9, cy - 4.2, 1.7], "look": [cx, cy + 2.0, 3.0]},
                            {"t": 1, "loc": [cx + 0.6, cy - 3.4, 1.8], "look": [cx, cy + 2.0, 3.0]}]
                elif j % 2 == 0:
                    keys = [{"t": 0, "loc": [cx + 0.5, cy - 3.4, 3.3], "look": [cx, cy + 2.0, 2.85]},
                            {"t": 1, "loc": [cx + 0.4, cy - 2.8, 3.2], "look": [cx, cy + 2.0, 2.85]}]
                else:
                    keys = [{"t": 0, "loc": [cx - 1.2, cy - 1.2, 2.8], "look": [cx - 1.6, cy - 4.0, 2.6]},
                            {"t": 1, "loc": [cx - 1.3, cy - 1.6, 2.75], "look": [cx - 1.6, cy - 4.0, 2.6]}]
                q = _quote(t)
                if q and j % 2 == 0:
                    bubbles.append({"text": q, "shot": sid, "at": 0.05, "x": 560, "y": 430, "tail": [530, 560]})
                    events.append({"type": "talk", "target": f"{sc['id']}_maire", "rest": MAYORS[city]["faces"][0],
                                   "open": MAYORS[city]["faces"][1], "shot": sid, "at": 0.05, "until": 0.9})
            elif wide:
                keys = cine(sc.get("camera", ""), cx, cy) or \
                    [{"t": 0, "loc": [cx + 7, cy - 16, 11], "look": [cx, cy, 1.5]},
                     {"t": 1, "loc": [cx + 4, cy - 11, 6], "look": [cx, cy, 2]}]
            else:
                keys = [{"t": 0, "loc": [cx + 0.6, cy - 3.6, 2.95], "look": [cx, cy, 2.65]},
                        {"t": 1, "loc": [cx + 0.4, cy - 2.9, 2.85], "look": [cx, cy, 2.65]}]
            if any(a.get("who") == "foule" or a.get("geste") == "manif" for a in acts) and j == 0 \
                    and not (v6 and k == 0):          # v6 : la 1re image reste un gros plan avec le panneau de la loi
                # la foule / la manif doit se voir : plan large en plongée sur toute la scène
                keys = cine(sc.get("camera", "") if sc.get("camera") in ("orbit", "descend", "crane", "whip") else "",
                            cx, cy - 3) or \
                    [{"t": 0, "loc": [cx + 6, cy - 19, 9], "look": [cx, cy - 3, 1.6]},
                     {"t": 1, "loc": [cx + 4, cy - 15, 7], "look": [cx, cy - 3, 1.8]}]
                wide = True
            if v6 and not (k == 0 and j == 0):      # caméra de cinéma, choisie selon ce qui se passe
                low = _plain(t) if "_plain" in globals() else t.lower()
                tgt = keys[-1]["look"] if keys else [cx, cy, 2.65]
                mv = None
                if "sauf moi" in low or "j'avais un plan" in low:
                    mv = "hero_low"
                elif "le pire" in low or "explos" in low:
                    mv = "vertigo" if "le pire" in low else "pull_out"
                elif sc.get("carte", {}).get("type") == "compteur" if isinstance(sc.get("carte"), dict) else False:
                    mv = "pull_out"
                elif not has_mayor and not wide:
                    mv = CINE_CYCLE[(k + j) % len(CINE_CYCLE)]
                elif has_mayor and j % 2 == 1:
                    mv = "arc" if k % 2 else "push_in"
                if mv:
                    keys = cine_v6(mv, tgt) or keys
                    wide = mv in ("pull_out", "crane_up")
            shots.append({"id": sid, "narration_ids": [nid], "keys": keys,
                          "lens": ((24 if wide else 42) if not (k == 0 and j == 0) else 30) if v6 else (26 if wide else 33),
                          "lead_in": 0.08 if shots else 0.05, "tail": 0.12, "dof": bool(v6 and not wide), "fstop": 2.8,
                          "comic_action": sc.get("comic_action", "")})
            if j == len(sc["narration_ids"]) - 1 and not has_mayor:
                events.append({"type": "face", "target": hero, "expr": "choque" if mood != "choque" else "blase",
                               "shot": sid, "at": 0.7})
        scene_shots = [x["id"] for x in shots if x["id"].startswith(sc["id"]) and x["id"][len(sc["id"]):] in "abcdefgh"]
        targets = {"maire": f"{sc['id']}_maire" if has_mayor else None, "perso": hero,
                   "foule": f"{sc['id']}_foule" if has_mayor else None}
        for i, a in enumerate(acts):
            tgt = targets.get(a.get("who"))
            if not tgt or not scene_shots:
                continue
            sid = scene_shots[min(int(a.get("plan", 0)), len(scene_shots) - 1)]
            at = float(a.get("quand", 0.15))
            if a.get("visage") in VISAGES and a.get("who") != "foule":
                events.append({"type": "face", "target": tgt, "expr": a["visage"], "shot": sid, "at": at})
            if a.get("geste") == "manif":
                events.append({"type": "walk", "target": f"{sc['id']}_manif", "shot": sid, "at": at,
                               "dur": 3.0, "by": [-7, 0]})
            elif a.get("geste") in GESTES:
                events.append({"type": "gesture", "target": tgt, "kind": a["geste"], "shot": sid, "at": at,
                               "until": float(a.get("jusqua", 0.95))})
        label = sticker_text(sc.get("onscreen_text", ""), [segs[n] for n in sc["narration_ids"] if n in segs])
        if label:
            stickers.append({"text": label[:28], "shot": shots[-1]["id"] if len(sc["narration_ids"]) == 1
                             else f"{sc['id']}a", "at": 0.25, "x": rnd.choice([520, 560, 600]),
                             "y": rnd.choice([560, 600, 640]), "rot": rnd.choice([-9, -7, 6, 8])})
    habiller(extra, script)
    # pas d'étiquette sur le 1er plan (accroche écrite) ni sur le dernier (carte de fin) : lisibilité
    if shots:
        first_id, last_id = shots[0]["id"], shots[-1]["id"]
        stickers = [st for st in stickers if st["shot"] not in (first_id, last_id)]
    if v6:
        first_of = {}
        for sh in shots:
            first_of.setdefault(sh["id"][:-1], sh["id"])
        last_of = {sh["id"][:-1]: sh["id"] for sh in shots}
        for c in cartes:
            c.update(shot=first_of.get(c["scene"], shots[0]["id"]), at=0.0,
                     until_shot=last_of.get(c["scene"], shots[0]["id"]), until=1.0)
        # chaque scène n'est visible que pendant ses plans (les emplacements reviennent toutes les 6 scènes)
        order = [sc["id"] for sc in script["scenes"]]
        for k, sid_ in enumerate(order):
            if sid_ not in first_of:
                continue
            nxt = order[k + 1] if k + 1 < len(order) and order[k + 1] in first_of else None
            for x in extra:
                if str(x.get("id", "")).startswith(sid_ + "_"):
                    events.append({"type": "scene_life", "target": x["id"], "shot": first_of[sid_], "at": 0.0,
                                   **({"until_shot": first_of[nxt]} if nxt else {})})
    for i, y in enumerate((-30, -62, -84)):
        extra.append(affiche(city, f"rue_aff{i}", [9.6 if i % 2 else -9.6, y], rot=0))
    # insert produit (muet) puis plan final aérien avec carte de fin
    slogan = TEE_LINES
    sx, sy = SHOP_SPOT
    extra += [] if v6 else [{"type": "mascot", "id": "coq", "at": [sx - 2.5, sy, 0.95], "rot": 10, "scale": 0.82,
               "shirt": {"color": "#111827", "lines": slogan}},
              {"type": "tshirt", "id": "tee", "at": [sx + 3, sy, 2.6], "rot": -8, "scale": 1.15, "color": "#FFFFFF",
               "lines": slogan, "text_color": "#EF233C"}]
    last_nid = shots[-1]["narration_ids"]
    if not v6:
        shots.insert(len(shots) - 1, {"id": "sprod", "narration_ids": [], "dur": 2.2, "lens": 34, "dof": False,
                                  # travelling avant sur le t-shirt (le produit remplit le cadre à la fin du plan)
                                  "keys": [{"t": 0, "loc": [sx + 1.6, sy - 10.0, 3.2], "look": [sx + 2.2, sy + 0.5, 2.5]},
                                           {"t": 1, "loc": [sx + 2.6, sy - 6.6, 2.8], "look": [sx + 2.9, sy + 0.5, 2.55]}]})
    if not v6:
        stickers.append({"text": "CE T-SHIRT EXISTE VRAIMENT", "shot": "sprod", "at": 0.05, "x": 540, "y": 430, "rot": -6})
        stickers.append({"text": "LIEN EN BIO", "shot": "sprod", "at": 0.35, "x": 560, "y": 560, "rot": 5})
    if not histoire:
        shots[-1]["keys"] = [{"t": 0, "loc": [10, -40, 14], "look": [0, -10, 3]}, {"t": 1, "loc": [12, -62, 46], "look": [0, -5, 2]}]
        shots[-1]["lens"] = 24
    shots[-1]["tail"] = 1.0
    num = re.search(r"(\d+)$", script["id"])
    ep = {
        "city_set": city_set_v3(city, script["id"], script) if script.get("format_v6") else None,
        "id": script["id"], "version": 2, "city_id": city, "season": 1,
        "episode_number": int(num.group(1)) if num else 0, "format": script.get("format", "A"),
        "length": "court", "caption_style": "words", "voice_length_scale": script.get("voice_length_scale", 0.88),
        "title_cover": script["title_cover"], "hook_variants": script.get("hook_variants", []),
        "selected_hook": script.get("selected_hook", 0), "ending_variants": script.get("ending_variants", []),
        "selected_ending": script.get("selected_ending", 0), "narration_segments": script["narration_segments"],
        "scenes": shots, "events": events, "extra_set": extra, "stickers": stickers, "bubbles": bubbles,
        "endcard": ({"title": "Abonne-toi", "sub": "pour la prochaine histoire", "at": 0.35}
                    if script.get("format_v5") or v6
                    else {"title": "Abonne-toi", "sub": f"prochaine ville : {NEXT_CITY[city]} · t-shirt en bio", "at": 0.35}),
        "format_v5": bool(script.get("format_v5")), "style_voix": script.get("style_voix"),
        "format_v6": v6, "format_court": bool(script.get("format_court")), "tenue": script.get("tenue"),
        "format_histoire": histoire, "refonte": script.get("refonte"), "badges": badges, "partie": script.get("partie"),
        "saga": script.get("saga"),
        "serie": script.get("serie"), "question": script.get("question"), "reperes": script.get("reperes", []),
        "mot_gag": script.get("mot_gag") if v6 else None, "cartes": cartes,
        "heros": heros if v6 else None,
        "partage": script.get("partage") if v6 else None,
        "ouvertures": [str(x).strip()[:60] for x in (script.get("ouvertures") or []) if str(x).strip()][:3] if v6 else [],
        "loi": next((g.get("texte") for g in (script["scenes"][0].get("gags") or []) if g.get("type") == "panneau"), None)
        if v6 and script.get("scenes") else None,
        "stills": [({"name": "still_cover", "shot": next((sh["id"] for sh, sc_ in zip(shots, script["scenes"])
                                                          if str(sc_.get("image", "")).startswith(("objet", "lieu"))),
                                                         shots[0]["id"]), "at": 0.6} if histoire else
                    _cover_still(script, shots, events)) if v6 else {"name": "still_cover", "shot": shots[0]["id"], "at": 0.6}],
        "cover_still": "still_cover", "cover_variant": sum(map(ord, (script.get("saga") or {}).get("id") or script["id"])) % 12,
        "cta_primary": script.get("cta_primary"), "cta_commercial": script.get("cta_commercial"),
        "sources": script.get("sources", []), "claims": script.get("claims", []), "product_ids": [PRODUCT],
        "disclosure": "", "editorial_status": "scripted", "render_profile": "final", "scheduled_at": None,
        "planner": "v2", "planner_warnings": warnings, "synopsis_id": script.get("synopsis_id"),
        "editorial_notes": script.get("editorial_notes", ""),
    }
    cs = ep.get("city_set") or {}
    if cs.get("mood", {}).get("style") == "brique":     # décor des scènes : drapeaux de la ville aussi
        drap = villes_brique()[city]["drapeaux"]
        for i, d in enumerate(d for d in extra if d.get("type") == "flag" and not d.get("img")):
            d["img"] = drap[i % len(drap)]
    from . import provocation
    return provocation.apply(ep)


def plan_file(script_path: Path) -> Path:
    s = json.loads(Path(script_path).read_text(encoding="utf-8"))
    ep = plan(s)
    out = config.CONTENT / "episodes" / f"{ep['id']}.json"
    out.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        o = plan_file(Path(a))
        e = json.loads(o.read_text(encoding="utf-8"))
        print(o.name, len(e["scenes"]), "plans ; avertissements :", e["planner_warnings"])
