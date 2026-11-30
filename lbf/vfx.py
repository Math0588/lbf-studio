"""Effets visuels au montage (rapides, sans re-rendu 3D) : étalonnage plus vif, et pour le format v6 un impact
énorme à 0,4 s (le panneau de la loi s'écrase : secousse, flash blanc, coup de zoom) puis un coup de zoom à chaque
mot-gag. Principes Ootto : l'image 0 bouge déjà, il se passe un truc énorme avant 3 s, rien n'est jamais figé."""
from __future__ import annotations

IMPACT = 0.40          # le panneau de la loi touche le sol (événement « drop » du moteur, impact sonore calé)
GRADE = "eq=saturation=1.24:contrast=1.07:brightness=0.012:gamma=0.98,vignette=angle=PI/7"


def chain(ep: dict, timeline: dict, fps: int = 30, size: str = "1080x1920") -> str:
    """Filtres ffmpeg à insérer AVANT les sous-titres (le texte reste net et immobile)."""
    parts = [GRADE]
    if not ep.get("format_v6"):
        return ",".join(parts)
    from .captions_v2 import gag_times
    gags, last = [], -9.0
    for t in gag_times(ep, timeline):
        if t - last >= 0.6 and len(gags) < 14 and t > IMPACT + 1.0:
            gags.append(round(t, 2))
            last = t
    a, b = IMPACT, IMPACT + 0.45
    terms = [f"0.08*between(in_time,{a},{b})*({b}-in_time)/{b - a:.2f}"]
    terms += [f"0.05*between(in_time,{g},{g + 0.16:.2f})" for g in gags]
    z = "1+" + "+".join(terms)
    sx = f"16*sin(in_time*97)*between(in_time,{a},{b})*({b}-in_time)/{b - a:.2f}"
    sy = f"12*cos(in_time*83)*between(in_time,{a},{b})*({b}-in_time)/{b - a:.2f}"
    parts.append(f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)+{sx}':y='ih/2-(ih/zoom/2)+{sy}':d=1:s={size}:fps={fps}")
    parts.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.55:t=fill:enable='between(t,{a},{a + 0.07:.2f})'")
    return ",".join(parts)
