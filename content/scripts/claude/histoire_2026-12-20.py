# Format « histoire » (20/12) — 1er épisode test : Lisnardville, partie 1 « Le dernier guichet ».
# Trame « promesse » : une vraie annonce chiffrée (France 2, 10 décembre 2026) appliquée à la lettre dans la ville.
# Pas d'explosion, pas de « la loi se retourne contre le maire » : la fin ouvre la partie 2 et pose une question.
SRC_POSTES = "https://www.economiematin.fr/david-lisnard-450000-postes-fonction-publique-30-milliards-france-2"
# 2e source (450 000 postes, 30 milliards, France 2 le jeudi 10/12) : Acteurs Publics, 11/12/2026
# https://acteurspublics.fr/articles/fonction-publique-david-lisnard-vise-12-de-postes-bureaucratiques-en-moins-et-fustige-les-appels-a-candidatures-pour-les-recrutements/
SRC_ANTIDOTE = ("https://www.dhnet.be/dernieres-depeches/2026/12/10/presidentielle-lisnard-se-pose-en-meilleur-"
                "antidote-contre-les-extremes-CWOOO44Z6VC3PLZAMNIKGGB6RY/")
# 2e source (antidote) : https://lcp.fr/actualites/presidentielle-2027-retraites-immigration-sante-que-propose-david-lisnard-446793

EPISODES = [
    {
        # lsv-v105 = 1re fabrication de test (plans avant corrections, gardée hors publication) ; version corrigée :
        "id": "lsv-v106",
        "city": "lisnardville", "serie": "Lisnardville", "partie": 1, "titre": "Le dernier guichet",
        "trame": "promesse", "fin": "a_suivre",
        "question": "Et toi, si ta mairie ne gardait qu'un seul guichet, tu garderais lequel ?",
        "faits": {
            "postes": {"fait": "Le 10 décembre 2026 sur France 2, David Lisnard évoque une baisse nette de 450 000 "
                               "postes publics, soit environ 30 milliards d'euros d'économies en année pleine.",
                       "source": SRC_POSTES,
                       "repere": "10/12/2026, France 2 : David Lisnard évoque 450 000 postes publics en moins "
                                 "(environ 30 milliards d'euros d'économies en année pleine)"},
            "antidote": {"fait": "Le 10 décembre 2026 sur France 2, David Lisnard se pose en « meilleur antidote » "
                                 "contre les extrêmes.",
                         "source": SRC_ANTIDOTE,
                         "repere": "10/12/2026, France 2 : il se présente comme le « meilleur antidote » contre les extrêmes"},
        },
        "lignes": [
            H("À Lisnardville, la mairie n'a plus qu'un seul guichet. La file fait le tour de la ville.",
              "lieu:guichet", ecran="GUICHET UNIQUE", visage="fatigue"),
            H("Tout part d'une vraie annonce, le 10 décembre sur France 2 : 450 000 postes publics en moins.",
              "fait", fait="postes",
              panneau={"titre": "10 DÉCEMBRE 2026", "lignes": ["SUR FRANCE 2"], "chiffre": "−450 000",
                       "detail": "POSTES PUBLICS"}),
            H("Alors le maire applique l'idée à sa mairie. En une nuit.",
              "maire", bulle="UN GUICHET, ÇA SUFFIT", visage="fier"),
            H("Lundi matin, tous les bureaux partent dans des cartons. Tous, sauf un.",
              "objet:cartons", params={"texte": "ARCHIVES"}),
            H("Le dernier agent reçoit sa fiche de poste. Quarante pages.",
              "perso", bulle="JE FAIS TOUT ?", visage="choque"),
            H("À dix heures, il célèbre un mariage. À dix heures cinq, il répare un lampadaire.",
              "objet:horloge", params={"heure": "10:05", "vite": True}),
            H("À midi, il sert la cantine. Avec le tampon de l'état civil.",
              "lieu:ecole", ecran="MENU : TAMPON"),
            H("L'après-midi, il bouche les nids-de-poule. Entre deux actes de naissance.",
              "lieu:chantier", ecran="UN SEUL AGENT"),
            H("Le standard ne s'arrête jamais : trois cent quarante-sept appels en attente.",
              "objet:telephone", params={"lignes": ["347 APPELS", "EN ATTENTE"]}),
            H("Le même soir, le vrai candidat se présente comme le « meilleur antidote » contre les extrêmes.",
              "fait", fait="antidote",
              panneau={"titre": "10 DÉCEMBRE 2026", "lignes": ["SUR FRANCE 2", "« MEILLEUR ANTIDOTE »",
                                                              "CONTRE LES EXTRÊMES"]}),
            H("Ici, l'antidote, c'est la file d'attente. Personne n'a plus la force de s'énerver.",
              "lieu:rue", visage="dort"),
            H("Avec les économies, le maire s'offre un trophée : mairie la plus légère de France.",
              "objet:trophee", params={"texte": "MAIRIE LÉGÈRE"}),
            H("À dix-sept heures, l'agent prend sa pause. Toute la ville s'arrête avec lui.",
              "perso", bulle="C'EST MA PAUSE", visage="fatigue"),
            H("Problème : lundi prochain, il part en vacances. Et personne ne sait ouvrir le guichet.",
              "objet:valise"),
            H("Et toi, si ta mairie ne gardait qu'un seul guichet, tu garderais lequel ?",
              "ville"),
        ],
        "ouvertures": ["Il ne reste qu'un guichet", "450 000 postes en moins", "Un agent fait tout"],
        "note": "Sources : economiematin (450 000 postes, 30 milliards, France 2 le 10/12) et dhnet (meilleur antidote, 10/12).",
    },
]
