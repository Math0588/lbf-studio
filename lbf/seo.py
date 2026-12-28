"""Légendes, hashtags et métadonnées YouTube optimisés pour la recherche (Instagram + YouTube Shorts).

Ce que la recherche Instagram lit : la légende (surtout le début), le texte à l'écran, l'audio transcrit, les
hashtags, le nom et la bio du compte. Les mots-clés en clair comptent plus que les hashtags, et Instagram limite à
5 hashtags par publication. Donc :
- 1re ligne (≤ 125 caractères, visible avant « plus ») : accroche + mot-clé principal (nom complet du politicien) ;
- une phrase descriptive avec les requêtes réelles : nom complet, parti, « humour politique », « politique
  française », « présidentielle 2027 » (et le sujet d'actualité pour un épisode réactif) ;
- une question de débat (pas d'« écris OUI si… », rétrogradé), un appel à l'envoi ;
- 5 hashtags : politicien, parti, #humourpolitique, #politiquefrancaise, + 1 tournant (actualité / 2027 / parodie).
YouTube : titre ≤ 100 caractères avec mot-clé en tête et #Shorts, description riche en mots-clés, tags.
Pas de « fiction satirique » ni de mention d'IA (décision du propriétaire)."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from . import config

PEOPLE = {
    "bardellaville": {"nom": "Bardella", "full": "Jordan Bardella", "parti": "RN", "parti_long": "Rassemblement national",
                      "avec": "le RN", "tags": ["bardella", "rn"]},
    "marineville": {"nom": "Marine", "full": "Marine Le Pen", "parti": "RN", "parti_long": "Rassemblement national",
                    "avec": "le RN", "tags": ["marinelepen", "rn"]},
    "macronville": {"nom": "Macron", "full": "Emmanuel Macron", "parti": "Renaissance", "parti_long": "Renaissance",
                    "avec": "Renaissance", "tags": ["macron", "emmanuelmacron"]},
    "melenchonville": {"nom": "Mélenchon", "full": "Jean-Luc Mélenchon", "parti": "LFI",
                       "parti_long": "La France insoumise", "avec": "LFI", "tags": ["melenchon", "lfi"]},
    "zemmourville": {"nom": "Zemmour", "full": "Éric Zemmour", "parti": "Reconquête", "parti_long": "Reconquête",
                     "avec": "Reconquête", "tags": ["zemmour", "reconquete"]},
    "glucksmannville": {"nom": "Glucksmann", "full": "Raphaël Glucksmann", "parti": "Place publique",
                        "parti_long": "Place publique", "avec": "Place publique", "tags": ["glucksmann", "placepublique"]},
    "durifville": {"nom": "Durif", "full": "Sylvain Durif", "parti": "candidat cosmique", "parti_long": "le Grand Monarque",
                   "avec": "ses fans", "tags": ["sylvaindurif", "grandmonarque"]},
    "rinerville": {"nom": "Teddy Riner", "full": "Teddy Riner", "parti": "le judo", "parti_long": "le judo français",
                   "avec": "le tatami", "tags": ["teddyriner", "judo"]},
    "lisnardville": {"nom": "Lisnard", "full": "David Lisnard", "parti": "Nouvelle Énergie",
                     "parti_long": "Nouvelle Énergie", "avec": "Nouvelle Énergie", "tags": ["davidlisnard", "lisnard"]},
}
CITY = {"bardellaville": "Bardellaville", "marineville": "Marineville", "macronville": "Macronville",
        "melenchonville": "Mélenchonville", "zemmourville": "Zemmourville", "glucksmannville": "Glucksmannville",
        "durifville": "Durifville", "rinerville": "Rinerville", "lisnardville": "Lisnardville"}
ROTATING = ["presidentielle2027", "humour", "parodie"]

FIRST_LINES = [
    "Si {full} gérait ta ville… 😭",
    "{full} maire de sa propre ville : on a testé.",
    "Les électeurs de {nom} vont me détester ({full}, {ville}).",
    "{ville} : la ville où {full} décide de tout.",
]
DESCRIPTIONS = [
    "Humour politique en animation 3D : dans {ville}, tout le monde vote {nom}. {full} ({parti_long}) aux "
    "commandes, la politique française comme tu ne l'as jamais vue{topic}. Présidentielle 2027, on s'échauffe.",
    "Parodie de la politique française : {full} et {avec} gèrent une ville entière{topic}. "
    "Humour politique, épisode {num} de {ville}, avant la présidentielle 2027.",
]
QUESTIONS = [
    "Pire ville jusqu'ici : {ville} ou {autre} ? Défends ton camp en commentaire 👇",
    "Qui gérerait le mieux ta ville : {nom} ou {nom_autre} ? 👇",
    "Tu habiterais à {ville} ? Sois honnête 👇",
]
SHARES = ["Envoie ça à ton pote qui vote {nom}.", "Envoie ça à quelqu'un qui défend {nom} à chaque repas de famille."]
NEXT = {"bardellaville": "macronville", "macronville": "melenchonville", "melenchonville": "zemmourville",
        "zemmourville": "marineville", "marineville": "glucksmannville", "glucksmannville": "durifville",
        "durifville": "rinerville", "rinerville": "lisnardville", "lisnardville": "bardellaville"}


def _pick(seq, key: str, salt: str):
    return seq[int(hashlib.sha1((key + salt).encode()).hexdigest(), 16) % len(seq)]


def _tag(word: str) -> str:
    w = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", w)


def _topic(ep: dict) -> str:
    for k in ("trend_keyword", "topic"):
        if ep.get(k):
            return str(ep[k]).strip()
    tr = ep.get("trend")
    if isinstance(tr, dict) and tr.get("keyword"):
        return str(tr["keyword"]).strip()
    return ""


def shop_line(city: str) -> str:
    """Ligne boutique seulement si le t-shirt de la ville est réellement en vente (jamais de lien mort)."""
    try:
        prods = json.loads((config.CONTENT / "products.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    for p in prods:
        if city in p.get("cities", []) and p.get("shop_url"):
            return "👕 Le t-shirt « j'ai fait un cauchemar » de l'épisode est en vente : lien en bio."
    return ""


def credit_musique(piste: dict | None, long: bool = False) -> str:
    """Crédit du morceau de Kevin MacLeod (licence CC BY 4.0, lbf/musique_libre.py) : ligne courte pour la légende
    Instagram, complète (lien de la licence) pour la description YouTube. Vide sans morceau libre."""
    if not piste or not piste.get("titre"):
        return ""
    from . import musique_libre
    return musique_libre.attribution(piste) if long else musique_libre.credit(piste)


def crediter(texte: str, piste: dict | None, long: bool = False) -> str:
    """Place le crédit musical juste avant les hashtags de fin (sinon à la fin), une seule fois : une ancienne ligne de
    crédit Kevin MacLeod est remplacée, et retirée si la vidéo n'a plus de morceau libre."""
    from .musique_libre import MARQUE
    ligne = credit_musique(piste, long)
    if ligne and (texte or "").count(MARQUE) == 1 and ligne in texte.split("\n"):
        return texte                          # déjà crédité : inchangé
    if not ligne and MARQUE not in (texte or ""):
        return texte                          # pas de morceau libre, rien à retirer : inchangé
    lignes = []
    for ln in (texte or "").split("\n"):
        if MARQUE in ln or (not ln.strip() and lignes and not lignes[-1].strip()):
            continue
        lignes.append(ln)
    while lignes and not lignes[-1].strip():
        lignes.pop()
    if not ligne:
        return "\n".join(lignes)
    if lignes and lignes[-1].split() and all(w.startswith("#") for w in lignes[-1].split()):
        tete = lignes[:-1]
        while tete and not tete[-1].strip():
            tete.pop()
        return "\n".join(tete + ["", ligne, "", lignes[-1]])
    return "\n".join(lignes + ["", ligne])


def avec_credit(meta: dict | None, piste: dict | None) -> dict:
    """Copie des métadonnées SEO (seo.json) avec le crédit complet du morceau dans la description YouTube."""
    m = dict(meta or {})
    if m.get("yt_description"):
        m["yt_description"] = crediter(m["yt_description"], piste, long=True)[:4900]
    return m


SUITE = "La partie {n} arrive : abonne-toi pour ne pas la rater 🔔"      # remplacée par l'heure exacte (lbf-diffusion, publisher.py)
FIN_SAGA = "La prochaine histoire arrive : abonne-toi 🔔"


def build(ep: dict) -> dict:
    """Renvoie {caption, hashtags, yt_title, yt_description, yt_tags} pour un épisode."""
    city, key = ep["city_id"], ep["id"]
    who = PEOPLE.get(city, {"nom": city, "full": city, "parti": "", "parti_long": "", "avec": "son équipe", "tags": [_tag(city)]})
    ville = CITY.get(city, city)
    from .provocation import RIVAL as _RIVAL
    autre_id = _RIVAL.get(city, NEXT.get(city, city))   # la question met face à face le camp rival
    topic = _topic(ep)
    f = dict(who, ville=ville, autre=CITY.get(autre_id, autre_id), nom_autre=PEOPLE.get(autre_id, who)["nom"],
             num=ep.get("episode_number") or "", topic=f", et cette fois : {topic}" if topic else "")
    first = _pick(FIRST_LINES, key, "l").format(**f)
    if topic:
        first = f"{who['full']} face à « {topic} » : on a fait la ville 😭"
    if ep.get("format_v6") and ep.get("narration_segments"):
        first = f"{who['full']} : {ep['narration_segments'][0]['text']} 😭"
    first = first[:125]
    from .provocation import RIVAL, FANS
    rival = RIVAL.get(city, autre_id)
    duel = (f"Les {FANS.get(city, who['nom'])}, défendez votre ville. Les {FANS.get(rival, '')}, rigolez pas trop : "
            f"{CITY.get(rival, rival)}, c'est la prochaine 👀")
    desc = _pick(DESCRIPTIONS, key, "d").format(**f).replace("épisode  de", "un épisode de")
    partage = f"Envoie ça à {ep['partage']} 👀" if ep.get("partage") else _pick(SHARES, key, "s").format(**f)
    # Test de légende (v6, une vidéo sur deux) : B raconte le gag et promet la partie 2 (abonnement), sans empiler
    # « humour politique / présidentielle » ; A garde la légende d'origine. Comparé quand les stats Meta remontent.
    variante = "B" if ep.get("format_v6") and int(hashlib.sha1(key.encode()).hexdigest(), 16) % 2 else "A"
    if ep.get("format_histoire"):  # format histoire (20/12) : la série, les vrais repères sourcés, une question
        part = ep.get("partie")
        titre = f"{ep.get('serie') or ville}" + (f", partie {part}" if part else "") + f" : {ep.get('title_cover', '')}"
        reperes = [f"• {r['texte']} ({r['source']})" for r in (ep.get("reperes") or []) if r.get("texte") and r.get("source")]
        lines = [titre + " 😭", ""] + (["Les vrais repères :", *reperes, ""] if reperes else []) + [
            "(Fiction humoristique : la ville et l'histoire sont inventées, les repères ci-dessus sont réels.)", "",
            ep.get("question") or _pick(QUESTIONS, key, "q").format(**f), *([partage] if ep.get("partage") else []), "Abonne-toi pour la suite de l'histoire 🔔"]
        sg = ep.get("saga") or {}
        if sg.get("sur"):            # feuilleton : l'enquête d'abord ; la ligne SUITE est datée par la publication (heure réelle)
            n, sur = sg["partie"], sg["sur"]
            titre = str(ep.get("title_cover") or "").rstrip(" .")
            lines = [f"{titre}{'' if titre[-1:] in '?!…' else '.'} Partie {n} sur {sur} 👀", "", SUITE.format(n=n + 1) if n < sur else FIN_SAGA, "",
                     *([sg["indice"], ""] if sg.get("indice") else []), ep.get("question") or _pick(QUESTIONS, key, "q").format(**f),
                     *([partage] if n == sur and ep.get("partage") else []), "",
                     *(["Les vrais repères :", *reperes, ""] if reperes else []),
                     "(Fiction humoristique : la ville et l'histoire sont inventées, les repères ci-dessus sont réels.)"]
    elif ep.get("format_court"):     # « Si X était maire » : pas de partie 2 promise, la série = un maire par jour
        lines = [first, "", "La ville applique sa loi à la lettre. Devine qui finit par se la prendre en pleine face.", "", "Un nouveau maire chaque jour : abonne-toi 🔔",
                 _pick(QUESTIONS, key, "q").format(**f), partage]
    elif variante == "B":
        lines = [first, "", f"À {ville}, le maire fait une loi. La ville l'applique à la lettre. Devine qui finit "
                 "par se la prendre en pleine face.", "", "La partie 2 arrive : abonne-toi pour ne pas la rater 🔔",
                 _pick(QUESTIONS, key, "q").format(**f), partage]
    else:
        lines = [first, "", desc, "", duel, _pick(QUESTIONS, key, "q").format(**f), partage]
    shop = shop_line(city)
    if shop:
        lines += ["", shop]
    fifth = _tag(topic) if topic and len(_tag(topic)) <= 25 else _pick(ROTATING, key, "r")
    tags = []
    for t in [*who["tags"], *(("humour", "animation3d", "politiquefrancaise") if ep.get("format_histoire") else
                              ("humour", "animation3d", "sitetaismaire") if ep.get("format_court") else
                              ("humour", "animation3d", "danscetteville") if variante == "B" else
                              ("humourpolitique", "politiquefrancaise", fifth))]:
        if t and t not in tags:
            tags.append(t)
    tags = tags[:5]
    caption = "\n".join(lines) + "\n\n" + " ".join("#" + t for t in tags)
    piste = ep.get("musique_libre")       # morceau de Kevin MacLeod (après fabrication) : crédit CC BY 4.0
    caption = crediter(caption, piste)
    yt_title = f"{who['full']} gère une ville entière 😭 {ville}"
    if topic:
        yt_title = f"{who['full']} : {topic} 😭 humour politique"
    if ep.get("format_v6") and ep.get("narration_segments"):      # titre = la loi absurde (l'accroche)
        yt_title = f"{who['nom']} : {ep['narration_segments'][0]['text']} 😭"
    if ep.get("format_histoire"):
        yt_title = f"{ep.get('serie') or ville}" + (f", partie {ep['partie']}" if ep.get("partie") else "") + \
            f" : {ep.get('title_cover', '')} 😭"
    yt_title = (yt_title[:90].rstrip() + " #Shorts")[:100]
    yt_desc = "\n".join([first, "", _pick(DESCRIPTIONS, key, "d").format(**f), "",
                         "Humour politique français en animation 3D : chaque ville est gérée par un politicien. "
                         "Abonne-toi pour la ville suivante.", "", " ".join("#" + t for t in tags) + " #Shorts"])
    yt_desc = crediter(yt_desc, piste, long=True)
    yt_tags = [who["full"], who["nom"], who["parti"], who["parti_long"], "humour politique", "politique française",
               "présidentielle 2027", "parodie politique", "animation 3D", ville] + ([topic] if topic else [])
    return {"caption": caption, "hashtags": tags, "caption_variante": variante, "yt_title": yt_title, "yt_description": yt_desc[:4900],
            "yt_tags": [t for t in dict.fromkeys(yt_tags) if t]}
