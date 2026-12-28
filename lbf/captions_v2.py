"""Sous-titres v2 (codes des Reels qui marchent) : un mot à la fois, jaune à contour noir, sous le centre (y=1340) ;
étiquettes rouges inclinées, bulles de dialogue, carte de fin « ABONNE-TOI », teaser « Partie 2 »."""
from __future__ import annotations

import re
from pathlib import Path

from .subtitles import FONT_NAME, H, W, _fmt, text_width

SHORT = {"le", "la", "les", "l'", "un", "une", "de", "du", "des", "d'", "à", "au", "aux", "et", "en", "ne", "n'",
         "se", "ce", "ça", "on", "il", "y", "a", "je", "tu", "j'", "qu'", "c'", "s'", "t'", "m'", "est", "pas", "sa",
         "son", "ses", "ton", "ta", "tes", "mon", "ma", "mes", "lui", "qui", "que", "ou", "où"}
YEL = "&H0000E6FF&"
RED = "&H003C23EF&"
GREEN = "&H0044E05A&"      # mot-gag du format v6 (répété toute la vidéo, avec son bruitage)


def _plain(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def gag_times(ep: dict, timeline: dict) -> list[float]:
    """Instants où le mot-gag est prononcé (position dans la phrase, au prorata des caractères)."""
    import re
    gag = _plain(ep.get("mot_gag") or "").strip(" «»\"'")
    if not gag:
        return []
    segs = {s["id"]: s for s in ep["narration_segments"]}
    out = []
    for seg in timeline["segments"]:
        txt = _plain(segs[seg["id"]]["text"].replace("«", " ").replace("»", " "))
        txt = re.sub(r"\s+", " ", txt)
        for m in re.finditer(re.escape(gag), txt):
            out.append(round(seg["start"] + (seg["end"] - seg["start"]) * m.start() / max(1, len(txt)), 3))
    return out
ONOMATO = [(r"explos", "BOUM !"), (r"\bpouf\b", "POUF !"), (r"\bcram", "ÇA CRAME !"), (r"\bvir[ée]", "VIRÉ !"),
           (r"\bpète|\bpéter", "PAF !"), (r"\bcrash|\bécras", "CRASH !")]


def bursts(ep: dict, timeline: dict, limit: int = 5) -> list[tuple[float, str]]:
    """Onomatopées au moment où le mot est dit (au plus 5, jamais deux à moins de 2 s)."""
    import re
    segs = {s["id"]: s for s in ep["narration_segments"]}
    out, last = [], -9.0
    for seg in timeline["segments"]:
        txt = _plain(segs[seg["id"]]["text"])
        for pat, word in ONOMATO:
            m = re.search(pat, txt)
            if m:
                t = round(seg["start"] + (seg["end"] - seg["start"]) * m.start() / max(1, len(txt)), 3)
                if t - last >= 2.0 and len(out) < limit:
                    out.append((t, word))
                    last = t
                break
    return out


WORD_Y = 1430  # centre vertical des mots, sous les textes des objets et panneaux (1920 px de haut ; boutons et légende Instagram sous ~1500)


def word_cards(text: str) -> list[str]:
    """Mots affichés un par un ; les petits mots sont collés au suivant pour éviter le clignotement."""
    import re
    text = re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3}\b)", "\u00a0", text)   # « 450 000 » reste un seul carton
    raw = [w.replace("\u00a0", " ") for w in
           text.replace("«", "").replace("»", "").replace("“", "").replace("”", "").split(" ") if w.strip()]
    cards, buf = [], ""
    for w in raw:
        if not w.strip(",.:;!?…—-–") and (cards or buf):   # ponctuation isolée (« télé : ») : collée au mot d'avant
            if buf:
                buf += " " + w
            else:
                cards[-1] += " " + w
            continue
        cur = (buf + " " + w).strip() if buf else w
        bare = w.lower().strip(",.:;!?…")
        if bare.isdigit() and len(bare) <= 2 and cards and not buf and cards[-1][:1].isupper() \
                and not cards[-1].endswith((".", ",", ":", "?", "!")):     # « France 2 », « Partie 3 » : un seul carton
            cards[-1] += " " + w
            continue
        if (bare in SHORT or len(bare) <= 2) and len(cur) < 14 and not w.endswith((".", "?", "!", ":", ",")):
            buf = cur
            continue
        cards.append(cur)
        buf = ""
    if buf:
        cards.append(buf)
    return cards


def phrase_cards(text: str, max_chars: int = 20) -> list[str]:
    """Format court : groupes de 2 à 4 mots (≤ 20 signes), coupés aux ponctuations, équilibrés, jamais finis par
    un petit mot (« la », « de »…). Un mot à la fois sur une voix rapide rendait l'histoire impossible à suivre
    (retour du propriétaire, 11/12)."""
    text = re.sub(r"(?<=\d)\s+(?=\d{3}(?!\d)|%|€|millions?\b|milliards?\b|euros?\b)", "\u0001", text)   # « 3 631 milliards » : un bloc
    raw = [w for w in text.replace("«", "").replace("»", "").replace("“", "").replace("”", "").split()]
    clauses, cur = [], []
    for w in raw:
        if not w.strip(",.:;!?…—-–") and cur:      # ponctuation isolée (« euros : ») collée au mot d'avant
            cur[-1] += w if w[0] in ".,…" else " " + w      # « campagne ». → « campagne. »
        else:
            cur.append(w)
        if cur and cur[-1].endswith((".", "?", "!", "…", ":", ",", ";")):
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    def court(w):
        return w.lower().strip(",.:;!?…") in SHORT

    cards = []
    for cl in clauses:
        parts, acc = [], []
        for w in cl:
            if acc and len(" ".join(acc + [w])) > max_chars:
                keep = list(acc)
                move = []
                while len(keep) > 1 and court(keep[-1]):        # « la », « de »… partent avec le mot suivant
                    move.insert(0, keep.pop())
                parts.append(keep)
                acc = move + [w]
            else:
                acc.append(w)
        if acc:
            parts.append(acc)
        if len(parts) > 1 and len(parts[-1]) == 1 and len(parts[-2]) >= 3:   # jamais un mot orphelin
            parts[-1].insert(0, parts[-2].pop())
            while len(parts[-2]) > 1 and court(parts[-2][-1]) and len(" ".join(parts[-1])) < max_chars - 4:
                parts[-1].insert(0, parts[-2].pop())
        for x in parts:
            t = " ".join(x)
            if cards and len(t) <= 7 and len(cards[-1]) + 1 + len(t) <= max_chars + 4 \
                    and not cards[-1].endswith((".", "?", "!", "…")):
                cards[-1] += " " + t                            # « maire, » ou « Eats. » seuls : collés
            else:
                cards.append(t)
    return [c.replace("\u0001", " ") for c in cards]


def _weight(card: str) -> float:
    w = len(card.replace(" ", "")) + 2
    if card.endswith((".", "?", "!", "…")):
        w += 5
    elif card.endswith((",", ":", ";")):
        w += 3
    return w


def _shot_time(timeline, shot, at):
    sh = next(x for x in timeline["shots"] if x["id"] == shot)
    return sh["start"] + at * sh["dur"]


_GROS = [(re.compile(r"\b(p)u(tain)", re.I), r"\1*\2"), (re.compile(r"\b(m)e(rd)", re.I), r"\1*\2"),
         (re.compile(r"\b(ch)i(er|ott|e\b)", re.I), r"\1*\2"), (re.compile(r"\b(c)o(nn)", re.I), r"\1*\2"),
         (re.compile(r"\b(c)o(ns?\b)", re.I), r"\1*\2")]


def masque(txt: str) -> str:
    """Gros mots : dits en clair par la voix, une lettre masquée à l'écran (« P*TAIN ») pour ne pas brider la portée."""
    txt = re.sub(r"\b(conn(?:aître|ais|aît|u|ect|aiss)\w*)", lambda m: m.group(0).replace("o", "\u0001", 1), txt, flags=re.I)
    for rx, r_ in _GROS:
        txt = rx.sub(r_, txt)
    return txt.replace("\u0001", "o")


def build(ep: dict, timeline: dict, out_path: Path) -> dict:
    segs = {s["id"]: s for s in ep["narration_segments"]}
    ev, stats = [], []
    for seg in timeline["segments"]:
        s = segs[seg["id"]]
        cards = phrase_cards(s["text"]) if ep.get("format_court") or ep.get("format_histoire") else word_cards(s["text"])
        t, dur = seg["start"], seg["end"] - seg["start"]
        while len(cards) > 1:            # voix rapide : chaque carton reste au moins 0,2 s (lisible, sans clignoter)
            tot = sum(_weight(c) for c in cards) or 1
            short = [i for i, c in enumerate(cards) if dur * _weight(c) / tot < 0.2]
            if not short:
                break
            i = short[0]
            j = i + 1 if i + 1 < len(cards) else i - 1
            a, b = min(i, j), max(i, j)
            cards[a:b + 1] = [cards[a] + " " + cards[b]]
        tot = sum(_weight(c) for c in cards) or 1
        acc = [a.lower() for a in s.get("accent_words", []) if a]
        gag_words = set(_plain(ep.get("mot_gag") or "").replace("«", "").replace("»", "").split())
        for c in cards:
            d = dur * _weight(c) / tot
            txt = masque(c).upper().rstrip(",;")
            col = "{\\c" + RED + "}" if any(a in c.lower() for a in acc) else ""
            if gag_words and set(_plain(c).strip(",.:;!?…").split()) & gag_words:
                col = "{\\c" + GREEN + "}"
            k = min(100, int(100 * 940 / max(1, text_width(txt) * 92 / 60)))  # rétrécit un mot trop large
            # plus bas que le centre (le gag reste visible), au-dessus de la zone des boutons Instagram
            pop = "{\\an5\\pos(540,%d)\\fscx%d\\fscy%d\\t(0,90,\\fscx%d\\fscy%d)}" % (
                WORD_Y, k * 118 // 100, k * 118 // 100, k, k)
            ev.append((0, "Word", t, t + d, pop + col + txt))
            stats.append({"text": txt, "lines": 1, "max_px": int(text_width(txt) * 92 / 60 * k / 100),
                          "cps": round(len(txt) / max(d, .01), 1), "dur": round(d, 2)})
            t += d
    for st in ep.get("stickers", []):
        a = _shot_time(timeline, st["shot"], st.get("at", 0.2))
        b = _shot_time(timeline, st.get("until_shot", st["shot"]), st.get("until", 1.0))
        x, y, r = st.get("x", 540), st.get("y", 640), st.get("rot", -8)
        pos = (f"\\an5\\pos({x},{y})\\frz{r}\\fscx40\\fscy40\\t(0,120,\\fscx112\\fscy112)"
               f"\\t(120,200,\\fscx100\\fscy100)")
        ev.append((2, "StampOut", a, b, "{" + pos + "}" + st["text"].upper()))
        ev.append((3, "StampIn", a, b, "{" + pos + "}" + st["text"].upper()))
    libre = (ep.get("hook_overlay") or {}).get("until", 0.0) + 0.05 if ep.get("format_histoire") else 0.0
    for bu in ep.get("bubbles", []):
        a = _shot_time(timeline, bu["shot"], bu.get("at", 0.1))
        b = _shot_time(timeline, bu.get("until_shot", bu["shot"]), bu.get("until", 1.0))
        a = max(a, libre) if b - max(a, libre) > 0.6 else a       # la bulle attend que le titre du début soit parti
        x, y = bu.get("x", 540), bu.get("y", 520)
        tx, ty = bu.get("tail", [x - 40, y + 95])
        ev.append((4, "Draw", a, b, "{\\an7\\pos(0,0)\\p1\\c&HFFFFFF&\\fad(80,0)}m %d %d l %d %d %d %d" %
                   (tx - 26, y + 30, tx + 30, y + 30, tx - 12, ty)))
        words, lines_b = re.sub(r"\s+([»?!:;])|(«)\s+", lambda m: "\u00a0" + m[1] if m[1] else m[2] + "\u00a0",
                                 masque(bu["text"])).upper().split(" "), [""]     # « … ? » jamais seul en début de ligne
        for w_ in words:                       # bulle sur plusieurs lignes : jamais coupée au bord de l'image
            if lines_b[-1] and len(lines_b[-1]) + 1 + len(w_) > 18:
                lines_b.append(w_)
            else:
                lines_b[-1] = (lines_b[-1] + " " + w_).strip()
        ev.append((5, "Bubble", a, b, "{\\an5\\pos(%d,%d)\\fad(80,0)}%s" % (x, y, "\\N".join(lines_b[:3]))))
    for bd in ep.get("badges") or []:          # format histoire : petit bandeau de contexte en haut (« C'EST ARRIVÉ EN VRAI »)
        try:
            a = _shot_time(timeline, bd["shot"], bd.get("at", 0.0))
            b = _shot_time(timeline, bd.get("until_shot", bd["shot"]), bd.get("until", 1.0)) - 0.07     # jamais sur le plan suivant
        except StopIteration:
            continue
        txt = str(bd["text"]).upper()[:40]
        k = min(100, int(100 * 900 / max(1, text_width(txt) * 56 / 60)))
        ev.append((11, "Badge", a, b, "{\\an5\\pos(540,%d)\\fscx%d\\fscy%d\\fad(120,0)}%s" % (bd.get("y", 300), k, k, txt)))
    for t_b, txt_b in bursts(ep, timeline):    # onomatopées de BD (BOUM !, POUF !…) : rien n'est jamais figé
        ev.append((10, "Burst", t_b, t_b + 0.75,
                   "{\\an5\\pos(540,640)\\frz-9\\fscx30\\fscy30\\t(0,110,\\fscx118\\fscy118)"
                   "\\t(110,200,\\fscx100\\fscy100)\\fad(0,120)}" + txt_b))
    ec = ep.get("endcard")
    if ec:
        last = timeline["shots"][-1]
        a = last["start"] + ec.get("at", 0.25) * last["dur"]
        e = timeline["total"]
        title = ec["title"].upper()
        lines = [title]
        if len(title) > 13 and " " in title:  # deux lignes équilibrées
            ws = title.split()
            cut = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
            lines = [" ".join(ws[:cut]), " ".join(ws[cut:])]
        widest = max(text_width(l) for l in lines) * 104 / 60
        k = min(100, int(100 * 900 / max(widest, 1)))
        y_t = 1105 if ep.get("format_histoire") else 720     # histoire : sur le torse, sous le menton ; le visage reste visible
        y_sub = y_t + (60 if len(lines) == 2 else 0) + 120
        ev.append((6, "EndTitle", a, e, "{\\an5\\pos(540,%d)\\fscx%d\\fscy%d\\t(0,140,\\fscx%d\\fscy%d)"
                   "\\t(140,220,\\fscx%d\\fscy%d)}" % (y_t, k * 60 // 100, k * 60 // 100, k * 106 // 100, k * 106 // 100,
                                                      k, k) + "\\N".join(lines)))
        if ec.get("sub"):
            ev.append((6, "EndSub", a + 0.1, e, "{\\an5\\pos(540,%d)\\fad(120,0)}" % y_sub + ec["sub"]))
    ho = ep.get("hook_overlay")
    if ho and ho.get("net"):   # format histoire : grandes lettres contourées, sans cartouche (l'image reste visible)
        ws = ho["text"].upper().split()
        lignes = [" ".join(ws)]
        if len(lignes[0]) > 12 and len(ws) > 1:
            cut = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
            lignes = [" ".join(ws[:cut]), " ".join(ws[cut:])]
        kh = min(185, int(100 * 940 / max(1, max(text_width(x) for x in lignes) * 72 / 60)))
        pas_l = 72 * kh // 100 + 14
        y0 = 330 - (len(lignes) - 1) * pas_l // 2
        for i, ln in enumerate(lignes):
            col = "" if i == 0 and len(lignes) > 1 else "{\\c" + YEL + "}"
            t0 = 0.12 * i
            ev.append((7, "HookNet", t0, ho.get("until", 2.4),
                       "{\\an5\\pos(540,%d)\\fscx%d\\fscy%d\\t(0,110,\\fscx%d\\fscy%d)\\t(110,190,\\fscx%d\\fscy%d)\\fad(0,120)}"
                       % (y0 + i * pas_l, kh * 72 // 100, kh * 72 // 100, kh * 106 // 100, kh * 106 // 100, kh, kh) + col + ln))
        if ho.get("partie"):       # feuilleton : l'étiquette rouge juste sous le titre
            ev.append((11, "Badge", 0.0, ho.get("until", 2.4), "{\\an5\\pos(540,%d)\\fscx112\\fscy112\\fad(0,120)}%s"
                       % (y0 + len(lignes) * pas_l + 8, ho["partie"].upper())))
    elif ho:  # accroche choc écrite, visible dès la 1re image (le son est souvent coupé au départ)
        txt = ho["text"].upper()
        if ho.get("big") and " " in txt:       # format court : « SI DURIF / ÉTAIT MAIRE » en très gros, 2 lignes
            ws = txt.split()
            cut = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
            txt = " ".join(ws[:cut]) + "\\N" + " ".join(ws[cut:])
        elif len(txt) > 22 and " " in txt:
            ws = txt.split()
            cut = max(range(1, len(ws)), key=lambda i: -abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
            txt = " ".join(ws[:cut]) + "\\N" + " ".join(ws[cut:])
        widest = max(text_width(l) for l in txt.split("\\N")) * 64 / 60
        kh = max(100, min(230 if ho.get("big") else 150, int(100 * 900 / max(1, widest))))   # titre en GROS
        ev.append((7, "Hook", 0, ho.get("until", 2.4),
                   "{\\an5\\pos(540,380)\\fscx%d\\fscy%d\\t(0,120,\\fscx%d\\fscy%d)\\t(120,200,\\fscx%d\\fscy%d)}"
                   % (kh * 70 // 100, kh * 70 // 100, kh * 104 // 100, kh * 104 // 100, kh, kh) + txt))
        if ho.get("tag") and ho.get("big"):     # la loi : bandeau jaune à part, sous le titre
            tag = ho["tag"].upper()
            kt = min(125, int(100 * 920 / max(1, text_width(tag) * 64 / 60)))
            y_tag = 380 + 64 * kh // 100 + 40 + 64 * kt // 200 + 50
            ev.append((8, "HookTag", 0.15, ho.get("until", 2.4),
                       "{\\an5\\pos(540,%d)\\frz-2\\fscx%d\\fscy%d\\t(0,100,\\fscx%d\\fscy%d)}" % (
                           y_tag, kt * 60 // 100, kt * 60 // 100, kt, kt) + tag))
        elif ho.get("tag"):
            tag = ho["tag"].upper()
            kt = min(70, int(70 * 940 / max(1, text_width(tag) * 64 / 60)))
            ev.append((8, "Hook", 0, ho.get("until", 2.4),
                       "{\\an5\\pos(540,%d)\\frz3\\fscx%d\\fscy%d}" % (380 + (230 if "\\N" in txt else 160), kt, kt) + tag))
        if ho.get("sub"):
            y = 380 - (190 if "\\N" in txt else 130)
            ev.append((7, "PartSub", 0, ho.get("until", 2.4), "{\\an5\\pos(540,%d)}" % y + ho["sub"].upper()))
    CARTE_Y = {"nom": 300, "temps": 330, "compteur": 290, "loi": 320}
    for ca in ep.get("cartes") or []:      # format v6 : prénom + âge, « 1 SEMAINE PLUS TARD », compteurs, loi
        try:
            a = _shot_time(timeline, ca["shot"], ca.get("at", 0.0))
            b = _shot_time(timeline, ca.get("until_shot", ca["shot"]), ca.get("until", 1.0))
        except StopIteration:
            continue
        style = {"nom": "CarteNom", "temps": "CarteTemps", "compteur": "CarteCompteur", "loi": "CarteLoi"}[ca["style"]]
        txt = ca["text"].upper()
        size = {"CarteNom": 100, "CarteTemps": 64, "CarteCompteur": 84, "CarteLoi": 62}[style]
        k = min(100, int(100 * 940 / max(1, text_width(txt) * size / 60)))
        ev.append((9, style, a, b, "{\\an5\\pos(540,%d)\\fscx%d\\fscy%d\\t(0,100,\\fscx%d\\fscy%d)}%s" % (
            CARTE_Y[ca["style"]], k * 70 // 100, k * 70 // 100, k, k, txt)))
    pt = ep.get("part_teaser")
    if pt:
        a = _shot_time(timeline, pt["shot"], pt.get("at", 0.0))
        b = _shot_time(timeline, pt["shot"], pt.get("until", 1.0))
        ev.append((6, "Part", a, b, "{\\an5\\pos(540,430)}" + pt["title"].upper()))
        if pt.get("sub"):
            ev.append((6, "PartSub", a, b, "{\\an5\\pos(540,520)}" + pt["sub"].upper()))
    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Word,{FONT_NAME},92,{YEL},{YEL},&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,9,4,5,60,60,0,1",
        f"Style: StampOut,{FONT_NAME},58,{RED},{RED},{RED},&H00000000,0,0,0,0,100,100,1,0,3,20,0,5,0,0,0,1",
        f"Style: StampIn,{FONT_NAME},58,{RED},{RED},&H00F7FDFF,&H00000000,0,0,0,0,100,100,1,0,3,13,0,5,0,0,0,1",
        f"Style: Hook,{FONT_NAME},64,&H00FFFFFF,&H00FFFFFF,{RED},&H00000000,0,0,0,0,100,100,1,0,3,22,0,5,40,40,0,1",
        f"Style: HookNet,{FONT_NAME},72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,1,0,1,8,5,5,20,20,0,1",
        f"Style: HookTag,{FONT_NAME},64,&H00111111,&H00111111,{YEL},&H00000000,0,0,0,0,100,100,1,0,3,18,0,5,40,40,0,1",
        f"Style: Bubble,{FONT_NAME},66,&H00111111,&H00111111,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,3,26,0,5,0,0,0,1",
        f"Style: Draw,{FONT_NAME},20,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
        f"Style: EndTitle,{FONT_NAME},104,&H00FFFFFF,&H00FFFFFF,{RED},&H00000000,0,0,0,0,100,100,2,0,3,34,0,5,0,0,0,1",
        f"Style: EndSub,{FONT_NAME},66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,5,2,5,0,0,0,1",
        f"Style: Part,{FONT_NAME},96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,8,3,5,0,0,0,1",
        f"Style: PartSub,{FONT_NAME},54,{YEL},{YEL},&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,6,2,5,0,0,0,1",
        f"Style: CarteNom,{FONT_NAME},100,{YEL},{YEL},&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,9,4,5,0,0,0,1",
        f"Style: CarteTemps,{FONT_NAME},64,&H00FFFFFF,&H00FFFFFF,&H00111111,&H00000000,0,0,0,0,100,100,1,0,3,24,0,5,0,0,0,1",
        f"Style: CarteCompteur,{FONT_NAME},84,{GREEN},{GREEN},&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,9,4,5,0,0,0,1",
        f"Style: Burst,{FONT_NAME},132,{YEL},{YEL},{RED},&H64000000,0,0,0,0,100,100,2,0,1,12,6,5,0,0,0,1",
        f"Style: Badge,{FONT_NAME},56,&H00FFFFFF,&H00FFFFFF,&H203D26D7,&H00000000,0,0,0,0,100,100,1,0,3,16,0,5,0,0,0,1",
        f"Style: CarteLoi,{FONT_NAME},62,&H00FFFFFF,&H00FFFFFF,&H003D26D7,&H00000000,0,0,0,0,100,100,1,0,3,22,0,5,0,0,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for layer, style, a, b, txt in ev:
        head.append(f"Dialogue: {layer},{_fmt(a)},{_fmt(b)},{style},,0,0,0,,{txt}")
    out_path.write_text("\n".join(head) + "\n", encoding="utf-8-sig")
    return {"cards": stats, "max_px_allowed": 960}
