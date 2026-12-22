"""Écoute les vidéos finies de la réserve : Whisper retranscrit la voix, on compare au texte écrit.
Usage : python -m tools.ecouter mcv-v010,glv-v106   (fichiers <id>.mp4 et <id>.json dans le dossier « ecoute »)."""
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path


# mots qu'on ne doit jamais ENTENDRE s'ils ne sont pas écrits (22/12 : « la rame » s'entendait « l'arabe »)
SENSIBLES = re.compile(r"^(arabes?|juifs?|juives?|noirs?|noires?|blancs?|musulmans?|musulmanes?|islam\w*|chretiens?|catholiques?|"
                       r"negres?|races?|racistes?|nazis?|hitler|migrants?|immigres?|etrangers?|roms?|gitans?|chinois\w*|africains?|"
                       r"pedes?|gays?|lesbiennes?|homos?|handicap\w*|mongol\w*|viol\w*|tuer|tue|mort|morts|suicide\w*|terroris\w*|"
                       r"salope\w*|encul\w*|nique\w*|bites?|chattes?)$")


def mots(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", t.replace("'", " "))


def main() -> int:
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    for sid in sys.argv[1].split(","):
        d = json.loads(Path(f"ecoute/{sid}.json").read_text(encoding="utf-8"))
        segs, _ = m.transcribe(f"ecoute/{sid}.mp4", language="fr", beam_size=5, condition_on_previous_text=False)
        segs = list(segs)
        ecrit, dit = mots(" ".join(d["narration"])), mots(" ".join(s.text for s in segs))
        sm = difflib.SequenceMatcher(None, ecrit, dit, autojunk=False)
        print(f"\n=== {sid} : {100 * sm.ratio():.0f} % de mots identiques, parole de {segs[0].start:.1f} à {segs[-1].end:.1f} s")
        alerte = sorted({w for w in dit if SENSIBLES.match(w)} - set(ecrit))
        if alerte:
            print(f"  !!! ALERTE {sid} : on entend {', '.join(alerte)} sans que ce soit écrit → ne pas publier, changer la phrase")
        for op, a, b, c, e in sm.get_opcodes():
            if op != "equal":
                print(f"  écrit « {' '.join(ecrit[a:b])} » → entendu « {' '.join(dit[c:e])} »")
        for s in segs:
            print(f"  {s.start:5.1f} {s.text.strip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
