"""Réécoute de la voix AVANT le rendu : Whisper retranscrit chaque phrase, on compare les SONS à ceux du texte écrit,
et une phrase mal dite est réenregistrée (deux autres prises), la meilleure est gardée.

Pourquoi (23/12) : la voix Qwen est tirée au hasard. « treize heures » s'entendait « réserve », puis « trésor » au
remake suivant ; refaire tout le film (1 h 30) pour une phrase ne garantissait rien.
Les homophones (maire/mère, l'avis/la vie, accourt/a cours) et les chiffres (13/treize) ne comptent pas comme des fautes.
Sans Whisper, ou à la moindre erreur, la voix d'origine est gardée telle quelle : ce contrôle ne bloque jamais."""
from __future__ import annotations

import difflib
import re
import unicodedata

SEUIL = 2           # écart de sons à partir duquel une phrase est réenregistrée
PRISES = 2          # autres prises par phrase suspecte
MAX_PHRASES = 5     # au plus, les pires d'abord (environ 50 s de calcul par prise)


def _entier(n: int) -> str:
    from .tts_elevenlabs import en_lettres
    if n < 1000:
        return en_lettres(n)
    for base, nom in ((10 ** 9, "milliard"), (10 ** 6, "million"), (1000, "mille")):
        if n >= base:
            q, r = divmod(n, base)
            if q >= 1000:
                return str(n)
            tete = nom if (q == 1 and base == 1000) else f"{en_lettres(q)} {nom}"
            return tete + (f" {_entier(r)}" if r else "")
    return str(n)


def _developper(t: str) -> str:
    """Chiffres et abréviations écrits comme ils se disent."""
    from .tts_elevenlabs import clean
    t = re.sub(r"sous-titres? réalisés?.*$|sous-titrage.*$", "", t, flags=re.I | re.S)   # signature inventée par Whisper
    t = re.sub(r"(\d), (\d{1,2} ?%)", r"\1,\2", t)
    t = clean(t).lower()
    t = re.sub(r"(?<=\d)[ \u202f\u00a0.](?=\d{3}\b)", "", t)
    t = re.sub(r"\b(\d{1,2}) ?h ?(\d{2})\b", r"\1 heures \2", t)
    t = re.sub(r"\b(\d{1,2}) ?h\b", r"\1 heures", t)
    for a, b in ((r"\bmme\b", "madame"), (r"\bmlle\b", "mademoiselle"), (r"\bm\.", "monsieur"), ("%", " pour cent"),
                 ("€", " euros"), (r"\bn°", "numéro "), (r"\bkm\b", "kilomètres"), (r"\b1er\b", "premier"), (r"\b1[èe]re\b", "première"),
                 (r"(\d)[èe](?:me)?\b", r"\1 ième"), ("&", " et ")):
        t = re.sub(a, b, t)
    return re.sub(r"\d+", lambda m: f" {_entier(int(m.group()))} ", t)


_VOY = "aeiouè9U123"


def _son(m: str) -> str:
    """Un mot → une clé de prononciation grossière (suffisante pour que les homophones tombent ensemble)."""
    fixes = {"est": "è", "et": "è", "es": "è", "ai": "è", "les": "lè", "des": "dè", "ces": "sè", "ses": "sè", "mes": "mè",
             "tes": "tè", "c": "s", "s": "s", "d": "d", "l": "l", "n": "n", "m": "m", "t": "t", "j": "j", "qu": "k", "y": "i",
             "femme": "fam", "femmes": "fam", "monsieur": "mesieu", "messieurs": "mèsieu", "six": "sis", "dix": "dis",
             "sept": "sèt", "huit": "uit", "vingt": "v1", "cent": "s2", "cents": "s2", "temps": "t2", "a": "a", "as": "a",
             "ont": "3", "eu": "u", "eut": "u", "eux": "eu", "plus": "plu", "tous": "tU", "pays": "pèi"}
    if m in fixes:
        return fixes[m]
    w = m
    for a, b in (("œ", "e"), ("ç", "s"), ("à", "a"), ("â", "a"), ("î", "i"), ("ï", "i"), ("ô", "o"), ("ù", "u"), ("û", "u"),
                 ("ü", "u"), ("é", "è"), ("ê", "è"), ("ë", "è")):
        w = w.replace(a, b)
    w = "".join(c for c in unicodedata.normalize("NFKC", w) if c.isalpha())
    w = re.sub(r"(er|ez)$", "è", w) if len(w) > 3 else re.sub(r"ez$", "è", w)
    w = re.sub(r"(?<=.)(?:e|es)$", "", w) if len(w) > 2 else w
    if len(w) > 2 and not m.endswith(("e", "es")):
        w = re.sub(r"[tdxpsz]+$", "", w)              # consonnes finales muettes
    for a, b in ((r"ph", "f"), (r"ch", "C"), (r"h", ""), (r"eaux?|aux?", "o"), (r"oeu|eu", "9"), (r"oi", "wa"), (r"ou", "U"),
                 (r"(?:ain|ein|aim|in|im|yn|ym|un|um)(?![aeiouyè9U])(?![nm])", "1"),
                 (r"(?:an|am|en|em)(?![aeiouyè9U])(?![nm])", "2"), (r"(?:on|om)(?![aeiouyè9U])(?![nm])", "3"),
                 (r"ai|ei|ay|ey", "è"), (r"qu|q", "k"), (r"c(?=[eiyè])", "s"), (r"c", "k"), (r"ge(?=[ao3U])", "j"),
                 (r"g(?=[eiyè])", "j"), (r"gu(?=[eiyè])", "g"), (r"ss", "S"), (r"(?<=[aeiouyè9U123])s(?=[aeiouyè9U123])", "z"),
                 (r"S", "s"), (r"x", "ks"), (r"y", "i"), (r"w", "v"), (r"e(?=([^aeiouyè9U123])\1)", "è"),
                 (r"e(?=[rlfk]$)", "è"),                 # mer = maire, quel = quelle
                 (r"([a-zèU9])\1+", r"\1")):
        w = re.sub(a, b, w)
    return w


def cle(texte: str) -> str:
    """Les sons du texte, sans espaces : « accourt » et « a cours » donnent la même clé."""
    t = _developper(texte).replace("’", "'")
    s = "".join(_son(m) for m in re.findall(r"[a-zà-öø-ÿœ]+", t))
    return re.sub(r"(.)\1+", r"\1", s)


def ecart(ecrit: str, entendu: str) -> int:
    """Taille du plus gros groupe de sons différents (0 = rien d'anormal), 100 si un mot sensible non écrit s'entend."""
    from tools.ecouter import SENSIBLES, mots
    if {w for w in mots(entendu) if SENSIBLES.match(w)} - set(mots(ecrit)):
        return 100
    a, b = cle(ecrit), cle(entendu)
    if not b:
        return 50
    pire = groupe = 0
    for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            groupe = groupe if j - i <= 1 else 0       # un seul son juste entre deux fautes : même groupe
        else:
            x, y = a[i:j], b[k:m]
            # une voyelle changée (« heures » → « -or ») s'entend plus qu'une consonne de liaison
            voyelle = x and y and x != y and any(c in _VOY for c in x) and any(c in _VOY for c in y)
            groupe += max(len(x), len(y)) + (1 if voyelle else 0)
            pire = max(pire, groupe)
    return pire


def ecouteur():
    """Fonction wav → texte entendu, ou None si Whisper n'est pas installé."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    m = WhisperModel("small", device="cpu", compute_type="int8")

    def entendre(wav) -> str:
        segs, _ = m.transcribe(str(wav), language="fr", beam_size=5, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segs)
    return entendre


def reprendre(textes: list[str], prises: list, enregistrer, entendre) -> list[dict]:
    """textes[i] a été enregistré dans prises[i] (wav). enregistrer([(i, texte, numéro)]) → {(i, numéro): wav}.
    Remplace dans `prises` les phrases mal dites par leur meilleure autre prise ; renvoie le journal."""
    notes = [(ecart(t, e), i, e) for i, (t, e) in enumerate(zip(textes, map(entendre, prises)))]
    suspectes = sorted([n for n in notes if n[0] >= SEUIL], key=lambda n: (-n[0], n[1]))[:MAX_PHRASES]
    if not suspectes:
        print(f"[oreille] {len(textes)} phrases réécoutées, toutes bien dites", flush=True)
        return []
    nouvelles = enregistrer([(i, textes[i], k) for _, i, _ in suspectes for k in range(1, PRISES + 1)])
    journal = []
    for avant, i, entendu in suspectes:
        note, dit, choix = avant, entendu, 0
        for k in range(1, PRISES + 1):
            wav = nouvelles.get((i, k))
            if wav is None:
                continue
            e = entendre(wav)
            n = ecart(textes[i], e)
            if n < note:
                note, dit, choix = n, e, k
                prises[i] = wav
        journal.append({"phrase": i, "ecrit": textes[i], "entendu_avant": entendu, "entendu": dit, "prise": choix,
                        "ecart_avant": avant, "ecart": note})
        print(f"[oreille] phrase {i} : écrit « {textes[i]} » entendu « {entendu} » → "
              + (f"prise {choix} gardée, entendu « {dit} »" if choix else "aucune autre prise n'est meilleure")
              + f" (écart {avant} → {note})" + (" RESTE À VÉRIFIER" if note >= SEUIL else ""), flush=True)
    return journal
