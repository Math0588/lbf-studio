"""Fabrication 24 h/24 dans GitHub Actions (PC éteint).

Un passage : prochain script non utilisé (état versionné dans state/studio.json) → planner_v2.plan →
produce.produce("final") → vidéo, couverture et métadonnées envoyées dans la release publique « reserve »
de ce dépôt → index.json (file d'attente lue par le diffuseur) mis à jour.

Ordre : pilotes réécrits prioritaires, puis la banque (villes alternées, worker.bank_scripts)."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import config

STATE = config.ROOT / "state" / "studio.json"
RELEASE = "reserve"
PRIORITY = [f"{i}.json" for i in (   # format v6 d'abord (seul format fabriqué par défaut), villes alternées
    "lsv-v111", "lsv-v112", "lsv-v113",                                                         # 31/12 : « Qui tape au plafond ? »
    "bdv-v107", "bdv-v108", "bdv-v109", "mrv-v107", "mrv-v108", "mrv-v109",                                                         # 29/12 : « Qui a pété ? »
    "glv-v108", "mlv-v107", "glv-v109", "mcv-v012", "mcv-v013", "mcv-v014",                     # 28/12 : les deux premiers feuilletons
    "lsv-v110", "bdv-v106", "mlv-v106",                                                         # 26/12 : à fabriquer en premier
    "mlv-v105", "glv-v107", "mrv-v106",                                                         # 25/12 : à fabriquer en premier
    "dfv-v106", "bdv-v105", "mcv-v011",
    "mrv-v105", "lsv-v109", "zmv-v106",
    "mcv-v010", "glv-v106", "zmv-v105", "bdv-v104", "dfv-v105", "rnv-v105", "mrv-v104",
    "mlv-v104", "mlv-v103",
    "rnv-v001", "bdv-v001", "mcv-h01", "bdv-u09", "glv-u07", "mcv-u07", "bdv-u07", "mlv-u07", "zmv-u07", "mrv-u07", "bdv-u08", "mlv-u08",
    "mcv-u03", "mlv-u05", "zmv-u04", "bdv-u03", "glv-u04", "mrv-u05", "mcv-u05", "mlv-u04", "zmv-u05", "bdv-u02",
    "glv-u06", "mrv-u04", "mcv-u04", "mlv-u06", "zmv-u03", "bdv-u05", "glv-u03", "mcv-u06", "mlv-u03", "zmv-u06",
    "bdv-u04", "glv-u05")]
ALREADY_PUBLISHED = {"bdv-s01e01"}   # publié avant la fabrication cloud
MAX_ATTEMPTS = 2


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"produced": [], "attempts": {}, "skipped": []}


def save_state(st: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def candidates() -> list[Path]:
    from .worker import bank_scripts
    scripts = config.CONTENT / "scripts"
    first = []
    for n in PRIORITY:                      # cherché à la racine puis dans toutes les banques
        hit = [scripts / n] if (scripts / n).exists() else sorted(scripts.glob(f"bank*/*/{n}"))
        first += hit[:1]
    rest = [p for p in bank_scripts() if p not in first]
    return first + rest


def release_assets() -> dict:
    """nom → date (ISO) de chaque fichier de la release."""
    r = gh("release", "view", RELEASE, "--json", "assets", check=False)
    if r.returncode != 0:
        return {}
    return {a["name"]: a.get("updatedAt") or a.get("createdAt") or ""
            for a in json.loads(r.stdout or "{}").get("assets", [])}


def release_names() -> set:
    return set(release_assets())


# Réservation : chaque passage pose « <id>.<run>.encours » dans la release avant de fabriquer, pour que
# les passages parallèles ne fabriquent jamais deux fois le même script. Périmée après CLAIM_H heures
# (passage annulé ou planté).
CLAIM_H = 5
RUN_TAG = os.environ.get("GITHUB_RUN_ID") or "local"


_RUN_LIVE: dict = {}


def _run_live(tag: str) -> bool:
    """La réservation appartient-elle à un passage encore en cours ? (annulé ou fini : réservation libérée)"""
    if tag == RUN_TAG or not tag.isdigit():
        return True
    if tag not in _RUN_LIVE:
        r = gh("run", "view", tag, "--json", "status", check=False)
        try:
            _RUN_LIVE[tag] = json.loads(r.stdout).get("status") != "completed" if r.returncode == 0 else True
        except json.JSONDecodeError:
            _RUN_LIVE[tag] = True
    return _RUN_LIVE[tag]


def claims(assets: dict | None = None) -> dict:
    """id → [(date, run)] des réservations encore valides (moins de CLAIM_H heures ET passage encore en cours)."""
    assets = release_assets() if assets is None else assets
    lim = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=CLAIM_H)).isoformat()
    out = {}
    for n, at in assets.items():
        if n.endswith(".encours") and n.count(".") >= 2:
            sid, tag = n[:-len(".encours")].rsplit(".", 1)
            if (at or "9") >= lim[:19] and _run_live(tag):
                out.setdefault(sid, []).append((at, tag))
    return out


def manual_holds() -> set:
    """state/en_cours.json : scripts lancés par d'anciens passages (avant les réservations), jusqu'à « until »."""
    f = config.ROOT / "state" / "en_cours.json"
    if not f.exists():
        return set()
    d = json.loads(f.read_text(encoding="utf-8"))
    return set(d.get("ids", [])) if dt.datetime.now(dt.timezone.utc).isoformat() < d.get("until", "") else set()


def claim(sid: str) -> bool:
    """Réserve sid ; en cas de course, le plus ancien (puis le plus petit run) garde la main."""
    f = config.OUTPUT / "upload" / f"{sid}.{RUN_TAG}.encours"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(RUN_TAG)
    upload([f])
    time.sleep(8)
    mine = sorted(claims().get(sid, []))
    if mine and mine[0][1] != RUN_TAG:
        unclaim(sid)
        return False
    return True


def unclaim(sid: str):
    gh("release", "delete-asset", RELEASE, f"{sid}.{RUN_TAG}.encours", "-y", check=False)


def a_refaire(sc: dict, assets: dict, publies: set) -> bool:
    """« refonte » (2, 3…) dans le script : la vidéo est refabriquée et remplacée dans la réserve (image ou montage
    corrigés). Un petit fichier <id>.refonte2.txt dans la release dit que c'est fait. Jamais une vidéo déjà publiée ;
    l'ancienne version reste en secours tant que la nouvelle n'est pas prête."""
    n = int(sc.get("refonte") or 0)
    return n > 1 and sc["id"] not in publies and f"{sc['id']}.refonte{n}.txt" not in assets


def next_script(st: dict, offset: int = 0, exclude: tuple = ()) -> Path | None:
    """offset-ième script non fabriqué : plusieurs passages en parallèle prennent chacun le leur."""
    assets = release_assets()
    names = set(assets)
    publies = published_ids()
    made = {p["id"] for p in st.get("produced", []) if isinstance(p, dict)} | publies   # même supprimées de la réserve
    pris = {sid for sid, cl in claims(assets).items() if all(tag != RUN_TAG for _, tag in cl)} | set(exclude) \
        | manual_holds() | set(st["skipped"]) | ALREADY_PUBLISHED
    done = {n[:-4] for n in names if n.endswith(".mp4")} | made
    skip = offset
    from . import viral_lint
    cands = candidates()

    from . import voix_externe

    def rank(p):
        sc = json.loads(p.read_text(encoding="utf-8"))
        if sc.get("auteur") == "claude":   # épisodes écrits par Claude : dans l'ordre d'écriture (file d'attente)
            return (-2, sc.get("ecrit_le", ""))
        histoire = any(x.get("gags") or x.get("actions") for x in sc.get("scenes", []))
        if histoire and voix_externe.available(sc):
            return (-1, "")                # voix enregistrée prête : on la fabrique en premier
        return (0 if histoire else (1 if viral_lint.check(sc, strict=True)["ok"] else 2), "")
    # priorités (actualité) d'abord, puis épisodes de Claude, histoires avec voix, histoires absurdes, le reste validé
    prio = {p: i for i, p in enumerate(candidates()[:len(PRIORITY)])}
    cands = sorted(cands, key=lambda p: (0, prio[p], "") if p in prio else (1, *rank(p)))
    for p in cands:
        sc = json.loads(p.read_text(encoding="utf-8"))
        sid = sc["id"]
        if sid in pris or (sid in done and not a_refaire(sc, assets, publies)) or st["attempts"].get(sid, 0) >= MAX_ATTEMPTS:
            continue
        if not viral_lint.check(sc)["ok"]:   # ancien script « soft » ou incomplet : jamais fabriqué
            continue
        if sc.get("a_verifier"):              # fait pas assez sourcé : en attente de vérification
            continue
        # format court « Si X était maire » seulement (11/12) : l'ancien format long n'est plus jamais fabriqué
        formats = os.environ.get("FORMATS", "histoire").split(",")
        if not any(sc.get(f"format_{f.strip()}") for f in formats):
            continue
        if skip:
            skip -= 1
            continue
        return p
    return None


def published_ids() -> set:
    """Épisodes déjà publiés (état public du diffuseur) : jamais refabriqués, même supprimés de la réserve."""
    import urllib.request
    try:
        pubs = json.loads(urllib.request.urlopen(
            "https://raw.githubusercontent.com/Math0588/lbf-diffusion/main/state/publications.json", timeout=30).read())
        return {p["episode_id"] for p in pubs if p.get("status") in ("published", "publication_uncertain")}
    except Exception:
        return set()


def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} : {r.stderr.strip()[:300]}")
    return r


def ensure_release():
    if gh("release", "view", RELEASE, check=False).returncode != 0:
        gh("release", "create", RELEASE, "--title", "Réserve de vidéos",
           "--notes", "Vidéos prêtes à publier (fabrication automatique).", "--latest=false")


def upload(files: list[Path]):
    gh("release", "upload", RELEASE, *map(str, files), "--clobber")


def produce_one(st: dict, script: Path) -> dict:
    from . import planner_v2, produce
    s = json.loads(script.read_text(encoding="utf-8"))
    sid = s["id"]
    t0 = time.time()
    ep_path = planner_v2.plan_file(script)
    rep = produce.produce(ep_path, "final")
    return verdict(st, sid, ep_path, rep, t0)


def verdict(st: dict, sid: str, ep_path: Path, rep: dict, t0: float) -> dict:
    if rep.get("status") != "qa_passed":
        print(f"[studio] {sid} : {rep.get('status')} — QA : "
              + ", ".join(c["check"] for c in rep.get("qa", {}).get("checks", []) if not c["ok"]), flush=True)
        st["attempts"][sid] = st["attempts"].get(sid, 0) + 1   # seul un échec réel compte (pas une annulation)
        if rep.get("status") == "rejected":
            st["skipped"].append(sid)
        mp4 = config.OUTPUT / "episodes" / sid / f"{sid}.mp4"
        if mp4.exists():     # vidéo refusée gardée pour la relecture (release « bench »), jamais publiée
            ref = mp4.with_name(f"{sid}_refus.mp4")
            ref.write_bytes(mp4.read_bytes())
            gh("release", "upload", "bench", str(ref), "--clobber", check=False)
        return {"id": sid, "ok": False, "status": rep.get("status")}
    return livrer(st, sid, ep_path, rep, t0)


def livrer(st: dict, sid: str, ep_path: Path, rep: dict, t0: float) -> dict:
    """Vidéo validée : envoyée dans la release « reserve » avec sa couverture et ses métadonnées."""
    from . import seo
    pub = config.OUTPUT / "episodes" / sid / "publication"
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    manifest = json.loads((pub / "manifest.json").read_text(encoding="utf-8"))
    caption = (pub / "caption.txt").read_text(encoding="utf-8")
    if rep.get("musique_libre"):                  # filet : la légende publiée crédite toujours le morceau (CC BY 4.0)
        caption = seo.crediter(caption, rep["musique_libre"])
    meta = {"episode_id": sid, "city": ep["city_id"], "title": ep["title_cover"],
            "caption": caption,
            "credits": (pub / "CREDITS.txt").read_text(encoding="utf-8"),
            "manifest": manifest, "seo": seo.avec_credit(ep.get("seo", {}), rep.get("musique_libre")),
            "musique": rep.get("musique"),
            "musique_libre": rep.get("musique_libre"),   # morceau de Kevin MacLeod (CC BY 4.0), crédité en légende
            "narration": [x["text"] for x in ep["narration_segments"]],
            "premier_commentaire": ep.get("premier_commentaire"),
            "sources": ep.get("sources", []),     # source du fait réel, citée dans le commentaire auto
            "produced_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "render": {k: rep.get("render", {}).get(k) for k in ("engine", "res", "samples", "frames", "wall_s")},
            "steps": rep.get("steps")}
    tmp = config.OUTPUT / "upload"
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / f"{sid}.mp4").write_bytes((pub / "video.mp4").read_bytes())
    (tmp / f"{sid}.jpg").write_bytes((pub / "cover.jpg").read_bytes())
    (tmp / f"{sid}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    extra = []
    for v in manifest.get("variantes") or []:          # ouvertures testées en trial reels : <id>_o2.mp4, <id>_o3.mp4
        f = tmp / f"{sid}_o{v['rang']}.mp4"
        f.write_bytes((pub / v["fichier"]).read_bytes())
        extra.append(f)
    if int(ep.get("refonte") or 0) > 1:
        marque = tmp / f"{sid}.refonte{ep['refonte']}.txt"
        marque.write_text(meta["produced_at"], encoding="utf-8")
        extra.append(marque)
    upload([tmp / f"{sid}.mp4", tmp / f"{sid}.jpg", tmp / f"{sid}.json"] + extra)
    st["produced"].append({"id": sid, "city": ep["city_id"], "title": ep["title_cover"],
                           "at": meta["produced_at"], "wall_s": round(time.time() - t0)})
    save_state(st)
    publish_index(st)
    print(f"[studio] {sid} prêt en {round(time.time() - t0)} s", flush=True)
    return {"id": sid, "ok": True}


def publish_index(st: dict):
    """index.json reconstruit depuis la release (sûr même avec des passages parallèles), ordre de fabrication."""
    names = release_names()
    items = []
    for p in candidates():
        s = json.loads(p.read_text(encoding="utf-8"))
        if f"{s['id']}.mp4" in names and f"{s['id']}.json" in names:
            items.append({"id": s["id"], "city": s.get("city"), "title": s.get("title_cover")})
    st = {"produced": items}
    idx = config.OUTPUT / "upload" / "index.json"
    idx.parent.mkdir(parents=True, exist_ok=True)
    idx.write_text(json.dumps({"updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                               "items": st["produced"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    upload([idx])


# ----------------------------------------------------------------- fabrication en 3 temps sur plusieurs machines
# preparer (1 machine : script, voix, réalisation, cadrage) → rendu (N machines en même temps, chacune un morceau
# d'images) → finir (1 machine : son, montage, QA, envoi). Les fichiers passent d'une machine à l'autre par les
# artefacts du passage GitHub Actions (.github/workflows/produce.yml).
PREP = config.OUTPUT / "prep.json"
MORCEAUX = config.OUTPUT / "morceaux"


def _sortie(**kw):
    f = os.environ.get("GITHUB_OUTPUT")
    print("[studio] " + " ".join(f"{k}={v}" for k, v in kw.items()), flush=True)
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            for k, v in kw.items():
                fh.write(f"{k}={v}\n")


def etape_preparer() -> int:
    from . import planner_v2, produce
    from .audio import VoixIndisponible
    st = load_state()
    ensure_release()
    rien = dict(sid="", morceaux="[]", n=0)
    from . import tts_azure, tts_elevenlabs, tts_gemini
    if os.environ.get("REQUIRE_GOOD_VOICE", "true") == "true" and not (
            tts_elevenlabs.available() or tts_gemini.available() or tts_azure.available()):
        print("[studio] aucune voix de qualité disponible (ElevenLabs, Gemini, Azure) : rien fabriqué", flush=True)
        _sortie(**rien)
        return 0
    time.sleep(min(int(os.environ.get("SLOT", "0") or 0), 20) * 25)
    lost = []
    while True:
        sc = next_script(st, 0, tuple(lost))
        if not sc:
            print("[studio] banque épuisée", flush=True)
            _sortie(**rien)
            return 0
        sid = json.loads(sc.read_text(encoding="utf-8"))["id"]
        if claim(sid):
            break
        print(f"[studio] {sid} déjà pris par un autre passage", flush=True)
        lost.append(sid)
    print(f"[studio] script : {sid}", flush=True)
    try:
        ep_path = planner_v2.plan_file(sc)
        rep = produce.produce(ep_path, "final", etape="preparer")
    except VoixIndisponible as e:              # quota de voix épuisé : reporté, sans pénaliser le script
        print(f"[studio] {sid} reporté : {e}", flush=True)
        unclaim(sid)
        _sortie(**rien)
        return 0
    except Exception as e:
        print(f"[studio] échec de la préparation de {sid} : {type(e).__name__} {str(e)[:500]}", flush=True)
        st["attempts"][sid] = st["attempts"].get(sid, 0) + 1
        save_state(st)
        unclaim(sid)
        _sortie(**rien)
        return 0
    if rep.get("status") != "prepared":
        print(f"[studio] {sid} : {rep.get('status')}", flush=True)
        st["attempts"][sid] = st["attempts"].get(sid, 0) + 1
        if rep.get("status") == "rejected":
            st["skipped"].append(sid)
        save_state(st)
        unclaim(sid)
        _sortie(**rien)
        return 0
    job = config.OUTPUT / "episodes" / sid / "job_final.json"
    n = len(produce.bornes_morceaux(json.loads(job.read_text(encoding="utf-8")),
                                    int(os.environ.get("RENDER_CHUNKS", "8") or 8)))
    PREP.write_text(json.dumps({"sid": sid, "ep": str(ep_path.relative_to(config.ROOT)), "morceaux": n,
                                "t0": time.time()}), encoding="utf-8")
    _sortie(sid=sid, morceaux=json.dumps(list(range(n))), n=n)
    return 0


def etape_rendu(k: int, n: int) -> int:
    from . import produce
    prep = json.loads(PREP.read_text(encoding="utf-8"))
    job = config.OUTPUT / "episodes" / prep["sid"] / "job_final.json"
    produce.rendre_morceau(job, k, n, MORCEAUX)
    return 0


def etape_finir() -> int:
    from . import produce
    prep = json.loads(PREP.read_text(encoding="utf-8"))
    sid = prep["sid"]
    ep_path = config.ROOT / prep["ep"]
    st = load_state()
    job = config.OUTPUT / "episodes" / sid / "job_final.json"
    try:
        produce.assembler_morceaux(job, MORCEAUX)
        rep = produce.produce(ep_path, "final", etape="finir")
        r = verdict(st, sid, ep_path, rep, prep.get("t0", time.time()))
    except Exception as e:
        print(f"[studio] échec de {sid} : {type(e).__name__} {str(e)[:500]}", flush=True)
        st["attempts"][sid] = st["attempts"].get(sid, 0) + 1
        r = {"ok": False}
    unclaim(sid)
    save_state(st)
    print(f"[studio] {sid} : {'prêt' if r.get('ok') else 'échec'}", flush=True)
    return 0 if r.get("ok") else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "preparer":
        return etape_preparer()
    if len(sys.argv) > 1 and sys.argv[1] == "rendu":
        return etape_rendu(int(sys.argv[2]), int(sys.argv[3]))
    if len(sys.argv) > 1 and sys.argv[1] == "finir":
        return etape_finir()
    max_n = int(os.environ.get("MAX_VIDEOS", "1") or 1)
    budget = float(os.environ.get("TIME_BUDGET_MIN", "270")) * 60
    t0 = time.time()
    st = load_state()
    ensure_release()
    made = 0
    # voix de secours (Piper) jugée trop mauvaise : on ne fabrique qu'avec ElevenLabs, Chatterbox ou Azure
    from . import tts_azure, tts_elevenlabs, tts_gemini
    if os.environ.get("REQUIRE_GOOD_VOICE", "true") == "true" and not (
            tts_elevenlabs.available() or tts_gemini.available() or tts_azure.available()):
        print("[studio] aucune voix de qualité disponible (ElevenLabs, Gemini, Azure) : rien fabriqué", flush=True)
        return 0
    # passages lancés ensemble : départs décalés, puis chacun prend le premier script non réservé
    slot = int(os.environ.get("SLOT", "0") or 0)
    time.sleep(min(slot, 20) * 25)
    lost = []
    first = True
    # une vidéo peut prendre ~2 h : on n'en commence une nouvelle que s'il reste ce temps avant la limite
    while made < max_n and (first or time.time() - t0 < budget - 7200):
        first = False
        sc = next_script(st, 0, tuple(lost))
        if not sc:
            print("[studio] banque épuisée", flush=True)
            break
        sid = json.loads(sc.read_text(encoding="utf-8"))["id"]
        if not claim(sid):
            print(f"[studio] {sid} déjà pris par un autre passage", flush=True)
            lost.append(sid)
            continue
        print(f"[studio] script : {sid}", flush=True)
        try:
            r = produce_one(st, sc)
        except Exception as e:
            from .audio import VoixIndisponible
            if isinstance(e, VoixIndisponible):      # quota de voix épuisé : on s'arrête, sans pénaliser le script
                print(f"[studio] {sid} reporté : {e}", flush=True)
                unclaim(sid)
                break
            print(f"[studio] échec {sc.name} : {type(e).__name__} {str(e)[:500]}", flush=True)
            sid = json.loads(sc.read_text(encoding="utf-8"))["id"]
            st["attempts"][sid] = st["attempts"].get(sid, 0) + 1
            r = {"ok": False}
        unclaim(sid)
        save_state(st)
        made += 1 if r.get("ok") else 0
        if not r.get("ok") and os.environ.get("STOP_ON_FAIL") == "true":
            break
    print(f"[studio] {made} vidéo(s) fabriquée(s) en {round((time.time() - t0) / 60)} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
