"""Épisodes v6 écrits par Claude (format compact → script complet, contrôlés, rangés dans bank_v6).

Usage : python -m tools.ecrire_v6 chemin/episodes.py [--write]
Le fichier d'épisodes définit EPISODES = [ {...}, ... ] au format compact :
  {"city": ..., "titre": ..., "situation": ..., "mot_gag": ..., "sujet": {"fait", "citation"?, "source",
   "concordantes"?: [...]}, "lignes": [L(texte, camera, [decor], fait=, carte=(type, texte), ecran=, maire=,
   perso=, foule=, gags=[...])]}
Contrôles : viral_lint (v6), une seule phrase « fait », citation exacte, ≤ 215 mots, contrôle éditorial, plan 3D."""
from __future__ import annotations

import glob
import json
import runpy
import sys

sys.path.insert(0, ".")
from lbf import auteur, editorial, planner_v2, viral_lint  # noqa: E402


def L(texte, camera="closeup", decor=("fountain",), fait=False, carte=None, ecran="", maire=None, perso=None,
      foule=None, gags=(), action=None):
    def who(x):
        if not x:
            return None
        g, v, *o = (list(x) + [None, None])[:3]
        return {"geste": g, "visage": v, "objet": o[0] if o else None}
    gl = []
    for g in gags:
        k, _, v = g.partition(":")
        gl.append({"type": k} if not v else {"type": k, ("espece" if k == "animal" else "qui" if k == "perso"
                                                       else "texte"): v})
    return {"texte": texte, "fait": fait, "camera": camera, "decor": list(decor), "ecran": ecran,
            "carte": {"type": carte[0], "texte": carte[1]} if carte else None,
            "maire": who(maire), "perso": who(perso), "foule": who(foule), "gags": gl, "action": action}


_PRIS: set = set()


def grille(s: dict) -> list[str]:
    """Grille virale (docs/GRILLE_VIRALE.md : .claude/skills vyralcontent + viral-hooks-100, recette 2 M)."""
    import re
    segs = [n["text"] for n in s["narration_segments"]]
    plain = [viral_lint._plain(x) for x in segs]
    gag = viral_lint._plain(s.get("mot_gag") or "")
    err = []
    part = s.get("partage") or ""
    if not re.match(r"(ton|ta|tes) ", part) or viral_lint.mots(part) > 12:
        err.append("grille : partage nominatif absent ou trop long (« ton pote qui … », ≤ 12 mots)")
    if viral_lint.mots(segs[0]) > 14:
        err.append("grille : accroche > 14 mots (elle doit tomber avant 3 s)")
    if gag and not any(gag in x for x in plain[:3]):
        err.append("grille : le mot-gag doit arriver dans les 3 premières phrases")
    if not any("pourquoi" in x for x in plain[:8]):
        err.append("grille : boucle ouverte « Pourquoi ? » avant la 8e phrase")
    if not any("le pire" in x for x in plain):
        err.append("grille : relance au milieu (« Puis le maire annonce le pire »)")
    if not any("sauf moi" in x for x in plain):
        err.append("grille : pivot « Sauf moi. J'avais un plan. »")
    if not any(x.count("puis ") >= 3 for x in plain):
        err.append("grille : rafale « Puis … Puis … Puis … » (tout le monde suit)")
    if re.search(r"\b(chats?|chatons?|chiens?|canards?|pigeons?|vaches?|tortues?|moutons?|lapins?|poules?|cochons?)\b",
                 " ".join(plain)) or any(g.get("type") == "animal" for sc in s["scenes"] for g in sc.get("gags", [])):
        err.append("grille : pas d'animaux (consigne du propriétaire : des humains, des situations, le maire)")
    if len(segs) < 2 or not plain[-2].startswith("partie 2"):
        err.append("grille : « Partie 2 : … » juste avant l'appel au partage")
    ouv = s.get("ouvertures") or []
    if len(ouv) != 3 or any(viral_lint.mots(o) > 8 for o in ouv):
        err.append("grille : 3 « ouvertures » (≤ 7 mots : question, chiffre/enjeu, contradiction) — skill story-loop")
    return err


OUVRE = r"\?|\b(mais|sauf|puis|pire|alors|jusqu|plus tard|resultat|probleme|pourquoi|soudain|d'abord|encore|du coup|" \
        r"plan|attend|partie 2|parce|jamais|personne|depuis|demain|compteur)\b|:\s*$"


def boucles(s: dict) -> list[str]:
    """Story loop (avertissement) : suites de phrases qui ferment sans rouvrir de question."""
    import re
    segs = [n["text"] for n in s["narration_segments"]][:-2]
    out, run = [], []
    for i, t in enumerate(segs, 1):
        if re.search(OUVRE, viral_lint._plain(t)):
            run = []
            continue
        run.append(i)
        if len(run) == 3:
            out.append(f"boucles : phrases {run[0]}-{run[-1]} ferment sans rouvrir (relance : conséquence, chiffre, objet planté)")
    return out


def grille_court(s: dict, e: dict) -> list[str]:
    """Format court « Si X était maire » : ce qu'on entend, on le voit. Chaque réplique porte quelque chose à
    l'image (panneau, carte, écran, objet tenu, action) ou dit le mot-gag que toute la ville porte (« tenue »)."""
    import re
    segs = [n["text"] for n in s["narration_segments"]]
    plain = [viral_lint._plain(x) for x in segs]
    gag = viral_lint._plain(s.get("mot_gag") or "")
    err = []
    part = s.get("partage") or ""
    if not re.match(r"(ton|ta|tes) ", part) or viral_lint.mots(part) > 12:
        err.append("grille : partage nominatif absent ou trop long (« ton pote qui … », ≤ 12 mots)")
    if gag and gag not in plain[0]:
        err.append("grille : le mot-gag est dans la 1re phrase (la loi)")
    if not any("pourquoi" in x for x in plain[:4]):
        err.append("grille : « Pourquoi ? » + le vrai fait avant la 4e phrase")
    if not e.get("tenue"):
        err.append("grille : « tenue » (l'objet du mot-gag porté par toute la ville : couronne, cravate…)")
    if re.search(r"\b(chats?|chatons?|chiens?|canards?|pigeons?|vaches?|tortues?|moutons?|lapins?|poules?|cochons?)\b",
                 " ".join(plain)):
        err.append("grille : pas d'animaux")
    for i, ln in enumerate(e["lignes"]):
        if len(ln.get("ecran") or "") > 24:
            err.append(f"grille : écran > 24 signes, coupé à l'image : « {ln['ecran']} »")
        for g in ln.get("gags") or []:
            if g.get("type") == "affiche" and len(g.get("texte") or "") > 22:
                err.append(f"grille : affiche > 22 signes, coupée à l'image : « {g['texte']} »")
        vu = (ln.get("carte") or ln.get("ecran") or ln.get("gags") or ln.get("action") or ln.get("fait")
              or any((ln.get(k) or {}).get("objet") for k in ("maire", "perso", "foule"))
              or (gag and gag in viral_lint._plain(ln["texte"])))
        if not vu:
            err.append(f"grille : réplique {i + 1} sans rien à l'image qui la montre (carte, écran, objet, action, "
                       f"mot-gag) : « {ln['texte'][:50]} »")
    return err


def build(e: dict) -> tuple[dict, list]:
    city = e["city"]
    pre = auteur.PREFIX[city]
    nums = [int(p.rsplit("-v", 1)[1][:3]) for p in glob.glob(f"content/scripts/bank_v6/{city}/{pre}-v*.json")]
    nums += [int(x.rsplit("-v", 1)[1]) for x in _PRIS if x.startswith(pre + "-v")]
    meme = [p for p in glob.glob(f"content/scripts/bank_v6/{city}/{pre}-v*.json")
            if json.load(open(p, encoding="utf-8")).get("title_cover") == e["titre"][:40]]
    sid = e.get("id") or (meme[0].rsplit("/", 1)[1][:-5] if meme else f"{pre}-v{max(nums, default=0) + 1:03d}")
    _PRIS.add(sid)
    su = dict(e["sujet"], verifie=True)
    lignes = list(e["lignes"])
    if e.get("partage"):     # un seul appel final : le partage à une personne précise (grille virale)
        lignes.append(L(f"Envoie ça à {e['partage']}.", "return", ["ground", "mairie"], foule=("point", "content")))
    s = auteur.to_script_v6({"titre": e["titre"], "situation": e["situation"], "mot_gag": e["mot_gag"],
                             "lignes": lignes}, city, sid, su)
    s["partage"] = e.get("partage")
    if e.get("format") == "court":
        s["format_court"] = True
        s["tenue"] = e.get("tenue")
    s["ouvertures"] = [str(x).strip() for x in (e.get("ouvertures") or []) if str(x).strip()][:3]
    for sc_, ln_ in zip(s["scenes"], lignes):       # vraies actions : explosion, fuite, poursuite, envol, chute
        if ln_.get("action"):
            sc_["action"] = ln_["action"]
    s["auteur"] = "claude"
    import datetime as dt
    s["ecrit_le"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") + f".{len(_PRIS):02d}"
    s["buzz"] = e.get("buzz") or su.get("fait")
    s["editorial_notes"] = "Écrit par Claude (format v6, recette 2 M) sur un moment viral réel et sourcé. " + e.get("note", "")
    if s["claims"] and su.get("concordantes"):
        s["claims"][0]["sources_concordantes"] = su["concordantes"]
    errs = auteur.check_v6(s, su) + (grille_court(s, e) if e.get("format") == "court" else grille(s))
    ed = editorial.check(s)
    errs += [f"éditorial : {x}" for x in ed.get("blocking", [])]
    try:
        planner_v2.plan(json.loads(json.dumps(s)))
    except Exception as ex:   # noqa: BLE001
        errs.append(f"plan 3D : {type(ex).__name__} {ex}")
    return s, errs


def main() -> int:
    eps = runpy.run_path(sys.argv[1], init_globals={"L": L})["EPISODES"]
    ok = True
    for e in eps:
        s, errs = build(e)
        lint = viral_lint.check(s)
        lint.setdefault("warnings", [])
        lint["warnings"] = boucles(s) + lint["warnings"]
        print(f"{s['id']} « {s['title_cover']} » : {len(s['narration_segments'])} phrases, {s['word_count']} mots, "
              f"mot-gag ×{viral_lint._plain(' '.join(n['text'] for n in s['narration_segments'])).count(viral_lint._plain(s['mot_gag']))}"
              + (f" — REFUS : {errs}" if errs else " — OK") + (f" (avert. {lint['warnings'][:3]})" if lint.get("warnings") else ""))
        if errs:
            ok = False
            continue
        if "--write" in sys.argv:
            p = f"content/scripts/bank_v6/{s['city']}/{s['id']}.json"
            import os
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(json.dumps(s, ensure_ascii=False, indent=2))
            print("  écrit :", p)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
