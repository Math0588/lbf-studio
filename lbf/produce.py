"""Production complète d'un épisode : contrôle éditorial → voix → 3D → musique → mixage → sous-titres →
montage → couverture → QA → dossier de publication. Chaque étape est reprenable (fichiers déjà faits gardés)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import audio, captions_v2, config, cover, editorial, qa, subtitles

CITY_NAMES = {"bardellaville": "Bardellaville", "melenchonville": "Mélenchonville", "macronville": "Macronville",
              "zemmourville": "Zemmourville", "marineville": "Marineville", "glucksmannville": "Glucksmannville", "durifville": "Durifville", "rinerville": "Rinerville", "lisnardville": "Lisnardville"}


def load_episode(path: Path) -> dict:
    ep = json.loads(Path(path).read_text(encoding="utf-8"))
    ep["city_name"] = CITY_NAMES.get(ep["city_id"], ep["city_id"])
    return ep


def build_job(ep: dict, timeline: dict, out: Path, profile: str) -> Path:
    city = ep.get("city_set") or json.loads((config.CONTENT / "sets" / f"{ep['city_id']}.json").read_text(encoding="utf-8"))
    dur = {s["id"]: s["dur"] for s in timeline["shots"]}
    shots = []
    for sc in ep["scenes"]:
        shots.append({k: sc[k] for k in ("id", "keys", "lens", "parent", "dof", "fstop", "interp", "plans", "cadre_voulu") if k in sc}
                     | {"dur": dur[sc["id"]]})
    job = {"out_dir": str(out / f"render_{profile}"), "profile": profile, "mood": city.get("mood", {}),
           "set": city["set"] + ep.get("extra_set", []), "shots": shots, "events": ep.get("events", []),
           "stills": ep.get("stills", []) if profile != "preview" else []}
    if config.get("RENDER_QUALITY") and profile == "final":
        job["quality"] = config.get("RENDER_QUALITY")
    p = out / f"job_{profile}.json"
    p.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def render(job_path: Path, log: Path) -> dict:
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as lf:
        r = subprocess.run([config.blender_path(), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3", "-P",
                            str(config.BLENDER_ENGINE), "--", str(job_path)], stdout=lf, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise RuntimeError(f"Blender a échoué (code {r.returncode}), voir {log}")
    job = json.loads(job_path.read_text(encoding="utf-8"))
    rp = Path(job["out_dir"]) / "render_report.json"
    if not rp.exists():
        raise RuntimeError(f"Rendu incomplet (aucun rapport), voir {log}")
    rep = json.loads(rp.read_text(encoding="utf-8"))
    rep["wall_s"] = round(time.time() - t0, 1)
    return rep


def cached_render(job_path: Path) -> dict | None:
    """Réutilise un rendu existant si le job (décor, plans, durées, événements) est identique et complet."""
    import hashlib
    job = json.loads(job_path.read_text(encoding="utf-8"))
    out_dir = Path(job["out_dir"])
    key = hashlib.sha1(json.dumps({k: job[k] for k in ("profile", "mood", "set", "shots", "events")},
                                  sort_keys=True).encode()).hexdigest()
    stamp, rep = out_dir / "job.key", out_dir / "render_report.json"
    frames = list((out_dir / "frames").glob("f_*.png"))
    if stamp.exists() and rep.exists() and stamp.read_text() == key:
        r = json.loads(rep.read_text(encoding="utf-8"))
        if len(frames) >= r.get("rendus", r["frames"]):
            r["cached"] = True
            r["wall_s"] = 0
            return r
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp.write_text(key)
    return None


def job_key(job: dict) -> str:
    return hashlib.sha1(json.dumps({k: job[k] for k in ("profile", "mood", "set", "shots", "events")},
                                   sort_keys=True).encode()).hexdigest()


def _pas(job: dict) -> int:
    q = job.get("quality") if job.get("quality") in ("fast",) else job.get("profile")
    return 2 if q == "fast" else 1


def bornes_morceaux(job: dict, n: int) -> list:
    """Découpe du rendu en n morceaux d'images consécutives [début, fin] (alignés sur le pas de rendu)."""
    total = sum(max(1, int(round(s["dur"] * 30))) for s in job["shots"])
    step = _pas(job)
    n = max(1, min(n, total // max(step * 8, 1) or 1))
    out, a = [], 1
    for k in range(n):
        b = total if k == n - 1 else 1 + step * round((total * (k + 1) / n - 1) / step) - 1
        out.append([a, max(a, b)])
        a = b + 1
    return out


def rendre_morceau(job_path: Path, k: int, n: int, dest: Path, log=print) -> dict:
    """Rend le morceau k sur n sur cette machine, puis le range dans dest/ : une vidéo quasi sans perte (c<k>.mkv)
    + la liste des numéros d'images (c<k>.json) ; le morceau 0 rend aussi les images fixes (couverture).
    Les morceaux sont entrelacés (le morceau k rend une image sur n, décalée de k) : chaque machine reçoit autant
    de plans larges chargés que de gros plans légers, et elles finissent ensemble (en tranches consécutives,
    les temps allaient du simple au double)."""
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    n = len(bornes_morceaux(job, n))
    step = _pas(job)
    a, b = 1 + k * step, bornes_morceaux(job, n)[-1][1]
    base = Path(job["out_dir"])
    job.update(frame_range=[a, b], frame_step=n * step, out_dir=str(base.with_name(base.name + f"_c{k}")))
    if k:
        job["stills"] = []
    jp = Path(job_path).with_name(f"job_c{k}.json")
    jp.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    rep = render(jp, Path(job_path).with_name(f"blender_c{k}.log"))
    fdir = Path(job["out_dir"]) / "frames"
    names = sorted(p.name for p in fdir.glob("f_*.png")
                   if a <= int(p.stem[2:]) <= b and (int(p.stem[2:]) - a) % (n * step) == 0)
    dest.mkdir(parents=True, exist_ok=True)
    seq = fdir.parent / "seq"
    shutil.rmtree(seq, ignore_errors=True)
    seq.mkdir()
    for i, nm in enumerate(names):
        os.symlink(fdir / nm, seq / f"s_{i:05d}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", str(seq / "s_%05d.png"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv444p",
                    str(dest / f"c{k}.mkv")], check=True)
    rep.update(morceau=k, morceaux=n, bornes=[a, b], noms=names, wall_s=round(time.time() - t0, 1))
    (dest / f"c{k}.json").write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
    if k == 0:
        for st in Path(job["out_dir"]).glob("*.png"):
            shutil.copy(st, dest / st.name)
    log(f"[rendu] morceau {k + 1}/{n} : images {a}-{b} une sur {n * step} ({len(names)} rendues) en {rep['wall_s']} s")
    return rep


def assembler_morceaux(job_path: Path, src: Path, log=print) -> dict:
    """Rassemble les morceaux rendus sur plusieurs machines : images remises à leur numéro, images fixes,
    rapport de rendu et tampon du cache (le montage reprend comme si le rendu venait d'être fait ici)."""
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    out_dir = Path(job["out_dir"])
    fdir = out_dir / "frames"
    shutil.rmtree(fdir, ignore_errors=True)
    fdir.mkdir(parents=True)
    reps = sorted((json.loads(p.read_text(encoding="utf-8")) for p in src.glob("c*.json")), key=lambda r: r["morceau"])
    if not reps or len(reps) != reps[0]["morceaux"]:
        raise RuntimeError(f"morceaux de rendu manquants : {len(reps)} reçu(s)")
    for r in reps:
        k = r["morceau"]
        tmp = src / f"dec{k}"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src / f"c{k}.mkv"), "-pix_fmt", "rgb24",
                        "-start_number", "0", str(tmp / "s_%05d.png")], check=True)
        got = sorted(tmp.glob("s_*.png"))
        if len(got) < len(r["noms"]):
            raise RuntimeError(f"morceau {k} incomplet : {len(got)}/{len(r['noms'])} images")
        for g, nm in zip(got, r["noms"]):
            g.replace(fdir / nm)
        shutil.rmtree(tmp, ignore_errors=True)
    for st in src.glob("*.png"):
        shutil.copy(st, out_dir / st.name)
    r0 = reps[0]
    rendus = sum(len(r["noms"]) for r in reps)
    rep = {k: r0.get(k) for k in ("fps", "engine", "blender", "res", "samples", "shot_starts")}
    rep.update(frames=reps[-1]["bornes"][1], rendus=rendus, morceaux=len(reps),
               build_s=max(r.get("build_s", 0) for r in reps), render_s=max(r.get("render_s", 0) for r in reps),
               wall_s=max(r.get("wall_s", 0) for r in reps))
    (out_dir / "render_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    (out_dir / "job.key").write_text(job_key(job))
    log(f"[rendu] {len(reps)} morceaux rassemblés : {rendus} images")
    return rep


def fill_frames(frames_dir: Path) -> None:
    """Rendu « une image sur deux » : recopie l'image précédente dans les trous (numérotation continue)."""
    nums = sorted(int(p.stem[2:]) for p in frames_dir.glob("f_*.png"))
    if not nums:
        return
    have = set(nums)
    for n in range(nums[0], nums[-1] + 2):
        if n not in have and (n - 1) in have or (n not in have and n - 1 >= nums[0]):
            src = frames_dir / f"f_{n - 1:04d}.png"
            dst = frames_dir / f"f_{n:04d}.png"
            if src.exists() and not dst.exists():
                shutil.copyfile(src, dst)
                have.add(n)


# AAC sans substitution de bruit ni stéréo d'intensité, débit large : l'encodeur natif « fast » pouvait
# faire monter la crête vraie de plusieurs dB au-dessus du mix (QA en échec : 3 fabrications perdues les 10 et 11/12).
AAC_PRUDENT = ["-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-b:a", "256k"]


def assemble(out: Path, frames_dir: Path, mp4_name: str, fps: int = 30, pre: str = "") -> Path:
    fill_frames(frames_dir)
    fonts_rel = os.path.relpath(config.FONTS, out).replace("\\", "/")
    frames_rel = os.path.relpath(frames_dir, out).replace("\\", "/")
    pre = pre + "," if pre else ""       # étalonnage + effets (lbf/vfx.py), avant les sous-titres
    vf = f"scale=1080:1920:flags=lanczos,{pre}ass=subs.ass:fontsdir={fonts_rel},format=yuv420p"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{frames_rel}/f_%04d.png",
                    "-i", "mix.wav", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                    "-profile:v", "high", "-level", "4.1", "-r", str(fps), *AAC_PRUDENT,
                    "-ar", "48000", "-shortest", "-movflags", "+faststart", mp4_name], cwd=out, check=True)
    return out / mp4_name


def _pire_crete(path: Path) -> tuple:
    """Instant (s) et valeur (dBFS) de la plus haute crête vraie, par tranches de 100 ms : dit d'où vient le pic."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "ebur128=peak=true:framelog=info", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    best = (None, -999.0)
    for m in re.finditer(r"t:\s*([\d.]+).*?FTPK:\s*(-?[\d.inf]+)\s+(-?[\d.inf]+)", p.stderr):
        try:
            v = max(float(m.group(2)), float(m.group(3)))
        except ValueError:
            continue
        if v > best[1]:
            best = (round(float(m.group(1)), 1), round(v, 1))
    return best


def fix_true_peak(mp4: Path, mix_wav: Path, log=print) -> float:
    """Crête vraie après encodage AAC trop haute : on réencode l'audio seul (jamais 3 h de rendu perdues pour ça).
    D'abord sans toucher au volume (encodeur AAC prudent, puis plafond du limiteur plus bas : la sonie reste dans
    la fenêtre de la QA), et seulement en dernier recours en baissant le volume, sans descendre sous −15,8 LUFS.
    Renvoie le gain appliqué (dB, 0 si le volume n'a pas bougé)."""
    ld = qa.loudness(mp4)
    tp = ld.get("true_peak_dbfs")
    if tp is None or tp <= -1.2:
        return 0.0
    w = qa.loudness(mix_wav)
    t, v = _pire_crete(mp4)
    log(f"[audio] crête vraie {tp} dBFS après AAC (mix.wav : {w.get('true_peak_dbfs')} dBFS, "
        f"{w.get('integrated_lufs')} LUFS) ; pire moment ≈ {t} s ({v} dBFS)")

    def encode(gain: float, plafond: float) -> dict:
        tmp = mp4.with_name(mp4.stem + "_tp.mp4")
        af = (f"volume={gain}dB,lowpass=f=17500,aresample=192000,"
              f"alimiter=limit={plafond}:attack=1:release=50:level=0,aresample=48000")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-i", str(mix_wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af, *AAC_PRUDENT, "-ar", "48000",
                        "-shortest", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(mp4)
        return qa.loudness(mp4)

    for plafond in (0.7, 0.5, 0.35):
        ld = encode(0.0, plafond)
        log(f"[audio] AAC prudent, plafond {plafond} : crête {ld.get('true_peak_dbfs')} dBFS, "
            f"{ld.get('integrated_lufs')} LUFS")
        if (ld.get("true_peak_dbfs") or 0) <= -1.2:
            return 0.0
    gain = 0.0
    for _ in range(3):
        tp, lufs = ld.get("true_peak_dbfs"), ld.get("integrated_lufs")
        if tp is None or tp <= -1.2:
            break
        marge = max(0.0, (lufs or -14.0) + 15.8)          # baisse permise sans sortir de la fenêtre de sonie
        pas = min(tp + 1.6, marge)
        if pas <= 0.05:
            log("[audio] crête encore trop haute, mais baisser le volume sortirait de la fenêtre de sonie")
            break
        gain = round(gain - pas, 2)
        ld = encode(gain, 0.35)
        log(f"[audio] volume {gain} dB : crête {ld.get('true_peak_dbfs')} dBFS, {ld.get('integrated_lufs')} LUFS")
    return gain


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def produce(ep_path: Path, profile: str = "final", log=print, etape: str = "tout") -> dict:
    """etape : « tout » (d'un bout à l'autre), « preparer » (voix, réalisation, job de rendu cadré, puis arrêt :
    le rendu se fait en morceaux sur plusieurs machines, voir rendre_morceau), « finir » (images déjà rendues et
    rassemblées par assembler_morceaux : musique, mixage, montage, QA, publication)."""
    ep = load_episode(ep_path)
    out = config.OUTPUT / "episodes" / ep["id"]
    out.mkdir(parents=True, exist_ok=True)
    report = {"episode": ep["id"], "profile": profile, "steps": {}}
    if etape == "finir":
        rp = out / f"report_{profile}.json"
        if rp.exists():
            report = json.loads(rp.read_text(encoding="utf-8"))
        ep = json.loads((out / "episode_realise.json").read_text(encoding="utf-8"))
        ep["city_name"] = CITY_NAMES.get(ep["city_id"], ep["city_id"])
        tl = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
        ed = report.get("editorial") or editorial.check(ep)
        job = out / f"job_{profile}.json"
        t = time.time()
        return _suite(ep, tl, job, out, profile, report, ed, t, log)

    t = time.time()
    ed = editorial.check(ep)
    report["editorial"] = ed
    log(f"[éditorial] {ed['decision']} ({ed['word_count']} mots)")
    if ed["decision"] == "rejected":
        report["status"] = "rejected"
        return report

    t = time.time()
    tl = audio.build_narration(ep, out)
    report["steps"]["voix_s"] = round(time.time() - t, 1)
    log(f"[voix] {tl['total']:.2f} s de timeline, {len(tl['segments'])} segments")

    if ep.get("format_v6") and config.get("REALISATION") != "false":
        try:                                # mise en scène « film » : plusieurs plans par phrase, persos qui jouent
            from . import realisation
            ep = realisation.appliquer(ep, tl, log)
            report["realisation"] = {k: ep["realisation"][k] for k in ("style", "ref", "plans", "jeu")}
        except Exception as e:              # la réalisation ne doit jamais empêcher la fabrication
            log(f"[réalisation] ignorée : {type(e).__name__} {str(e)[:200]}")

    t = time.time()
    job = build_job(ep, tl, out, profile)
    if profile == "final" and config.get("CADRAGE_AUTO") != "false":
        try:                                # plans bouchés (mur, façade, tête collée) repérés et recadrés avant le rendu
            from . import cadrage_auto
            report["cadrage"] = cadrage_auto.corriger(job, log)
        except Exception as e:              # le cadrage ne doit jamais empêcher la fabrication
            log(f"[cadrage] ignoré : {type(e).__name__} {str(e)[:200]}")
    report["steps"]["preparation_s"] = round(time.time() - t, 1)
    if etape == "preparer":
        (out / "episode_realise.json").write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
        report["status"] = "prepared"
        (out / f"report_{profile}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report
    return _suite(ep, tl, job, out, profile, report, ed, t, log)


def _suite(ep, tl, job, out, profile, report, ed, t, log) -> dict:
    rr = cached_render(job) or render(job, out / f"blender_{profile}.log")
    report["render"] = rr
    report["steps"]["rendu_s"] = round(time.time() - t, 1)
    log(f"[3D] {rr['frames']} images en {rr['wall_s']} s ({rr['engine']}, {rr['res']})")

    t = time.time()
    cuts = [s["start"] for s in tl["shots"][1:]]
    import hashlib
    seed = int(hashlib.sha1(ep["id"].encode()).hexdigest(), 16) % 10007
    segs = tl["segments"]
    punch = (segs[-2]["start"], segs[-2]["end"]) if len(segs) >= 3 else None   # la chute (avant-dernière phrase)
    real = ep.get("realisation") or {}
    # « libre » (vrai morceau de Kevin MacLeod, CC BY 4.0, crédité dans la légende), « groove » (beat synthétisé)
    # ou « film » (musique de film synthétisée)
    # format histoire : pas de morceau, une note de basse tenue + un pouls lent (son.nappe), comme les reels de référence
    fond = config.get("FOND_SONORE") or ("nappe" if ep.get("format_histoire") else "libre")
    for f in ("ambiance.wav", "foley.wav"):          # pas de reste d'un ancien montage
        (out / f).unlink(missing_ok=True)
    report.pop("musique_libre", None)                # « finir » relit le rapport de « preparer »
    piste = None
    if fond == "libre":
        try:
            from . import musique_libre
            piste = musique_libre.fond(tl, out / "music.wav", seed, punch, log)
        except Exception as e:                      # la musique ne doit jamais empêcher la fabrication
            log(f"[musique] morceau libre ignoré : {type(e).__name__} {str(e)[:200]}")
        if piste:
            report["musique"], report["musique_libre"] = f"libre:{piste['titre']}", piste
            log(f"[musique] « {piste['titre']} » de Kevin MacLeod ({piste['humeur']})"
                + (f", au lieu de « {piste['au_lieu_de']} » (absent)" if piste.get("au_lieu_de") else ""))
        else:
            log("[musique] aucun morceau de Kevin MacLeod disponible : beat synthétisé (groove) à la place")
            fond = "groove"
    if fond == "nappe":
        try:
            from . import son
            report["musique"] = son.nappe(ep, tl, out / "music.wav", seed, cuts, punch)
            log(f"[musique] nappe de basse « {report['musique']} » (aucun morceau tiers, pas de crédit)")
        except Exception as e:                      # la musique ne doit jamais empêcher la fabrication
            log(f"[musique] nappe ignorée : {type(e).__name__} {str(e)[:200]} : beat synthétisé à la place")
            fond = "groove"
    if real and config.get("SON_FILM") != "false":
        try:                                        # son de film : musique qui suit l'histoire, ambiance, bruitages
            from . import son
            if fond == "nappe":
                pass
            elif not piste and fond == "groove":      # beat continu (FOND_SONORE=groove, ou secours du morceau libre)
                report["musique"] = son.groove(ep, tl, out / "music.wav", seed, cuts, punch)
            elif not piste:
                report["musique"] = son.musique(ep, tl, out / "music.wav", real.get("musique", "epique"), seed,
                                                cuts, punch)
            son.ambiance(ep, tl, out, punch)
            son.bruitages(ep, tl, out)
            log(f"[son] musique « {report['musique']} », ambiance {ep.get('city_id')}, "
                f"{len(real.get('pas', []))} pas, {len(real.get('bruitages', []))} bruitages")
        except Exception as e:
            log(f"[son] son de film ignoré : {type(e).__name__} {str(e)[:200]}")
            for f in ("ambiance.wav", "foley.wav"):
                (out / f).unlink(missing_ok=True)
            if not piste and fond != "nappe":
                report["musique"] = audio.make_music(tl["total"], out / "music.wav", seed=seed, cuts=cuts,
                                                     punch=punch)
    elif not piste and fond != "nappe":
        report["musique"] = audio.make_music(tl["total"], out / "music.wav", seed=seed, cuts=cuts, punch=punch)
    if ep.get("format_histoire"):                   # un plan par phrase : un whoosh à chaque coupe saturait ;
        kinds = {sc.get("id"): sc.get("image") for sc in ep.get("scenes", [])}   # les faits ont déjà leur coup grave
        wc = [s["start"] for s in tl["shots"][1:] if kinds.get(s.get("id")) not in ("fait", "perso", "maire")]
        audio.make_whooshes(wc[::2], tl["total"], out / "whoosh.wav")
    else:
        audio.make_whooshes(cuts, tl["total"], out / "whoosh.wav")
    if not ep.get("format_histoire"):               # histoire : pas de « boum » sans rien à l'écran ; un objet qui
        audio.hook_hit(out / "whoosh.wav", at=0.4 if ep.get("format_v6") else 0.0)   # tombe a son bruit (son.bruitages)
    if config.get("MEME_SFX") != "false":
        qc = [tuple(c) for c in tl.get("quote_cues", [])]
        report["sfx"] = [c for c in audio.meme_cues(ep, tl) if c[1] not in {q[1] for q in qc}] + qc
        if ep.get("mot_gag"):                       # format v6 : bruitage du mot-gag à chaque occurrence
            report["sfx"] += audio.gag_cues(ep, tl)
            report["sfx"] += audio.boom_cues(ep, tl)
        audio.add_sfx(out / "whoosh.wav", report["sfx"])
    report["loudnorm_pass1"] = audio.mix(out, tl["total"], fond="libre" if piste else "nappe" if fond == "nappe"
                                         else "groove" if str(report.get("musique", "")).startswith("groove") else "film")
    if ep.get("caption_style", "words") == "words":
        subs = captions_v2.build(ep, tl, out / "subs.ass")
    else:
        subs = subtitles.build_ass(ep, tl, out / "subs.ass")
    frames = Path(json.loads(job.read_text(encoding="utf-8"))["out_dir"]) / "frames"
    name = f"{ep['id']}{'' if profile == 'final' else '_' + profile}.mp4"
    pre = ""
    if config.get("VFX") != "false":
        try:
            from . import vfx
            pre = vfx.chain(ep, tl)
        except Exception as e:
            log(f"[vfx] ignorés : {type(e).__name__} {e}")
    try:
        mp4 = assemble(out, frames, name, pre=pre)
    except subprocess.CalledProcessError:
        if not pre:
            raise
        log("[vfx] montage avec effets impossible : montage simple")
        mp4 = assemble(out, frames, name)
    report["steps"]["montage_s"] = round(time.time() - t, 1)
    log(f"[montage] {mp4.name}")

    gain = fix_true_peak(mp4, out / "mix.wav", log)
    if gain:
        report["correction_crete_db"] = gain
    res = (1080, 1920) if profile != "preview" else (540, 960)
    q = qa.run(mp4, tl, subs, res)
    report["qa"] = q
    log(f"[QA] {'OK' if q['passed'] else 'ÉCHEC'} — " + ", ".join(c["check"] for c in q["checks"] if not c["ok"]))

    if profile == "final":
        rdir = Path(json.loads(job.read_text(encoding="utf-8"))["out_dir"])
        still = rdir / f"{ep.get('cover_still', 'still_cover')}.png"
        pub = out / "publication"
        pub.mkdir(exist_ok=True)
        sg = ep.get("saga") or {}
        cover.make_cover(still, ep["title_cover"], (sg["titre"] if sg.get("sur") else f"{ep['city_name']} · " + (
            f"partie {ep['partie']}" if ep.get("partie") else f"ép. {ep['episode_number']}")),
                         pub / "cover.jpg", variant=ep.get("cover_variant", 0), partie=f"{sg['partie']}/{sg['sur']}" if sg.get("sur") else "")
        pub_mp4, co_s = mp4, 0.0
        # format court : l'intro est le titre « SI X ÉTAIT MAIRE » sur la 1re image, pas un extrait de la fin
        if config.get("COLD_OPEN") != "false" and not ep.get("format_court") and not ep.get("format_histoire"):   # ouverture sur l'explosion
            try:
                from . import coldopen
                co = coldopen.build(ep, tl, out, frames, mp4)
                if co and co.exists():
                    pub_mp4, co_s = co, coldopen.DUREE
                    report["cold_open"] = {"from_s": round(coldopen.moment(ep, tl), 2), "dur_s": co_s}
            except Exception as e:
                log(f"[cold open] ignoré : {type(e).__name__} {e}")
        variantes = []
        if co_s and config.get("TEST_OUVERTURES") != "false":    # 2 autres ouvertures → trial reels (story loop)
            for i, t in enumerate((ep.get("ouvertures") or [])[1:3], 2):
                try:
                    v = coldopen.build(ep, tl, out, frames, mp4, teaser=t, suffix=f"_o{i}")
                    if v and v.exists():
                        shutil.copy(v, pub / f"video_o{i}.mp4")
                        variantes.append({"fichier": f"video_o{i}.mp4", "ouverture": t, "rang": i})
                except Exception as e:
                    log(f"[ouverture {i}] ignorée : {type(e).__name__} {e}")
        shutil.copy(pub_mp4, pub / "video.mp4")
        from . import seo
        cap = seo.crediter(ep["caption"], piste)     # crédit du morceau de Kevin MacLeod (CC BY 4.0), avant les #
        if tl.get("voice", {}).get("engine") == "elevenlabs" and "elevenlabs" not in cap.lower():
            cap = cap.rstrip() + "\n\n" + tl["voice"]["attribution"]   # mention exigée par l'offre gratuite
        (pub / "caption.txt").write_text(cap, encoding="utf-8")
        if ep.get("seo"):
            (pub / "seo.json").write_text(json.dumps(seo.avec_credit(ep["seo"], piste), ensure_ascii=False, indent=2),
                                          encoding="utf-8")
        voice = tl["voice"]
        credits = ("Crédits et licences\n"
                   f"- {voice['attribution']}\n"
                   + ({"azure": "- Synthèse vocale : Azure AI Speech (voix neuronale standard).\n",
                       "elevenlabs": "- Synthèse vocale : ElevenLabs.\n",
                       "chatterbox": "- Synthèse vocale : Chatterbox Multilingual (Resemble AI, licence MIT).\n",
                       "gemini": "- Synthèse vocale : Google Gemini TTS.\n",
                       "qwen3-tts": "- Synthèse vocale : Qwen3-TTS (Alibaba, Apache-2.0), moteur de Voicebox (MIT).\n"}.get(voice.get("engine"),
                                                                            "- Moteur de synthèse : Piper (piper1-gpl, GPL-3.0).\n")) +
                   (f"- {piste['attribution']}.\n- Ambiances et bruitages : créations originales synthétisées par "
                    "le projet (lbf/son.py, lbf/audio.py).\n" if piste else
                    "- Musique, ambiances et bruitages : créations originales synthétisées par le projet (lbf/audio.py, lbf/son.py).\n") +
                   "- Fontes : Archivo Black et Anton, SIL Open Font License 1.1.\n"
                   "- Décors, personnages et mascotte : modélisés par le projet dans Blender (GPL pour le logiciel ; "
                   "les rendus appartiennent au créateur).\n")
        (pub / "CREDITS.txt").write_text(credits, encoding="utf-8")
        manifest = {"episode_id": ep["id"], "status": "qa_passed" if q["passed"] and ed["decision"] == "pass"
                    else ("needs_review" if q["passed"] else "failed"),
                    "published": False, "video_sha256": sha256(pub / "video.mp4"),
                    "duration_s": round(q["duration"] + co_s, 2), "size_mb": q["size_mb"], "cover": "cover.jpg",
                    "caption_file": "caption.txt", "disclosure": ep.get("disclosure", ""),
                    "platform_flags": {"ai_label": False, "paid_partnership": False},
                    "youtube_shorts_compatible": q["duration"] + co_s <= 180,
                    "ouvertures": (ep.get("ouvertures") or [])[:3], "variantes": variantes,
                    "musique": report.get("musique"), "musique_libre": piste,
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        (pub / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        report["status"] = manifest["status"]
    else:
        report["status"] = "preview_done"
    (out / f"report_{profile}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    prof = sys.argv[2] if len(sys.argv) > 2 else "final"
    r = produce(Path(sys.argv[1]), prof)
    print(json.dumps({k: r[k] for k in ("status", "steps")}, ensure_ascii=False))
