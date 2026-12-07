"""Auteur automatique (format v6 « Dans cette ville » par défaut ; v4 avec --format v4), dans GitHub Actions, avec Google Gemini (clé gratuite GEMINI_API_KEY).

Une petite salle d'écriture :
1. un fait RÉEL et SOURCÉ, jamais utilisé en v4, est tiré de la banque (plus de 600 faits déjà vérifiés) ;
2. Gemini écrit 3 versions d'une histoire en format v4 autour de ce fait (règles, principes viraux, scripts
   de référence en exemple) ;
3. un second appel joue le critique impitoyable et note chaque version ; on ne garde que la meilleure, et
   seulement si elle atteint la note minimale (sinon on recommence, au plus 3 fois) ;
4. contrôles automatiques : vocabulaire du moteur 3D, fait repris fidèlement (chiffres, citation), format v4,
   contrôle éditorial. Rien n'est inventé sur les faits : le fait cité vient de la banque, le reste est fiction.

Usage : python -m lbf.auteur [--n 3] [--stock 6] [--force]
  écrit jusqu'à n scripts si moins de « stock » scripts v4 restent à fabriquer (--force : écrit quand même).
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import random
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import config, editorial, planner_v2, viral_lint

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELS = ["gemini-3.1-pro-preview", "gemini-3-flash-preview", "gemini-2.5-flash"]  # 2.5 Pro et 3 Pro retirés par Google
_EPUISES: set = set()   # modèles dont le quota du jour est épuisé (sautés pour le reste du passage)
SCRIPTS = config.CONTENT / "scripts"
AUTO = SCRIPTS / "bank_auto"
USED = config.ROOT / "state" / "faits_utilises.json"
LOG = config.ROOT / "state" / "auteur_log.json"
NOTE_MIN = float(config.get("AUTEUR_NOTE_MIN") or 8.0)

PREFIX = {"zemmourville": "zmv", "marineville": "mrv", "bardellaville": "bdv", "glucksmannville": "glv",
          "melenchonville": "mlv", "macronville": "mcv", "rinerville": "rnv", "durifville": "dfv", "lisnardville": "lsv"}
NAMES = {"bardellaville": "Bardella", "melenchonville": "Mélenchon", "macronville": "Macron", "zemmourville": "Zemmour",
         "marineville": "Marine Le Pen", "glucksmannville": "Glucksmann", "durifville": "Sylvain Durif",
         "rinerville": "Teddy Riner", "lisnardville": "David Lisnard"}
RIVAL_CAMP = {"melenchonville": "le RN de Bardella", "bardellaville": "les Insoumis de Mélenchon",
              "glucksmannville": "les Insoumis", "macronville": "le RN et les gilets jaunes",
              "zemmourville": "le RN de Marine", "marineville": "les zemmouriens", "durifville": "les macronistes",
              "rinerville": "le RN de Bardella", "lisnardville": "les Insoumis"}
PRODUCT = {"melenchonville": "absurde-melenchon", "bardellaville": "absurde-bardella",
           "glucksmannville": "absurde-glucksmann", "macronville": "absurde-macron", "zemmourville": "absurde-zemmour",
           "marineville": "absurde-marine"}
MAIN = ["macronville", "melenchonville", "bardellaville", "glucksmannville", "marineville", "zemmourville"]

CAMERAS = ["dolly_in", "closeup", "orbit", "street_dolly", "descend", "return"]
DECORS = ["person", "sign", "shop", "text3d", "ground", "mairie", "banner", "tribune", "tshirt", "table", "screen",
          "road", "building", "car", "ring_light", "tree", "lamp", "roundabout", "facade_row", "fountain", "bench",
          "bus", "mascot", "bin", "traffic_light"]
ANIMAUX = ["chat", "pigeon", "vache", "tortue", "mouton", "canard"]
PERSOS = ["alien", "robot", "bebe", "mamie"]
REFERENCES = ["glucksmannville/glv-u07", "zemmourville/zmv-u07", "marineville/mrv-u07", "macronville/mcv-u07"]

CONSIGNES = """Tu es le meilleur auteur satirique de France, au niveau des plus grands sketchs viraux. Tu écris pour
« Le Bordel Français » : des Reels Instagram de 25-30 s en animation 3D (personnages cubiques), voix off
sarcastique, qui se moquent des politiciens français. Objectif : que les gens regardent jusqu'au bout, rient
fort, et ENVOIENT la vidéo à un ami (le signal n°1 de l'algorithme Instagram), et que le camp adverse commente.

FORMAT V4 (obligatoire) :
- UNE seule SITUATION PRÉCISE et concrète (un lieu, un moment, un enjeu) : un repas de Noël, un mariage, un
  plateau télé, une dédicace, un aéroport, une soirée électorale… PAS une liste d'idées.
- Réplique 1 = ACCROCHE (≤ 12 mots) : on plonge directement dans la situation, avec le nom du politicien et
  l'image la plus absurde, sans l'expliquer (fossé de curiosité : on DOIT vouloir savoir pourquoi).
  Exemples : « 20 h, plateau télé : Glucksmann est en train de fondre. » / « Soirée électorale : Zemmour
  fixe la télé. Il attend le sursaut. »
- Le FAIT RÉEL fourni est repris fidèlement dans une réplique (ses chiffres, dates et citations exacts), sans
  rien y ajouter de faux. C'est lui qui déclenche ou explique l'absurde.
- Chaque réplique DÉCOULE de la précédente : lien « mais » (un obstacle, un retournement) ou « donc » (une
  conséquence), parfois « car ». Jamais « et puis ». Chaque tentative du personnage empire la situation :
  escalade absurde, de plus en plus énorme, mais toujours logique dans son monde.
- Avant-dernière réplique = CHUTE : un retournement qui vise la PERSONNE (son ego, sa contradiction, son bilan,
  son positionnement), drôle et cinglant. C'est la phrase qu'on cite en commentaire.
- Dernière réplique = « Envoie ça au pote qui… » : un pote PRÉCIS et reconnaissable (pas « qui vote X »).
  Idéalement, elle fait ÉCHO à l'accroche (mêmes mots, même image) pour que la vidéo BOUCLE sans couture et
  soit revue plusieurs fois (le temps de visionnage est le signal n°1). Le dernier plan reprend le décor du 1er.
- Le texte à l'écran du dernier plan est une QUESTION CLIVANTE entre deux camps (« TEAM X OU TEAM Y ? ») :
  elle déclenche les commentaires.
- Rythme : un changement de plan, d'image ou de son toutes les 2-3 secondes (rupture de motif).
- Provoque le camp adverse : {rival} doit en prendre pour son grade dans l'histoire, sans insulte.
- Ton : ultra provocateur, insolent, absurde, très drôle, références et mèmes français connus. Phrases
  courtes et orales (≤ 16 mots), 7 à 9 répliques au total, 75 à 88 mots AU TOTAL (compte-les !).
  L'accroche fait 12 mots MAXIMUM (compte-les). Champ « lien » : « accroche » pour la 1re, « car », « donc » ou
  « mais » pour toutes les suivantes (la chute est un « mais »), « cta » pour la dernière.
- AUCUN élément gratuit : chaque animal, objet, personnage sert l'histoire et doit pouvoir se VOIR à l'écran.

INTERDITS : fausse citation, délit ou affaire inventés, vie privée, physique réel, origine, religion, sexualité,
handicap, appel à voter, le mot « suicide », toute accusation de vol ou de crime.

CE QUE LE MOTEUR 3D SAIT MONTRER (n'utilise RIEN d'autre) :
- caméras : {cameras}
- décors : {decors}
- le politicien (« maire ») et une foule ; gestes : {gestes} ; visages : {visages} ;
  objets tenus : {objets}
- gags : affiche avec texte court, panneau de prix (texte court), animal ({animaux}), personnage ({persos}),
  foule en gilets jaunes
- taille du politicien par plan (1.0 = normal, 0.3 = minuscule, 1.6 = géant) pour montrer une transformation
- un texte court à l'écran par plan (≤ 5 mots, en MAJUSCULES)
"""

FORMAT = """Réponds en JSON strict : {"versions": [ ...3 versions... ]}. Chaque version :
{"titre": "≤ 4 mots", "situation": "lieu, moment, enjeu en une phrase",
 "lignes": [{"texte": "…", "lien": "accroche|car|donc|mais|cta", "fait": true si c'est la réplique du fait réel,
   "ecran": "TEXTE ÉCRAN", "camera": "…", "decor": ["…"], "maire": {"geste": "…", "visage": "…", "objet": "…"} ou null,
   "foule": {"geste": "…", "visage": "…", "objet": "…"} ou null,
   "gags": [{"type": "affiche", "texte": "…"} | {"type": "prix", "texte": "…"} | {"type": "animal", "espece": "…"}
            | {"type": "perso", "qui": "…"} | {"type": "gilets_jaunes"}],
   "taille_maire": nombre ou null}]}"""

JUGE = """Tu es un directeur d'écriture impitoyable (humour viral, Instagram, France). Note chaque version de 0 à 10
sur : drole (fait-on vraiment rire ?), absurde (escalade folle mais logique), situation (une seule situation
précise et claire), enchainement (chaque réplique découle de la précédente), accroche (on veut savoir la suite
dès la 1re seconde), chute (cinglante, vise la personne), provocation (le camp adverse va commenter), visuel
(tout se voit à l'écran). Sois sévère : 8 = vraiment excellent, 5 = moyen. Donne aussi « global ».
Réponds en JSON strict : {"notes": [{"version": 0, "drole": n, "absurde": n, "situation": n, "enchainement": n,
"accroche": n, "chute": n, "provocation": n, "visuel": n, "global": n, "critique": "une phrase"}]}"""


CONSIGNES_V6 = """Tu es le meilleur auteur d'histoires virales de France. Tu écris pour « Le Bordel Français » des Reels
Instagram de 55 à 80 s en animation 3D (personnages cubiques façon jeu vidéo), qui se MOQUENT d'un politicien
(ou d'une personnalité) et de son camp. Objectif : des millions de vues et de partages. On reproduit la recette
exacte des Reels d'animation « In this town… » à 2 M de vues (la mécanique, jamais leur texte) :

1. Phrase 1 (≤ 16 mots) = LA LOI ABSURDE du maire + l'enjeu du héros : « Dans cette ville, [loi]. Je suis
   cuit. » La loi est tirée du SUJET QUI A BUZZÉ fourni (le tic, la gaffe, la réplique culte du politicien).
2. Phrase 2 : le héros se présente : « Enzo, quatorze ans. » (carte « nom » : « ENZO, 14 »). Enzo est le héros
   récurrent de la chaîne, un ado normal, malin, pince-sans-rire, qui raconte à la 1re personne.
3. LISTE EN RAFALE (3 à 5 phrases très courtes) : la loi dans la vie de tous les jours (le bus, le boulanger,
   mamie, la météo, le prof, même le pigeon…), de plus en plus absurde (règle de trois, la dernière la pire).
4. LE MAIRE (le politicien, au pupitre) et POURQUOI il a fait cette loi : c'est le moment qui a buzzé. Si le
   sujet est VÉRIFIÉ, raconte-le fidèlement (date, lieu, citation exacte) dans UNE phrase marquée "fait": true.
5. AMENDE ou SANCTION ridicule et chiffrée (« trois cents euros par … »).
6. Carte « temps » « 1 SEMAINE PLUS TARD » : conséquences en rafale (3 victimes de la loi, une image chacune).
7. LA CRISE : « Puis le maire annonce le pire » : une échéance (demain, ce soir) qui rend la loi intenable.
8. « Tout le monde était cuit. Sauf moi. J'avais un plan. » (ou très proche).
9. LE PLAN d'Enzo (carte « temps » avec l'heure) : simple, malin, il brise la loi ; puis tout le monde le suit
   (« Puis le boulanger. Puis mamie. Puis le pigeon. »), en même temps, et le système du maire EXPLOSE.
10. FINAL ÉNORME CHIFFRÉ : 2 ou 3 cartes « compteur » (« AMENDES : 0 », « BUS À L'HEURE : 100 % »).
11. RETOURNEMENT : la loi (ou le tic du maire) se retourne contre LUI — la chute qu'on cite en commentaire.
12. Dernière phrase : « Partie 2 : … » (une promesse courte et drôle).

MOT-GAG : choisis le mot ou la réplique du buzz (ex. « nous verrons », « on attend toujours Teddy ») et
répète-le AU MOINS 6 FOIS, comme un refrain (il s'affiche en vert avec un bruitage à chaque fois).

RYTHME : 22 à 30 phrases (pas moins de 20 !), 150 à 205 mots AU TOTAL (compte-les), chaque phrase ≤ 14 mots,
orale, une image par phrase (toutes les 2-3 s). La 1re phrase contient le mot « interdit » ou « obligatoire ». Liens logiques « mais / donc / alors », jamais « et puis » vague. Humour : absurde
logique, sérieux total du narrateur, petits détails concrets, sous-entendus. On se moque du politicien et de
son camp, jamais de ses électeurs.

{science}

INTERDITS : fausse citation présentée comme réelle, affaire ou délit inventés, vie privée, physique, handicap ou
trouble de la parole, santé, origine, religion, sexualité, appel à voter, le mot « suicide ».

CE QUE LE MOTEUR 3D SAIT MONTRER (n'utilise RIEN d'autre) :
- caméras : {cameras}
- décors : {decors}
- personnages : le maire (au pupitre « MAIRE »), Enzo (« perso »), la foule ; gestes : {gestes} ; visages :
  {visages} ; objets tenus : {objets}
- gags : panneau (la loi en grand, texte ≤ 30 caractères), affiche (texte court), prix (texte court), animal
  ({animaux}), personnage ({persos}), foule en gilets jaunes
- cartes à l'écran (au plus une par phrase) : nom (« ENZO, 14 »), temps (« 1 SEMAINE PLUS TARD »,
  « 18 H 00 »), compteur (« AMENDES : 0 »), loi (« NOUVELLE LOI : … »)
- un texte court sur un écran ou un bus du décor (≤ 4 mots, MAJUSCULES)
"""

FORMAT_V6 = """Réponds en JSON strict : {"versions": [ ...3 versions... ]}. Chaque version :
{"titre": "≤ 5 mots", "situation": "la loi, le plan d'Enzo et le retournement en une phrase", "mot_gag": "…",
 "lignes": [{"texte": "…", "fait": true seulement pour la phrase qui raconte le vrai moment,
   "carte": {"type": "nom|temps|compteur|loi", "texte": "…"} ou null, "ecran": "TEXTE" ou "",
   "camera": "…", "decor": ["…"], "maire": {"geste": "…", "visage": "…", "objet": "…"} ou null,
   "perso": {"geste": "…", "visage": "…", "objet": "…"} ou null, "foule": {"geste": "…", "visage": "…"} ou null,
   "gags": [{"type": "panneau", "texte": "…"} | {"type": "affiche", "texte": "…"} | {"type": "prix", "texte": "…"}
            | {"type": "animal", "espece": "…"} | {"type": "perso", "qui": "…"} | {"type": "gilets_jaunes"}]}]}
La 1re ligne a TOUJOURS un gag « panneau » avec la loi. La 2e a la carte « nom »."""

JUGE_V6 = """Tu es un directeur d'écriture impitoyable (Reels d'animation à millions de vues, humour français). Note
chaque version de 0 à 10 sur : drole (on rit vraiment, à voix haute ?), loi (la loi absurde de la 1re phrase
donne envie de rester), escalade (liste, conséquences, crise : de plus en plus énorme mais logique), plan (le
plan d'Enzo est malin et satisfaisant), retournement (la loi se retourne contre le maire, chute citée en
commentaire), refrain (le mot-gag revient bien), visuel (chaque phrase se voit), partage (on l'envoie à un
pote ?). Sois sévère : 8 = excellent, 5 = moyen. Donne aussi « global ».
Réponds en JSON strict : {"notes": [{"version": 0, "drole": n, "loi": n, "escalade": n, "plan": n,
"retournement": n, "refrain": n, "visuel": n, "partage": n, "global": n, "critique": "une phrase"}]}"""
REFERENCES_V6 = ["rinerville/rnv-v001", "bardellaville/bdv-v001"]
V6 = SCRIPTS / "bank_v6"
MAIN_V6 = ["macronville", "melenchonville", "bardellaville", "glucksmannville", "marineville", "zemmourville",
           "rinerville", "durifville", "lisnardville"]


def log(m):
    print(f"[auteur] {m}", flush=True)


def gemini(prompt: str, temperature: float = 1.0) -> dict:
    """Appel texte Gemini en JSON ; essaie Pro puis Flash (quota gratuit), avec attente si limite par minute."""
    models = [config.get("GEMINI_TEXT_MODEL")] if config.get("GEMINI_TEXT_MODEL") else MODELS
    last = None
    for model in [m for m in models if m not in _EPUISES]:
        for attempt in range(3):
            body = {"contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"}}
            req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode(), method="POST",
                                         headers={"x-goog-api-key": config.get("GEMINI_API_KEY").strip(),
                                                  "Content-Type": "application/json"})
            try:
                data = json.loads(urllib.request.urlopen(req, timeout=240).read())
                txt = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                return json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
            except urllib.error.HTTPError as e:
                body = e.read()[:4000].decode("utf-8", "replace")
                last = f"{model} {e.code} {body[:160]}"
                low = body.replace("_", "").lower()
                jour = e.code == 429 and ("perday" in low or '"quotavalue": "0"' in low or "limit: 0" in low
                                          or "freetierrequests" in low and "minute" not in low)
                if e.code == 404 or jour:                         # retiré, ou quota du jour épuisé : modèle suivant
                    _EPUISES.add(model)
                    break
                if e.code in (429, 500, 503) and attempt < 2:     # limite par minute ou surcharge : on patiente
                    time.sleep(65)
                    continue
                break
            except OSError as e:                                  # délai dépassé, coupure réseau
                last = f"{model} réseau ({type(e).__name__})"
                if attempt < 1:
                    time.sleep(15)
                    continue
                break
            except (KeyError, IndexError, ValueError) as e:
                last = f"{model} réponse illisible ({e})"
                time.sleep(5)
        log(f"repli : {last}")
    raise RuntimeError(f"Gemini indisponible : {last}")


def all_scripts() -> list[dict]:
    out = []
    for f in glob.glob(str(SCRIPTS / "**" / "*.json"), recursive=True):
        try:
            s = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(s, dict) and "narration_segments" in s:
            s["_path"] = f
            out.append(s)
    return out


def fact_pool(scripts: list[dict]) -> dict:
    """ville → faits sourcés uniques (pas des scripts en attente de vérification)."""
    pool = {}
    for s in scripts:
        if s.get("a_verifier"):
            continue
        city = s.get("city") or s.get("city_id")
        for c in s.get("claims") or []:
            if isinstance(c, dict) and str(c.get("source", "")).startswith("http") \
                    and c.get("claim_type") in ("fait_public", "citation_exacte") and len(c.get("text", "")) > 15:
                pool.setdefault(city, {}).setdefault(c["text"].strip(), c)
    return pool


def produced() -> set:
    """Scripts déjà fabriqués : état du studio (les vidéos publiées sont supprimées de la réserve) + réserve."""
    out = set()
    try:
        st = json.loads((config.ROOT / "state" / "studio.json").read_text(encoding="utf-8"))
        out = {p["id"] for p in st.get("produced", []) if isinstance(p, dict)}
    except Exception:
        pass
    from .cloud_studio import published_ids
    out |= published_ids()
    try:
        rel = json.loads(urllib.request.urlopen(
            "https://api.github.com/repos/Math0588/lbf-studio/releases/tags/reserve", timeout=30).read())
        return out | {a["name"][:-4] for a in rel.get("assets", []) if a["name"].endswith(".mp4")}
    except Exception:
        return out


def stock(scripts: list[dict], done: set, fmt: str = "v6") -> dict:
    """Scripts du format courant pas encore fabriqués, par ville."""
    st = {}
    for s in scripts:
        if s.get(f"format_{fmt}") and s["id"] not in done:
            st.setdefault(s.get("city"), []).append(s["id"])
    return st


def _keys(text: str) -> list[str]:
    """Éléments du fait qui doivent apparaître tels quels : nombres, citation entre guillemets."""
    keys = re.findall(r"\d[\d  ,.]*\d|\d", text)
    keys += [q.strip() for q in re.findall(r"«\s*([^»]{4,})\s*»", text)]
    return [k.replace(" ", " ").strip(" .,") for k in keys if k.strip(" .,")]


def fact_ok(line: str, fact: str) -> bool:
    norm = lambda t: re.sub(r"\s+", " ", t.replace(" ", " ").replace("’", "'")).lower()
    l = norm(line)
    return all(norm(k) in l for k in _keys(fact))


def to_script(v: dict, city: str, sid: str, claim: dict) -> dict:
    segs, scenes = [], []
    lines = v.get("lignes", [])
    for i, ln in enumerate(lines):
        role = ln.get("lien", "")
        n = {"id": f"n{i}", "text": str(ln.get("texte", "")).strip(), "accent_words": [],
             "claim_type": ("citation_exacte" if "«" in claim["text"] else "fait_public") if ln.get("fait")
             else "fiction_satirique"}
        if i == 0:
            n["role"] = "accroche"
        elif role in ("car", "donc", "mais", "alors"):
            n["lien"] = role
        elif i < len(lines) - 1:
            n["lien"] = "mais"          # la chute est un retournement
        segs.append(n)
        acts = []
        for who in ("maire", "foule"):
            a = ln.get(who)
            if isinstance(a, dict) and a.get("geste") in planner_v2.GESTES:
                d = {"who": who, "geste": a["geste"],
                     "visage": a.get("visage") if a.get("visage") in planner_v2.VISAGES else "neutre",
                     "quand": 0.1 if who == "maire" else 0.4}
                if a.get("objet") in planner_v2.OBJETS:
                    d["objet"] = a["objet"]
                acts.append(d)
        gags = []
        for g in ln.get("gags") or []:
            t = g.get("type")
            if t in ("affiche", "prix") and g.get("texte"):
                gags.append({"type": t, "texte": str(g["texte"]).upper()[:28]})
            elif t == "animal" and g.get("espece") in ANIMAUX:
                gags.append({"type": "animal", "espece": g["espece"]})
            elif t == "perso" and g.get("qui") in PERSOS:
                gags.append({"type": "perso", "qui": g["qui"]})
            elif t == "gilets_jaunes":
                gags.append({"type": "gilets_jaunes"})
        sc = {"id": f"s{i}", "narration_ids": [f"n{i}"],
              "camera": ln.get("camera") if ln.get("camera") in CAMERAS else "closeup",
              "set": [d for d in (ln.get("decor") or []) if d in DECORS][:4] or ["person"],
              "onscreen_text": str(ln.get("ecran") or "").upper()[:30], "comic_action": n["text"],
              "expected_result": "", "actions": acts, "gags": gags[:2]}
        tm = ln.get("taille_maire")
        if isinstance(tm, (int, float)) and 0.2 <= tm <= 1.8:
            sc["mayor_look"] = {"scale": round(float(tm), 2)}
        if i == len(lines) - 1:
            sc.update(camera="return", set=["ground", "mairie", "tshirt"])
        scenes.append(sc)
    s = {"id": sid, "city": city, "synopsis_id": None, "format": "A", "length": "court", "format_v4": True,
         "auteur": "auto-gemini", "title_cover": str(v.get("titre", ""))[:40], "situation": v.get("situation", ""),
         "anchor": claim["text"], "hook_variants": [segs[0]["text"]] if segs else [], "selected_hook": 0,
         "ending_variants": [segs[-1]["text"]] if segs else [], "selected_ending": 0,
         "narration_segments": segs, "scenes": scenes, "cta_primary": segs[-1]["text"] if segs else "",
         "cta_commercial": {"type": "visual_product", "text": "Collection en bio",
                            "product_id": PRODUCT.get(city, "absurde-macron")},
         "claims": [claim], "sources": [claim["source"]],
         "disclosure": "Fiction satirique en animation 3D. Le fait cité est réel et sourcé ; le reste est inventé.",
         "editorial_notes": "Écrit automatiquement (format v4), sélectionné par un critique automatique."}
    s["word_count"] = sum(len(x["text"].split()) for x in segs)
    return s


def check(s: dict, claim: dict) -> list[str]:
    errs = list(viral_lint.check(s)["blocking"])
    fl = [n for n in s["narration_segments"] if n["claim_type"] != "fiction_satirique"]
    if len(fl) != 1:
        errs.append("une et une seule réplique doit porter le fait réel")
    elif not fact_ok(fl[0]["text"], claim["text"]):
        errs.append(f"fait déformé : la réplique doit reprendre exactement {_keys(claim['text'])}")
    if not 75 <= s["word_count"] <= 95:
        errs.append(f"{s['word_count']} mots (75 à 95)")
    try:
        ed = editorial.check(planner_v2.plan(s))
        if ed.get("decision") != "pass":
            errs.append(f"éditorial : {ed.get('decision')} {ed.get('review') or ed.get('blocking') or ''}")
    except Exception as e:
        errs.append(f"plan impossible : {type(e).__name__} {e}")
    return errs


def reference_text() -> str:
    out = []
    for r in REFERENCES:
        f = SCRIPTS / "bank_ultra" / f"{r}.json"
        if f.exists():
            s = json.loads(f.read_text(encoding="utf-8"))
            out.append(f"« {s['title_cover']} » — situation : {s.get('situation', '')}\n" + "\n".join(
                f"  [{n.get('lien') or n.get('role') or 'cta'}] {n['text']}" for n in s["narration_segments"]))
    return "\n\n".join(out)


def write_one(city: str, claim: dict, sid: str, avoid: list[str]) -> dict | None:
    base = CONSIGNES.format(rival=RIVAL_CAMP.get(city, "le camp adverse"), cameras=", ".join(CAMERAS),
                            decors=", ".join(DECORS), gestes=", ".join(sorted(planner_v2.GESTES)),
                            visages=", ".join(sorted(planner_v2.VISAGES)), objets=", ".join(sorted(planner_v2.OBJETS)),
                            animaux=", ".join(ANIMAUX), persos=", ".join(PERSOS))
    feedback = ""
    for tour in range(3):
        prompt = (base + "\n\nSCRIPTS DE RÉFÉRENCE (le niveau attendu, ne les copie pas) :\n" + reference_text()
                  + f"\n\nPOLITICIEN : {NAMES.get(city, city)}\nFAIT RÉEL À UTILISER (à reprendre fidèlement) :\n"
                  + f"« {claim['text']} » (source : {claim['source']})"
                  + ("\n\nSITUATIONS DÉJÀ UTILISÉES (trouve autre chose) : " + " ; ".join(avoid[-25:]) if avoid else "")
                  + feedback + "\n\nÉcris 3 versions TRÈS DIFFÉRENTES (3 situations différentes).\n" + FORMAT)
        versions = gemini(prompt, 1.0).get("versions", [])[:3]
        cands = []
        for k, v in enumerate(versions):
            s = to_script(v, city, sid, claim)
            errs = check(s, claim)
            if errs:
                log(f"version {k} refusée : {errs[:2]}")
            else:
                cands.append((k, s))
        if not cands:
            feedback = "\n\nTES VERSIONS PRÉCÉDENTES ONT ÉTÉ REFUSÉES (respecte TOUTES les règles, en particulier le fait exact, 75-92 mots, liens mais/donc)."
            continue
        txt = "\n\n".join(f"VERSION {k} — « {s['title_cover']} » ({s['situation']})\n" + "\n".join(
            f"  [{n.get('lien') or n.get('role') or 'cta'}] {n['text']}" for n in s["narration_segments"]) for k, s in cands)
        notes = {n["version"]: n for n in gemini(JUGE + "\n\n" + txt, 0.2).get("notes", [])}
        best = max(cands, key=lambda c: float(notes.get(c[0], {}).get("global", 0)))
        nb = notes.get(best[0], {})
        log(f"tour {tour + 1} : meilleure version {best[0]} « {best[1]['title_cover']} » note {nb.get('global')} — {nb.get('critique', '')}")
        if float(nb.get("global", 0)) >= NOTE_MIN and float(nb.get("drole", 0)) >= NOTE_MIN - 0.5:
            best[1]["notes_critique"] = {k: nb.get(k) for k in ("drole", "absurde", "situation", "enchainement",
                                                                   "accroche", "chute", "provocation", "visuel", "global")}
            return best[1]
        feedback = (f"\n\nLE CRITIQUE A JUGÉ TES VERSIONS PAS ASSEZ BONNES (meilleure : {nb.get('global')}/10, "
                    f"« {nb.get('critique', '')} »). Plus drôle, plus absurde, chute plus cinglante, situation plus précise.")
    return None


def to_script_v6(v: dict, city: str, sid: str, sujet: dict) -> dict:
    segs, scenes = [], []
    lines = [ln for ln in v.get("lignes", []) if isinstance(ln, dict) and str(ln.get("texte", "")).strip()]
    reel = bool(sujet.get("verifie"))
    claim = None
    if reel:
        claim = {"text": (sujet.get("fait", "") + (f" « {sujet['citation']} »" if sujet.get("citation") else "")).strip(),
                 "source": sujet["source"], "claim_type": "citation_exacte" if sujet.get("citation") else "fait_public"}
    for i, ln in enumerate(lines):
        fait = bool(ln.get("fait")) and reel
        n = {"id": f"n{i}", "text": str(ln["texte"]).strip(), "accent_words": [],
             "claim_type": claim["claim_type"] if fait else "fiction_satirique"}
        if i == 0:
            n["role"] = "accroche"
        segs.append(n)
        acts = []
        for who in ("maire", "perso", "foule"):
            a = ln.get(who)
            if isinstance(a, dict) and (a.get("geste") in planner_v2.GESTES or a.get("visage") in planner_v2.VISAGES):
                d = {"who": who, "visage": a.get("visage") if a.get("visage") in planner_v2.VISAGES else "neutre",
                     "quand": 0.1 if who == "maire" else 0.35}
                if a.get("geste") in planner_v2.GESTES:
                    d["geste"] = a["geste"]
                if a.get("objet") in planner_v2.OBJETS:
                    d["objet"] = a["objet"]
                acts.append(d)
        gags = []
        for g in ln.get("gags") or []:
            t = g.get("type") if isinstance(g, dict) else None
            if t in ("affiche", "prix", "panneau") and g.get("texte"):
                gags.append({"type": t, "texte": str(g["texte"]).upper()[:30]})
            elif t == "animal" and g.get("espece") in ANIMAUX:
                gags.append({"type": "animal", "espece": g["espece"]})
            elif t == "perso" and g.get("qui") in PERSOS:
                gags.append({"type": "perso", "qui": g["qui"]})
            elif t == "gilets_jaunes":
                gags.append({"type": "gilets_jaunes"})
        sc = {"id": f"s{i}", "narration_ids": [f"n{i}"],
              "camera": ln.get("camera") if ln.get("camera") in CAMERAS else "closeup",
              "set": [d for d in (ln.get("decor") or []) if d in DECORS][:3] or ["fountain"],
              "onscreen_text": str(ln.get("ecran") or "").upper()[:24], "comic_action": n["text"],
              "expected_result": "", "actions": acts, "gags": gags[:2]}
        ca = ln.get("carte")
        if isinstance(ca, dict) and ca.get("type") in planner_v2.CARTES and ca.get("texte"):
            sc["carte"] = {"type": ca["type"], "texte": str(ca["texte"]).upper()[:30]}
        if i == len(lines) - 1:
            sc.update(camera="return", set=["ground", "mairie"])
        scenes.append(sc)
    if scenes and not any(g["type"] == "panneau" for g in scenes[0]["gags"]):
        scenes[0]["gags"].insert(0, {"type": "panneau", "texte": str(v.get("titre", "LOI")).upper()[:30]})
    has_fact = any(n["claim_type"] != "fiction_satirique" for n in segs)
    s = {"id": sid, "city": city, "synopsis_id": None, "format": "A", "length": "long", "format_v6": True,
         "auteur": "auto-gemini-v6", "title_cover": str(v.get("titre", ""))[:40], "situation": v.get("situation", ""),
         "mot_gag": str(v.get("mot_gag", "")).strip(" «»\"'")[:40], "heros": {"prenom": "Enzo", "age": 14},
         "buzz": {k: sujet.get(k) for k in ("id", "titre", "fait", "citation", "source", "score", "verifie")},
         "anchor": claim["text"] if (claim and has_fact) else "", "hook_variants": [segs[0]["text"]] if segs else [],
         "selected_hook": 0, "ending_variants": [segs[-1]["text"]] if segs else [], "selected_ending": 0,
         "narration_segments": segs, "scenes": scenes, "cta_primary": segs[-1]["text"] if segs else "",
         "cta_commercial": {"type": "visual_product", "text": "Collection en bio",
                            "product_id": PRODUCT.get(city, "tee-pays-bugue")},
         "claims": [claim] if (claim and has_fact) else [], "sources": [claim["source"]] if (claim and has_fact) else [],
         "disclosure": "Fiction satirique en animation 3D." + (" Le moment cité est réel et sourcé ; le reste est inventé."
                                                               if has_fact else ""),
         "editorial_notes": "Écrit automatiquement (format v6, recette 2 M), sujet tiré de la veille buzz."}
    s["word_count"] = sum(viral_lint.mots(x["text"]) for x in segs)
    return s


def check_v6(s: dict, sujet: dict) -> list[str]:
    errs = list(viral_lint.check(s)["blocking"])
    if s["word_count"] > 225:
        errs.append(f"{s['word_count']} mots (225 au plus)")
    faits = [n for n in s["narration_segments"] if n["claim_type"] != "fiction_satirique"]
    if len(faits) > 1:
        errs.append("une seule phrase raconte le vrai moment")
    if faits and sujet.get("citation") and not fact_ok(faits[0]["text"], "« " + sujet["citation"] + " »"):
        errs.append(f"citation déformée : reprendre exactement « {sujet['citation']} »")
    if faits and not sujet.get("citation") and not fact_ok(faits[0]["text"], sujet.get("fait", "")):
        errs.append(f"fait déformé : reprendre exactement {_keys(sujet.get('fait', ''))}")
    try:
        ed = editorial.check(planner_v2.plan(s))
        if ed.get("decision") != "pass":
            errs.append(f"éditorial : {ed.get('decision')} {ed.get('review') or ed.get('blocking') or ''}")
    except Exception as e:
        errs.append(f"plan impossible : {type(e).__name__} {e}")
    return errs


def reference_v6() -> str:
    out = []
    for r in REFERENCES_V6:
        f = V6 / f"{r}.json"
        if f.exists():
            s = json.loads(f.read_text(encoding="utf-8"))
            cartes = {sc["narration_ids"][0]: sc.get("carte") for sc in s["scenes"] if sc.get("carte")}
            out.append(f"« {s['title_cover']} » (mot-gag : {s.get('mot_gag')})\n" + "\n".join(
                f"  {n['text']}" + (f"   [carte {cartes[n['id']]['type']} : {cartes[n['id']]['texte']}]" if n["id"] in cartes else "")
                for n in s["narration_segments"]))
    return "\n\n".join(out)


def sujet_pour(city: str, scripts: list[dict]) -> dict | None:
    """Le sujet qui a le plus buzzé et pas encore traité ; sinon une réplique culte de la banque de faits."""
    from . import buzz
    deja = {s["buzz"].get("id") for s in scripts if s.get("format_v6") and isinstance(s.get("buzz"), dict)}
    for b in buzz.meilleurs(city):
        if b["id"] not in deja:
            return b
    import hashlib
    used = {s["buzz"].get("fait") for s in scripts if s.get("format_v6") and isinstance(s.get("buzz"), dict)}
    cults = [c for t, c in fact_pool(scripts).get(city, {}).items() if "«" in t and c["text"] not in used]
    if cults:
        c = random.choice(cults)
        cit = re.search(r"«\s*([^»]+?)\s*»", c["text"])
        return {"id": "fait-" + hashlib.sha1(c["text"].encode()).hexdigest()[:8], "titre": "réplique culte", "fait": c["text"],
                "citation": cit.group(1) if cit else "", "source": c["source"], "verifie": True, "score": 5,
                "mot_gag": cit.group(1) if cit else "", "loi_absurde": ""}
    return None


def write_v6(city: str, sujet: dict, sid: str, avoid: list[str]) -> dict | None:
    from . import reels, science
    regles = science.skill_text()
    meca = reels.mecaniques_text()
    if meca:
        regles = (regles + "\n\nMÉCANIQUES DE REELS À PLUS D'1 M DE VUES (analysées automatiquement, à reproduire "
                  "sans copier le texte) :\n" + meca).strip()
    base = CONSIGNES_V6.format(
        cameras=", ".join(CAMERAS), decors=", ".join(DECORS), gestes=", ".join(sorted(planner_v2.GESTES)),
        visages=", ".join(sorted(planner_v2.VISAGES)), objets=", ".join(sorted(planner_v2.OBJETS)),
        animaux=", ".join(ANIMAUX), persos=", ".join(PERSOS),
        science=("RÈGLES TIRÉES D'ÉTUDES PUBLIÉES (veille scientifique automatique, à appliquer) :\n" + regles)
        if regles else "")
    vrai = "VÉRIFIÉ (raconte-le fidèlement dans UNE phrase \"fait\": true)" if sujet.get("verifie") else \
        "NON VÉRIFIÉ (ne le présente PAS comme réel : transpose-le en pure fiction, aucune phrase \"fait\": true)"
    feedback = ""
    for tour in range(3):
        prompt = (base + "\n\nÉPISODES DE RÉFÉRENCE (le niveau et la structure attendus, ne les copie pas) :\n"
                  + reference_v6()
                  + f"\n\nPOLITICIEN / MAIRE : {NAMES.get(city, city)} (ville : {city.capitalize()})"
                  + f"\nSUJET QUI A BUZZÉ ({vrai}) : {sujet.get('fait', '')}"
                  + (f"\nCitation exacte : « {sujet['citation']} »" if sujet.get("citation") else "")
                  + (f"\nAmpleur : {sujet.get('ampleur')}" if sujet.get("ampleur") else "")
                  + (f"\nPiste de mot-gag : {sujet.get('mot_gag')}" if sujet.get("mot_gag") else "")
                  + (f"\nPiste de loi : {sujet.get('loi_absurde')}" if sujet.get("loi_absurde") else "")
                  + ("\n\nLOIS DÉJÀ UTILISÉES (trouve autre chose) : " + " ; ".join(avoid[-20:]) if avoid else "")
                  + feedback + "\n\nÉcris 3 versions TRÈS DIFFÉRENTES (3 lois, 3 plans différents).\n" + FORMAT_V6)
        versions = gemini(prompt, 1.0).get("versions", [])[:3]
        cands = []
        for k, v in enumerate(versions):
            if not isinstance(v, dict):
                continue
            s = to_script_v6(v, city, sid, sujet)
            errs = check_v6(s, sujet)
            if errs:
                log(f"version {k} refusée : {errs[:3]}")
            else:
                cands.append((k, s))
        if not cands:
            raisons = sorted({e.split(" :")[0] for k, v in enumerate(versions) if isinstance(v, dict)
                              for e in check_v6(to_script_v6(v, city, sid, sujet), sujet)})
            feedback = ("\n\nTES VERSIONS PRÉCÉDENTES ONT ÉTÉ REFUSÉES pour : " + " ; ".join(raisons)
                        + ". Respecte TOUTES les règles (150-205 mots, 22-30 phrases, « interdit » dans la 1re phrase, "
                        "carte nom, carte temps, compteur à la fin, mot-gag ×6"
                        + (f", citation exacte « {sujet['citation']} » mot pour mot" if sujet.get("citation") else "") + ").")
            continue
        txt = "\n\n".join(f"VERSION {k} — « {s['title_cover']} » ({s['situation']})\n" + "\n".join(
            f"  {n['text']}" for n in s["narration_segments"]) for k, s in cands)
        notes = {n.get("version"): n for n in gemini(JUGE_V6 + "\n\n" + txt, 0.2).get("notes", []) if isinstance(n, dict)}
        best = max(cands, key=lambda c: float(notes.get(c[0], {}).get("global", 0)))
        nb = notes.get(best[0], {})
        log(f"tour {tour + 1} : version {best[0]} « {best[1]['title_cover']} » note {nb.get('global')} — {nb.get('critique', '')}")
        if float(nb.get("global", 0)) >= NOTE_MIN and float(nb.get("drole", 0)) >= NOTE_MIN - 0.5:
            best[1]["notes_critique"] = {k: nb.get(k) for k in ("drole", "loi", "escalade", "plan", "retournement",
                                                               "refrain", "visuel", "partage", "global")}
            return best[1]
        feedback = (f"\n\nLE CRITIQUE A JUGÉ TES VERSIONS PAS ASSEZ BONNES (meilleure : {nb.get('global')}/10, "
                    f"« {nb.get('critique', '')} »). Plus drôle, loi plus absurde, plan plus malin, retournement plus cinglant.")
    return None


def main_v6(a) -> int:
    from . import buzz
    scripts = all_scripts()
    st = stock(scripts, produced(), "v6")
    total = sum(len(v) for v in st.values())
    log(f"stock v6 à fabriquer : {total} {dict((k, len(v)) for k, v in st.items())}")
    if total >= a.stock and not a.force:
        log("stock suffisant : rien à écrire")
        return 0
    avoid = [s.get("situation", "") for s in scripts if s.get("format_v6") and s.get("situation")]
    journal = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    villes = list(MAIN_V6)
    written = 0
    for _ in range(a.n * 2):
        if written >= a.n or not villes:
            break
        city = min(villes, key=lambda c: (len(st.get(c, [])), random.random()))
        if not buzz.meilleurs(city) and config.get("BUZZ_AUTO") != "false":
            try:                          # veille « buzz » de la ville juste avant d'écrire (quota compté)
                buzz.fusion(city, buzz.collecte(city))
            except RuntimeError as e:
                log(f"veille buzz {city} impossible : {str(e)[:120]}")
        sujet = sujet_pour(city, scripts)
        if not sujet:
            log(f"{city} : aucun sujet")
            villes.remove(city)
            continue
        pre = PREFIX.get(city, city[:3])
        nums = [int(re.sub(r"\D", "", Path(p).stem.split("-v")[-1]) or 0)
                for p in glob.glob(str(V6 / city / f"{pre}-v*.json"))]
        sid = f"{pre}-v{max(nums, default=0) + 1:03d}"
        log(f"{sid} : {NAMES.get(city, city)} — buzz : {sujet.get('titre')} ({'vérifié' if sujet.get('verifie') else 'non vérifié'})")
        try:
            s = write_v6(city, sujet, sid, avoid)
        except RuntimeError as e:
            log(f"arrêt : {e}")
            break
        if not str(sujet.get("id", "")).startswith("fait-"):
            buzz.marquer_utilise(city, sujet["id"])
        journal.append({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "id": sid,
                        "buzz": sujet.get("titre"), "ok": bool(s), "titre": s and s["title_cover"],
                        "notes": s and s.get("notes_critique")})
        if s:
            (V6 / city).mkdir(parents=True, exist_ok=True)
            (V6 / city / f"{sid}.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
            scripts.append(s)
            st.setdefault(city, []).append(sid)
            avoid.append(s["situation"])
            written += 1
            log(f"{sid} écrit : « {s['title_cover']} »")
        else:
            villes.remove(city)          # une ville à la fois : on passe à la suivante
    LOG.write_text(json.dumps(journal[-300:], ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"{written} script(s) v6 écrit(s)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--stock", type=int, default=6)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--format", default=config.get("AUTEUR_FORMAT") or "v6")
    a = ap.parse_args()
    if not config.get("GEMINI_API_KEY"):
        log("clé GEMINI_API_KEY absente")
        return 0
    if a.format == "v6":
        return main_v6(a)
    scripts = all_scripts()
    st = stock(scripts, produced())
    total = sum(len(v) for v in st.values())
    log(f"stock v4 à fabriquer : {total} {dict((k, len(v)) for k, v in st.items())}")
    if total >= a.stock and not a.force:
        log("stock suffisant : rien à écrire")
        return 0
    used = set(json.loads(USED.read_text(encoding="utf-8"))) if USED.exists() else set()
    used |= {s["anchor"] for s in scripts if s.get("format_v4") and s.get("anchor")}
    pool = fact_pool(scripts)
    avoid = [s.get("situation", "") for s in scripts if s.get("format_v4") and s.get("situation")]
    journal = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    written = 0
    for _ in range(a.n * 2):
        if written >= a.n:
            break
        city = min(MAIN, key=lambda c: (len(st.get(c, [])), random.random()))   # la ville la moins fournie
        facts = [c for t, c in pool.get(city, {}).items() if t not in used]
        if not facts:
            log(f"{city} : plus de fait sourcé inutilisé")
            MAIN.remove(city)
            continue
        claim = random.choice(facts)
        nums = [int(re.sub(r"\D", "", Path(p).stem.split("-a")[-1]) or 0)
                for p in glob.glob(str(AUTO / city / f"{PREFIX[city]}-a*.json"))]
        sid = f"{PREFIX[city]}-a{max(nums, default=0) + 1:03d}"
        log(f"{sid} : {NAMES[city]} — fait : {claim['text'][:90]}")
        try:
            s = write_one(city, claim, sid, avoid)
        except RuntimeError as e:          # Gemini indisponible : on s'arrête, le fait reste disponible
            log(f"arrêt : {e}")
            break
        used.add(claim["text"].strip())    # fait consommé (script écrit, ou refusé par le critique 3 fois)
        journal.append({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "id": sid,
                        "fait": claim["text"], "ok": bool(s), "titre": s and s["title_cover"],
                        "notes": s and s.get("notes_critique")})
        if s:
            (AUTO / city).mkdir(parents=True, exist_ok=True)
            (AUTO / city / f"{sid}.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
            st.setdefault(city, []).append(sid)
            avoid.append(s["situation"])
            written += 1
            log(f"{sid} écrit : « {s['title_cover']} »")
    USED.write_text(json.dumps(sorted(used), ensure_ascii=False, indent=1), encoding="utf-8")
    LOG.write_text(json.dumps(journal[-300:], ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"{written} script(s) écrit(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
