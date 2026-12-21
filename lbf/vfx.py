"""Effets visuels au montage (rapides, sans re-rendu 3D) : étalonnage plus vif, et pour le format v6 un impact
énorme à 0,4 s (le panneau de la loi s'écrase : secousse, flash blanc, coup de zoom) puis un coup de zoom à chaque
mot-gag. Principes Ootto : l'image 0 bouge déjà, il se passe un truc énorme avant 3 s, rien n'est jamais figé."""
from __future__ import annotations

IMPACT = 0.40          # le panneau de la loi touche le sol (événement « drop » du moteur, impact sonore calé)
# étalonnage « film » : ombres froides, hautes lumières chaudes, halo lumineux (bloom), grain léger, vignette
GRADE = ("eq=saturation=1.16:contrast=1.08:gamma=0.97,colorbalance=rs=-0.04:bs=0.05:rh=0.05:gh=0.01:bh=-0.05,"
         "split[fa][fb];[fb]gblur=sigma=18,curves=all='0/0 0.6/0.08 1/0.75'[fg];"
         "[fa][fg]blend=all_mode=screen:all_opacity=0.22,noise=alls=4:allf=t,vignette=angle=PI/7")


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
    # chocs : l'impact du panneau, puis chaque explosion (secousse + flash + coup de zoom)
    starts = {sh["id"]: (sh["start"], sh["dur"]) for sh in timeline.get("shots", [])}
    histoire = bool(ep.get("format_histoire"))
    if histoire:        # aucun flash ni secousse gratuits : seulement quand un objet s'écrase vraiment à l'écran
        chocs = [round(starts[e["shot"]][0] + e.get("at", 0.0) * starts[e["shot"]][1] + e.get("dur", 0.4), 2)
                 for e in ep.get("events", []) if e.get("type") == "drop" and e.get("lourd") and e.get("shot") in starts]
    else:
        chocs = [IMPACT] + [round(starts[e["shot"]][0] + e.get("at", 0.3) * starts[e["shot"]][1] + 0.2, 2)
                        for e in ep.get("events", []) if e.get("type") == "explosion" and e.get("shot") in starts]
    terms, sx, sy, flashes = [], [], [], []
    for a in chocs:
        b = round(a + 0.45, 2)
        dec = f"between(in_time,{a},{b})*({b}-in_time)/0.45"
        terms.append(f"0.08*{dec}")
        sx.append(f"16*sin(in_time*97)*{dec}")
        sy.append(f"12*cos(in_time*83)*{dec}")
        if not histoire:
            flashes.append(f"between(t,{a},{a + 0.07:.2f})")
    terms += [f"0.05*between(in_time,{g},{g + 0.16:.2f})" for g in gags]
    # réalisation (lbf/realisation.py) : flou de bougé sur les panoramiques filés, petit coup sur les coups de zoom
    racc = (ep.get("realisation") or {}).get("raccords", [])
    whips = [r["t"] for r in racc if r.get("type") == "whip"][:24]
    for c in [r["t"] for r in racc if r.get("type") == "crash"][:16]:
        terms.append(f"0.035*between(in_time,{c + 0.1:.2f},{c + 0.3:.2f})*({c + 0.3:.2f}-in_time)/0.2")
    if whips:
        parts.append("dblur=angle=0:radius=38:enable='" +
                     "+".join(f"between(t,{w - 0.04:.2f},{w + 0.1:.2f})" for w in whips) + "'")
    if not terms:
        return ",".join(parts)
    z = "1+" + "+".join(terms)
    parts.append(f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)+{'+'.join(sx) or 0}':y='ih/2-(ih/zoom/2)+{'+'.join(sy) or 0}'"
                 f":d=1:s={size}:fps={fps}")
    if flashes:
        parts.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.55:t=fill:enable='{'+'.join(flashes)}'")
    return ",".join(parts)
