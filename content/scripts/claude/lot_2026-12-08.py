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

# En attente d'une 2e source (une seule source, site peu connu) : à remettre dans EPISODES une fois confirmé.
EN_ATTENTE = [
    {
        "id": "zmv-v004", "city": "zemmourville", "titre": "L'Élysée aux influenceurs", "mot_gag": "influenceur",
        "partage": "ton pote qui ne répond qu'aux influenceurs",
        "ouvertures": ["La mairie réservée aux influenceurs ?", "10 000 abonnés pour entrer",
                       "Désabonné de sa propre mairie"],
        "situation": "À Zemmourville, il faut être influenceur pour tout et 10 000 abonnés pour entrer à la "
                     "mairie ; pendant le grand live du maire, toute la ville se désabonne et sa loi le met dehors.",
        "buzz": "Au grand oral de la presse présidentielle, Éric Zemmour veut ouvrir l'Élysée aux influenceurs.",
        "sujet": {"fait": "Pourquoi ? Il promet aux influenceurs le même accès à "
                          "l'Élysée que les journalistes.", "source": SRC_PM_INFLU},
        "lignes": [
            L("Dans cette ville, être influenceur est obligatoire. Sinon ? Trois cents euros.", "closeup",
              ["fountain", "sign"], perso=("shrug", "blase"), gags=["panneau:INFLUENCEURS SEULEMENT"]),
            L("Moi, mon boulanger fait un unboxing par baguette. Code promo : BAGUETTE10.", "closeup",
              ["shop"], perso=("facepalm", "fatigue")),
            L("Ton plombier se filme en story avant de déboucher tes toilettes. Vingt minutes.",
              "street_dolly", ["shop", "road"], foule=("point", "choque")),
            L("Parcoursup ? Dix mille abonnés, statut influenceur. Les notes, on s'en fout.",
              "dolly_in", ["screen"], ecran="PARCOURSUP : 10 000 ABONNÉS", foule=("shrug", "blase")),
            L("Pourquoi ? Il promet aux influenceurs le même accès à l'Élysée "
              "que les journalistes.", "orbit", ["tribune", "screen"], fait=True, maire=("point", "fier", "micro")),
            L("Depuis, c'est la loi : pour entrer à la mairie, dix mille abonnés.", "closeup", ["tribune"],
              carte=("loi", "MAIRIE : 10 000 ABONNÉS MINIMUM"), maire=("cross_arms", "sourire_pro")),
            L("Une semaine plus tard, le conseil municipal est un live d'influenceurs.",
              "street_dolly", ["mairie", "road"], carte=("temps", "1 SEMAINE PLUS TARD"),
              foule=("facepalm", "fatigue")),
            L("Mamie a deux millions d'abonnés. Elle vend des chaussons chauffants.", "closeup", ["shop"],
              gags=["perso:mamie", "affiche:CODE MAMIE20"]),
            L("Compteur de codes promo : douze mille. Même le feu rouge est sponsorisé.", "closeup",
              ["road", "screen"], carte=("compteur", "CODES PROMO : 12 000")),
            L("Puis le maire annonce le pire : son grand live. Quatre heures.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:LIVE CE SOIR"]),
            L("Tout le monde était cuit. Sauf moi. J'avais un plan.", "closeup", ["fountain"],
              perso=("cross_arms", "fier"), foule=("facepalm", "choque")),
            L("Sa loi : sous dix mille abonnés, on n'entre plus à la mairie.", "closeup",
              ["tribune"], perso=("point", "fier")),
            L("Vingt heures. Le live commence. Toute la ville clique : « se désabonner ».", "dolly_in",
              ["screen", "tribune"], carte=("temps", "20 H 00"), ecran="SE DÉSABONNER"),
            L("Puis le boulanger. Puis mamie. Puis douze mille influenceurs.", "street_dolly",
              ["shop", "road"], foule=("point", "content"), gags=["perso:mamie"]),
            L("Abonnés du maire : neuf mille neuf cent quatre-vingt-dix-neuf. La porte se verrouille.", "closeup",
              ["mairie"], carte=("compteur", "ABONNÉS DU MAIRE : 9 999"), maire=("facepalm", "choque")),
            L("Viré par sa propre loi, ce tocard. Mais dehors, douze mille influenceurs attendent.", "dolly_in",
              ["mairie"], maire=("shrug", "choque", "micro")),
            L("Il s'enfuit, perches à selfie aux trousses. Droit vers le bouton « s'abonner » géant.", "street_dolly",
              ["road", "car"], maire=("arms_up", "choque"), action="poursuite"),
            L("Il le percute. Le bouton explose.", "orbit", ["mairie", "building"],
              foule=("arms_up", "content"), action="explosion"),
            L("Partie 2 : il relance son compte. Premier abonné : un bot.", "orbit", ["ground", "mairie"]),
        ],
    },
]
