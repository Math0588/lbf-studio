"""Épisodes au format « histoire » écrits par Claude (20/12) → scripts contrôlés, rangés dans bank_v6.

Usage : python -m tools.ecrire_histoire chemin/lot.py [--write]
Le lot définit EPISODES = [ {...}, ... ] :
  {"city", "titre", "serie", "partie", "trame", "fin", "rival"?, "question",
   "faits": {"f1": {"fait": phrase sourcée (avec ses chiffres et sa date), "source": url, "repere": texte court
                     de la légende}, ...},
   "lignes": [H(texte, image, bulle=, badge=, fait="f1", panneau={titre, lignes, chiffre, detail, source},
                params={...}, visage=, ecran=, qui=, carte=(type, texte))]}
image : fait | perso | maire | rival | foule | ville | objet:<nom> | lieu:<nom> (voir lbf/histoire.py).
Contrôles : viral_lint (histoire), chiffres des panneaux présents dans le fait sourcé, variété des trames et des
fins par rapport aux derniers épisodes (l'explosion n'est plus une fin par défaut), contrôle éditorial, plan 3D."""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import runpy
import sys

sys.path.insert(0, ".")
from lbf import auteur, editorial, histoire, planner_v2, viral_lint  # noqa: E402

TRAMES = {"panne", "duel", "journal", "journee", "promesse", "avant_apres", "vote", "enquete", "chantier", "visite"}
FINS = {"question", "rappel", "a_suivre", "retournement", "image", "boucle"}      # plus d'explosion (21/12)


def H(texte, image="perso", bulle=None, badge=None, fait=None, panneau=None, params=None, visage=None, ecran=None,
      qui=None, carte=None, effet=None, geste=None, entre=None, seul=None, vide=None, decor=None):
    return {"texte": texte, "image": image, "bulle": bulle, "badge": badge, "fait": fait, "panneau": panneau,
            "params": params, "visage": visage, "ecran": ecran, "qui": qui, "carte": carte, "effet": effet, "geste": geste,
            "entre": entre, "seul": seul, "vide": vide, "decor": decor}


_PRIS: set = set()

# Place réelle sur chaque support (blender/objets.py coupe au-delà, sans prévenir : « LE GAGNANT PAI », 23/12)
PLACE = {"calendrier": {"mois": 12, "annee": 12}, "cartons": {"texte": 14}, "plateau_tv": {"texte": 28}, "tableau": {"texte": 22, "lignes": 22},
         "telephone": {"texte": 16, "lignes": 16}, "caddie": {"prix": 10}, "bureau": {"texte": 12}, "trophee": {"texte": 18},
         "travaux": {"texte": 18}, "gateau": {"texte": 18}, "dinde": {"texte": 16}, "cartes": {"titre": 14, "nom": 16},
         "viennoiserie": {"texte": 18}, "fromage": {"texte": 18}, "galette": {"texte": 18},
         "addition": {"titre": 18, "lignes": 20, "total": 16}, "rond_point": {"texte": 14},
         "jeu": {"texte": 14}, "papier_toilette": {"lignes": 12, "prix": 9},
         "part": {"texte": 14}, "tele": {"texte": 32, "chaine": 3},
         "boite": {"etiquette": 16}, "chou": {"texte": 16}, "ascenseur": {"texte": 5, "panne": 18},
         "porte": {"texte": 10}, "mot": {"lignes": 22}, "balai": {"texte": 14}}


def trop_long(image: str, params: dict, ecran: str | None = None) -> list[str]:
    """Textes qui seraient coupés à l'image, sur l'objet ou l'écran demandé."""
    nom = str(image).split(":")[-1]
    vus = dict(params or {})
    if ecran and nom == "plateau_tv":
        vus["texte"] = ecran
    out = []
    for k, n in PLACE.get(nom, {}).items():
        v = vus.get(k)
        out += [f"« {x} » ({len(str(x))} signes, {nom} : {n} max)" for x in (v if isinstance(v, list) else [v])
                if x is not None and len(str(x)) > n]
    return out


def _banque() -> list[dict]:
    out = []
    for p in glob.glob("content/scripts/bank_v6/*/*.json"):
        try:
            s = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if s.get("format_histoire"):
            out.append(s)
    return sorted(out, key=lambda s: s.get("ecrit_le") or "")


def _chiffres(t: str) -> set[str]:
    t = re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3}(?!\d))", "", str(t))     # « 450 000 » = un seul nombre
    return set(re.findall(r"\d+(?:[,.]\d+)?", t))


def variete(e: dict, sid: str, banque: list[dict]) -> tuple[list[str], list[str]]:
    """Refus si l'épisode rejoue la même trame ou la même fin que les derniers ; explosion au plus 1 fois sur 8."""
    err, warn = [], []
    autres = [s for s in banque if s.get("id") != sid]
    der = autres[-2:]
    if e.get("trame") not in TRAMES:
        err.append(f"trame inconnue « {e.get('trame')} » ({', '.join(sorted(TRAMES))})")
    elif any(s.get("trame") == e["trame"] for s in der):
        err.append(f"trame « {e['trame']} » déjà jouée dans les 2 derniers épisodes : en choisir une autre")
    if e.get("fin") not in FINS:
        err.append(f"fin inconnue « {e.get('fin')} » ({', '.join(sorted(FINS))})")
    elif e["fin"] == "a_suivre" and (e.get("saga") or {}).get("sur", 0) > e.get("partie", 9):
        pass                                        # feuilleton : chaque partie sauf la dernière coupe au pire moment
    elif any(s.get("fin") == e["fin"] for s in der):
        err.append(f"fin « {e['fin']} » déjà utilisée dans les 2 derniers épisodes")
    if re.search(r"explos|boum\b", " ".join(ln["texte"] for ln in e["lignes"]), re.I):
        err.append("aucune explosion, ni à l'image ni dans le texte (demande du propriétaire, 21/12)")
    ouv = (e["lignes"][0].get("effet") or "").split(":")[0]
    if not ouv:
        err.append("1re réplique sans « effet » : il doit se passer quelque chose d'énorme à l'écran avant 2 s")
    elif any(((s.get("scenes") or [{}])[0].get("effet") or "").split(":")[0] == ouv for s in autres[-1:]):
        err.append(f"ouverture « {ouv} » déjà utilisée dans l'épisode précédent : en choisir une autre")
    if e["lignes"][0].get("badge"):
        err.append("1re réplique avec « badge » : l'étiquette rouge s'affiche par-dessus le titre, l'enlever")
    imgs = {ln["image"] for ln in e["lignes"] if ln["image"].startswith(("objet:", "lieu:"))}
    if der:
        prev = {sc.get("image") for sc in der[-1].get("scenes", []) if str(sc.get("image", "")).startswith(("objet:", "lieu:"))}
        if imgs and len(imgs & prev) > len(imgs) / 2:
            warn.append(f"plus de la moitié des objets déjà vus dans {der[-1]['id']} : {sorted(imgs & prev)}")
    return err, warn


def build(e: dict, banque: list[dict]) -> tuple[dict, list, list]:
    city = e["city"]
    pre = auteur.PREFIX[city]
    nums = [int(p.rsplit("-v", 1)[1][:3]) for p in glob.glob(f"content/scripts/bank_v6/{city}/{pre}-v*.json")]
    nums += [int(x.rsplit("-v", 1)[1]) for x in _PRIS if x.startswith(pre + "-v")]
    meme = [s["id"] for s in banque if s.get("city") == city and s.get("title_cover") == e["titre"][:40]]
    sid = e.get("id") or (meme[0] if meme else f"{pre}-v{max(nums, default=0) + 1:03d}")
    _PRIS.add(sid)
    faits = e.get("faits") or {}
    err: list[str] = []
    segs, scenes, used = [], [], []
    for i, ln in enumerate(e["lignes"]):
        n = {"id": f"n{i}", "text": str(ln["texte"]).strip(), "accent_words": [],
             "claim_type": "fait_public" if ln.get("fait") else "fiction_satirique"}
        if i == 0:
            n["role"] = "accroche"
        segs.append(n)
        sc = {"id": f"s{i}", "narration_ids": [f"n{i}"], "image": ln["image"], "camera": "closeup", "set": [],
              "onscreen_text": "", "comic_action": n["text"], "expected_result": "", "actions": [], "gags": []}
        if not histoire.valide(ln["image"]):
            err.append(f"réplique {i + 1} : image inconnue « {ln['image']} »")
        for k in ("bulle", "badge", "visage", "ecran", "qui", "effet", "geste", "entre", "decor"):
            if ln.get(k):
                sc[k] = str(ln[k]).strip()
        for k in ("seul", "vide"):
            if ln.get(k):
                sc[k] = True
        for k, connus in (("geste", histoire.GESTES), ("effet", histoire.EFFETS), ("entre", {"gauche", "droite"}),
                          ("decor", histoire.DECORS)):
            if sc.get(k) and sc[k].split(":")[0] not in connus:
                err.append(f"réplique {i + 1} : {k} inconnu « {sc[k]} » ({', '.join(sorted(connus))})")
        if sc.get("effet") == "geant" and ln["image"] not in ("maire", "rival"):
            err.append(f"réplique {i + 1} : l'effet « geant » grandit le maire, il ne se voit que sur l'image « maire » ou « rival »")
        if sc.get("effet") == "glisse" and ln["image"] != "lieu:restaurant" or sc.get("effet") == "surgit" and ln["image"] != "objet:homard":
            err.append(f"réplique {i + 1} : « glisse » ne marche que sur lieu:restaurant, « surgit » que sur objet:homard (saladier)")
        if sc.get("qui") and sc["qui"] != "maire" and sc["qui"] not in histoire.QUI:
            err.append(f"réplique {i + 1} : personnage inconnu « {sc['qui']} » ({', '.join(sorted(histoire.QUI))})")
        if ln.get("visage") and ln["visage"] not in planner_v2.VISAGES:
            err.append(f"réplique {i + 1} : visage inconnu « {ln['visage']} » ({sorted(planner_v2.VISAGES)})")
        if ln.get("params"):
            sc["objet_params"] = dict(ln["params"])
        for x in trop_long(ln["image"], ln.get("params"), ln.get("ecran")):
            err.append(f"réplique {i + 1} : texte coupé à l'image {x}")
        if ln.get("carte"):
            sc["carte"] = {"type": ln["carte"][0], "texte": str(ln["carte"][1]).upper()[:30]}
        if ln["image"] == "rival" and e.get("rival"):
            sc["rival"] = e["rival"]
        if ln.get("fait"):
            f = faits.get(ln["fait"])
            if not f or not f.get("source", "").startswith("http"):
                err.append(f"réplique {i + 1} : fait « {ln['fait']} » sans source")
            else:
                used.append(ln["fait"])
        if ln["image"] == "fait":
            pan = dict(ln.get("panneau") or {})
            f = faits.get(ln.get("fait") or "") or {}
            if not ln.get("fait"):
                err.append(f"réplique {i + 1} : panneau de fait sans « fait= » (le fait sourcé qu'il affiche)")
            pan.setdefault("source", re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", f.get("source", "")).upper())
            vus = _chiffres(" | ".join([str(pan.get("titre", "")), str(pan.get("chiffre", "")), str(pan.get("detail", "")),
                                      *map(str, pan.get("lignes") or [])]))
            manque = vus - _chiffres(f.get("fait", ""))
            if manque:
                err.append(f"réplique {i + 1} : chiffres du panneau absents du fait sourcé {sorted(manque)} "
                           f"(un vrai repère ne s'invente pas)")
            if (len(str(pan.get("titre", ""))) > 24 or any(len(str(x)) > 26 for x in pan.get("lignes") or [])
                    or len(str(pan.get("chiffre", ""))) > 16 or len(str(pan.get("detail", ""))) > 28
                    or len(pan.get("lignes") or []) > 3):
                err.append(f"réplique {i + 1} : panneau trop chargé (titre ≤ 24 signes, 3 lignes ≤ 26, chiffre ≤ 16, "
                           f"détail ≤ 28) : sinon le texte devient illisible sur téléphone")
            sc["fait_carte"] = pan
        scenes.append(sc)
    used = list(dict.fromkeys(used))
    claims = [{"text": faits[k]["fait"], "source": faits[k]["source"], "claim_type": "fait_public"} for k in used]
    s = {"id": sid, "city": city, "synopsis_id": None, "format": "A", "length": "long", "format_v6": True,
         "format_histoire": True, "format_court": False, "auteur": "claude",
         "title_cover": str(e["titre"])[:40], "situation": e.get("situation", ""), "mot_gag": e.get("mot_gag", ""),
         "serie": e.get("serie") or city, "partie": e.get("partie"), "trame": e.get("trame"), "fin": e.get("fin"),
         "rival": e.get("rival"), "question": e.get("question"), "decor": e.get("decor"),
         "partage": e.get("partage"), **({"refonte": int(e["refonte"])} if e.get("refonte") else {}),
         "reperes": [{"texte": faits[k].get("repere") or faits[k]["fait"],
                      "source": re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", faits[k]["source"])} for k in used],
         "heros": {"prenom": "Enzo", "age": 14}, "buzz": {"fait": claims[0]["text"] if claims else ""},
         "anchor": claims[0]["text"] if claims else "", "hook_variants": [segs[0]["text"]], "selected_hook": 0,
         "ending_variants": [segs[-1]["text"]], "selected_ending": 0, "narration_segments": segs, "scenes": scenes,
         "cta_primary": segs[-1]["text"], "cta_commercial": {"type": "visual_product", "text": "Collection en bio",
                                                            "product_id": auteur.PRODUCT.get(city, "tee-pays-bugue")},
         "claims": claims, "sources": [c["source"] for c in claims],
         "disclosure": "Fiction humoristique en animation 3D. Les repères affichés sur les panneaux sont réels et sourcés.",
         "ouvertures": [str(x).strip() for x in (e.get("ouvertures") or []) if str(x).strip()][:3],
         "editorial_notes": "Écrit par Claude (format histoire, 20/12). " + e.get("note", "")}
    s["word_count"] = sum(viral_lint.mots(x["text"]) for x in segs)
    s["ecrit_le"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") + f".{len(_PRIS):02d}"
    if e.get("saga"):                               # feuilleton : titre commun, partie n sur N, coupure sauf à la fin
        sg = e["saga"]
        s["saga"] = {"id": sg.get("id"), "titre": sg.get("titre"), "partie": e.get("partie"), "sur": int(sg.get("sur") or 0),
                     **({"indice": sg["indice"]} if sg.get("indice") else {})}
        if not (sg.get("id") and sg.get("titre") and s["saga"]["sur"] >= 2 and 1 <= int(e.get("partie") or 0) <= s["saga"]["sur"]):
            err.append("saga incomplète : id, titre, sur (≥ 2), et partie entre 1 et sur")
        elif (e["partie"] < s["saga"]["sur"]) != (e.get("fin") == "a_suivre"):
            err.append("saga : fin « a_suivre » sur toutes les parties sauf la dernière (qui donne la réponse)")
        if len(str(sg.get("titre") or "")) > 26:
            err.append("titre de la saga trop long (26 signes max)")
    err += list(viral_lint.check(s)["blocking"])
    v_err, warn = variete(e, sid, banque)
    err += v_err
    warn += viral_lint.check(s)["warnings"]
    ed = editorial.check(s)
    err += [f"éditorial : {x}" for x in ed.get("blocking", [])]
    try:
        ep = planner_v2.plan(json.loads(json.dumps(s)))
        ed2 = editorial.check(ep)
        if ed2.get("decision") not in (None, "pass"):
            err.append(f"éditorial (plan) : {ed2.get('decision')} {ed2.get('review') or ed2.get('blocking') or ''}")
    except Exception as ex:   # noqa: BLE001
        err.append(f"plan 3D : {type(ex).__name__} {ex}")
    return s, err, warn


def main() -> int:
    eps = runpy.run_path(sys.argv[1], init_globals={"H": H})["EPISODES"]
    banque = _banque()
    ok = True
    for e in eps:
        s, errs, warn = build(e, banque)
        print(f"{s['id']} « {s['title_cover']} » ({s['trame']}, fin {s['fin']}) : {len(s['narration_segments'])} "
              f"répliques, {s['word_count']} mots, {len(s['claims'])} vrais faits"
              + (f" — REFUS : {errs}" if errs else " — OK") + (f" (avert. {warn[:3]})" if warn else ""))
        if errs:
            ok = False
            continue
        banque.append(s)
        if "--write" in sys.argv:
            p = f"content/scripts/bank_v6/{s['city']}/{s['id']}.json"
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(json.dumps(s, ensure_ascii=False, indent=2))
            print("  écrit :", p)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
