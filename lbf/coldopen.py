"""Ouverture « flash-forward » (format v6) : la vidéo publiée commence par 1,6 s du moment le plus fou de l'épisode
(l'explosion), avec une phrase-teaser, puis l'histoire démarre normalement. Pourquoi : toutes les vidéos s'ouvraient
sur le même gros plan du héros devant le panneau ; qui en avait vu une croyait revoir la même et swipait. Montrer la
récompense d'abord (principe Ootto : il se passe un truc énorme avant 3 s) donne une image 0 différente à chaque
vidéo et une raison de rester jusqu'au bout. Tout se fait au montage, sans re-rendu 3D."""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import config

DUREE = 1.6
TEASERS = ["COMMENT ON EN EST ARRIVÉ LÀ ?", "TOUT ÇA À CAUSE D'UNE PHRASE", "ET ÇA A COMMENCÉ PAR UNE LOI",
           "ATTENDS DE VOIR POURQUOI", "IL A DIT UNE PHRASE. VOILÀ."]


def moment(ep: dict, tl: dict) -> float | None:
    """Instant de l'explosion dans la vidéo (même calcul que les chocs de lbf/vfx.py)."""
    starts = {sh["id"]: (sh["start"], sh["dur"]) for sh in tl.get("shots", [])}
    ex = next((e for e in ep.get("events", []) if e.get("type") == "explosion" and e.get("shot") in starts), None)
    if not ex:
        return None
    s0, d = starts[ex["shot"]]
    return s0 + ex.get("at", 0.3) * d + 0.2


def build(ep: dict, tl: dict, out: Path, frames_dir: Path, main_mp4: Path, fps: int = 30, teaser: str | None = None,
          suffix: str = "_co") -> Path | None:
    """Ouverture de 1,6 s sur l'explosion + texte d'ouverture. teaser/suffix : variantes testées en trial reels."""
    if not ep.get("format_v6"):
        return None
    tc = moment(ep, tl)
    if tc is None:
        return None
    from .vfx import GRADE
    t0 = max(0.0, tc - 0.5)
    f0 = int(round(t0 * fps)) + 1                      # images numérotées à partir de 1
    if not (frames_dir / f"f_{f0:04d}.png").exists():
        return None
    teaser = (teaser or (ep.get("ouvertures") or [None])[0] or TEASERS[sum(map(ord, ep["id"])) % len(TEASERS)]).upper()
    tfile = f"teaser{suffix}.txt"
    (out / tfile).write_text(teaser, encoding="utf-8")
    font = config.FONTS / "Anton-Regular.ttf"
    # secousse + coup de zoom au boum, flash blanc, teaser en haut (zone sûre de Reels)
    a, b = 0.5, 0.95
    dec = f"between(in_time,{a},{b})*({b}-in_time)/0.45"
    vf = (f"scale=1080:1920:flags=lanczos,{GRADE},"
          f"zoompan=z='1.06+0.08*{dec}':x='iw/2-(iw/zoom/2)+16*sin(in_time*97)*{dec}'"
          f":y='ih/2-(ih/zoom/2)+12*cos(in_time*83)*{dec}':d=1:s=1080x1920:fps={fps},"
          f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.6:t=fill:enable='between(t,{a},{a + 0.07})',"
          f"drawtext=fontfile='{font}':textfile={tfile}:fontcolor=white:fontsize=82:borderw=9:bordercolor=black"
          f":x=(w-text_w)/2:y=300,format=yuv420p")
    af = (f"afade=t=out:st={DUREE - 0.3}:d=0.3,aresample=192000,"
          "alimiter=limit=0.7:attack=1:release=60:level=0,aresample=48000")
    cold = out / f"coldopen{suffix}.mp4"
    frames_rel = frames_dir.resolve()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", str(f0),
                    "-i", f"{frames_rel}/f_%04d.png", "-ss", f"{t0:.3f}", "-t", str(DUREE), "-i", "whoosh.wav",
                    "-frames:v", str(int(DUREE * fps)), "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    str(cold.name)], cwd=out, check=True)
    final = main_mp4.with_name(main_mp4.stem + f"{suffix}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", cold.name, "-i", main_mp4.name, "-filter_complex",
                    "[0:v]setsar=1[v0];[1:v]setsar=1[v1];[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
                    "[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", final.name], cwd=out, check=True)
    return final
