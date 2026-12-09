# Lot du 08/12 (fiche : docs/ECRITURE.md) : Lisnardville (provinces) et Zemmourville (influenceurs à l'Élysée).
# Pas de nouveau moment Durif trouvé dans les deux recherches du jour : deux épisodes seulement.
# Faits repris des titres et résumés des sources, sans guillemets (pages non lisibles d'ici pour vérifier le mot à mot).

SRC_F3_PROVINCES = ("https://france3-regions.franceinfo.fr/bretagne/ille-et-vilaine/rennes/presidentielle-2027-une-"
                    "bretagne-coupee-en-deux-la-proposition-de-david-lisnard-fait-polemique-3460037.html")
SRC_PM_INFLU = "https://www.politiquematin.fr/eric-zemmour-lcp-public-senat-acces-elysee-influenceurs-7-decembre-2026"

EPISODES = [
    {
        "id": "lsv-v003", "city": "lisnardville", "titre": "30 à 50 provinces", "mot_gag": "province",
        "partage": "ton pote qui veut tout redécouper, même la pizza",
        "ouvertures": ["Ta cuisine est une province ?", "50 provinces dans une seule rue",
                       "Refoulé de sa propre mairie"],
        "situation": "À Lisnardville, chaque rue devient une province avec sa douane ; le soir de son meeting, "
                     "le maire n'a plus de passeport et sa loi le refoule de sa propre mairie.",
        "buzz": "David Lisnard propose de créer entre 30 et 50 provinces pour remplacer départements et régions.",
        "sujet": {"fait": "Pourquoi ? Il propose de créer 30 à 50 provinces à la place des départements et des régions.",
                  "source": SRC_F3_PROVINCES},
        "lignes": [
            L("Dans cette ville, chaque rue est une province. Passeport obligatoire pour le pain.", "closeup",
              ["fountain", "sign"], perso=("shrug", "blase"), gags=["panneau:PROVINCE N° 37"]),
            L("Moi, ma cuisine est une province. Mon frigo a sa douane.", "closeup", ["table"],
              perso=("facepalm", "fatigue")),
            L("Ton Uber Eats ? Bloqué trois jours à la frontière, avec ta pizza.", "street_dolly",
              ["road", "car"], foule=("point", "choque")),
            L("Le PSG joue à domicile ? Non : province voisine. Visa, quatre-vingt-dix euros.", "dolly_in",
              ["screen", "shop"], ecran="VISA STADE : 90 €", foule=("shrug", "blase")),
            L("Pourquoi ? Il propose de créer 30 à 50 provinces à la place des départements et des régions.", "orbit", ["tribune", "screen"], fait=True, maire=("point", "fier", "micro")),
            L("Depuis, c'est la loi : cinquante provinces. Dans une seule ville.", "closeup", ["tribune"],
              carte=("loi", "50 PROVINCES PAR VILLE"), maire=("cross_arms", "sourire_pro")),
            L("Une semaine plus tard, on en compte quatre mille. Mamie gouverne son balcon.", "street_dolly",
              ["shop", "road"], carte=("temps", "1 SEMAINE PLUS TARD"), gags=["perso:mamie"]),
            L("Compteur de frontières : douze mille. Le tampon coûte plus que l'essence.", "closeup",
              ["screen"], carte=("compteur", "FRONTIÈRES : 12 000"), foule=("facepalm", "fatigue")),
            L("Puis le maire annonce le pire : son grand meeting. Trois heures.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:MEETING CE SOIR"]),
            L("Tout le monde était cuit. Sauf moi. J'avais un plan.", "closeup", ["fountain"],
              perso=("cross_arms", "fier"), foule=("facepalm", "choque")),
            L("La nuit, je déclare la scène province indépendante. Mes règles.", "dolly_in",
              ["tribune"], perso=("point", "fier"), gags=["affiche:PROVINCE INDÉPENDANTE"]),
            L("Vingt heures. Le maire arrive. Je baisse la barrière : passeport ?", "closeup", ["tribune"],
              carte=("temps", "20 H 00"), perso=("point", "content")),
            L("Il n'en a pas : il a supprimé son propre département.", "closeup", ["tribune"],
              maire=("facepalm", "choque")),
            L("Refoulé de sa propre mairie. Visa refusé, ce guignol.", "dolly_in", ["mairie"],
              ecran="VISA REFUSÉ", maire=("shrug", "choque", "micro")),
            L("Puis le boulanger. Puis mamie. Puis quatre mille provinces ferment leurs frontières.", "street_dolly",
              ["shop", "road"], foule=("point", "content"), gags=["perso:mamie"]),
            L("Il fuit à travers quarante provinces. Quarante douanes. Quarante fouilles.", "street_dolly",
              ["road", "car"], maire=("arms_up", "choque"), action="fuite"),
            L("Au dernier poste, il force la barrière. La guérite explose en mille tampons.", "orbit",
              ["road", "building"], foule=("arms_up", "content"), action="explosion"),
            L("Compteur : provinces ouvertes au maire, zéro.", "closeup", ["screen"],
              carte=("compteur", "PROVINCES DU MAIRE : 0")),
            L("Partie 2 : il tente de passer par le balcon de mamie.", "orbit", ["ground", "mairie"]),
        ],
    },
]


# zmv-v004 : 2e source trouvée le 09/12, repris dans lot_2026-12-09.py.
