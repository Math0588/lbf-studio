# Format court « Si X était maire » (11/12, après « on comprend rien à l'histoire, l'intro n'a aucun sens ») :
# 25-40 s, une seule idée, et tout ce que dit la voix se voit (toute la ville porte la « tenue » du mot-gag).
# Vidéo test du nouveau format : Durif, même fait sourcé que dfv-v003.

SRC_LEGEND = "https://shows.acast.com/legend-1/episodes/sylvain-durif-il-se-presente-comme-le-christ-cosmique-et-veu"
SRC_LIVE = "https://www.youtube.com/watch?v=PHbt-u6jrdU"
SRC_CANDIDAT = "https://candidatpresidentielle2027.fr/candidat/sylvain-durif/"

EPISODES = [
    {
        "id": "dfv-v101", "format": "court", "city": "durifville", "titre": "Le Grand Monarque",
        "mot_gag": "couronne", "tenue": "couronne",
        "partage": "ton pote qui se prend pour le roi du monde",
        "ouvertures": ["Si Durif était maire", "Couronne obligatoire pour tous", "Tous rois, plus personne ne bosse"],
        "situation": "Si Durif était maire, la couronne serait obligatoire pour tous ; tout le monde devient roi, "
                     "plus personne ne travaille, et le Grand Monarque finit seul à tout faire.",
        "buzz": "Candidat à la présidentielle, Sylvain Durif se fait appeler le Grand Monarque (interview Legend).",
        "sujet": {"fait": "Pourquoi ? Candidat à la présidentielle, il se fait appeler le Grand Monarque.",
                  "source": SRC_LEGEND, "concordantes": [SRC_LIVE, SRC_CANDIDAT]},
        "lignes": [
            L("Si Durif était maire, la couronne serait obligatoire. Pour tout le monde.", "drone",
              ["mairie", "tribune"], maire=("arms_up", "fier", "micro"), foule=("arms_up", "content"),
              gags=["panneau:COURONNE OBLIGATOIRE"]),
            L("Pourquoi ? Candidat à la présidentielle, il se fait appeler le Grand Monarque.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="LE GRAND MONARQUE", maire=("point", "fier", "micro")),
            L("Résultat : avec une couronne, tout le monde est roi.", "street_dolly", ["road", "shop"],
              foule=("cross_arms", "fier"), carte=("compteur", "ROIS : 12 000")),
            L("Le chauffeur de bus garde sa couronne. Et refuse de conduire.", "closeup", ["road", "car"],
              perso=("cross_arms", "blase"), ecran="BUS : FERMÉ"),
            L("La boulangère ? Couronne sur la tête, boutique fermée. Une reine ne pétrit pas.", "dolly_in",
              ["shop"], foule=("shrug", "blase"), ecran="FERMÉ PAR ORDRE ROYAL"),
            L("Une semaine plus tard : plus de bus, plus de pain, plus rien.", "street_dolly", ["road", "shop"],
              carte=("temps", "1 SEMAINE PLUS TARD"), foule=("facepalm", "fatigue")),
            L("Alors le Grand Monarque organise son couronnement.", "dolly_in", ["tribune", "mairie"],
              maire=("arms_up", "fier", "micro"), gags=["affiche:GRAND COURONNEMENT"]),
            L("Personne ne vient. Avec leur couronne, ils sont tous rois.", "orbit", ["tribune", "mairie"],
              carte=("compteur", "SUJETS DU MONARQUE : 0"), maire=("shrug", "choque")),
            L("Alors il doit tout faire lui-même : le bus, le pain, les poubelles.", "street_dolly",
              ["road", "car"], maire=("facepalm", "fatigue"), ecran="CHAUFFEUR DE BUS : LE MAIRE"),
            L("Il craque et saute dans sa soucoupe. Elle explose au décollage.", "orbit", ["mairie", "building"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
