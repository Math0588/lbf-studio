# Format court « Si X était maire » : Glucksmann (primaire gagnée avec plus de 66 %, octobre), Lisnard (« meilleur
# antidote » contre les extrêmes, France 2, 10 décembre), Zemmour (slogan « Pour que la France reste la France »).

SRC_PRIMAIRE = ("https://www.dhnet.be/dernieres-depeches/2026/10/12/apres-une-primaire-reussie-les-choses-serieuses-"
                "commencent-pour-glucksmann-CTT2OEXMSRHHHPXJTOLDMSYU4M/")
# 2e source Glucksmann : https://lcp.fr/actualites/gagner-en-2027-raphael-glucksmann-lance-sa-campagne-et-veut-ramener-la-gauche-au-pouvoir
SRC_ANTIDOTE = ("https://www.dhnet.be/dernieres-depeches/2026/12/10/presidentielle-lisnard-se-pose-en-meilleur-"
                "antidote-contre-les-extremes-CWOOO44Z6VC3PLZAMNIKGGB6RY/")
# 2e source Lisnard : https://lcp.fr/actualites/presidentielle-2027-retraites-immigration-sante-que-propose-david-lisnard-446793
SRC_RESTE = ("https://www.lalibre.be/international/europe/elections-france/2024/01/17/pour-que-la-france-reste-la-"
             "france-quand-emmanuel-macron-utilise-le-slogan-deric-zemmour-lors-de-sa-conference-de-presse-"
             "VTCM3DW5O5EB5APSKOHKP6KDAU/")
# 2e source Zemmour : https://www.letribunaldunet.fr/politique/emmanuel-macron-choque-en-reprenant-un-slogan-deric-zemmour-durant-sa-conference-de-presse.html

EPISODES = [
    {
        "id": "glv-v104", "format": "court", "city": "glucksmannville", "titre": "La primaire",
        "mot_gag": "primaire", "tenue": "baskets",
        "partage": "ton pote qui fait voter le groupe pour choisir une pizza",
        "ouvertures": ["Si Glucksmann était maire", "Tout par primaire", "Maire : 0 %"],
        "situation": "Si Glucksmann était maire, tout se déciderait par une primaire ; plus rien n'avance, et le "
                     "maire perd sa propre primaire contre la boulangère.",
        "buzz": "Raphaël Glucksmann a gagné en octobre la primaire de la gauche sociale-démocrate avec plus de 66 % "
                "des voix.",
        "sujet": {"fait": "Pourquoi ? Il a gagné sa primaire avec plus de 66 % des voix.", "source": SRC_PRIMAIRE},
        "lignes": [
            L("Si Glucksmann était maire, tout se déciderait par une primaire.", "drone", ["mairie", "tribune"],
              maire=("point", "fier", "micro"), foule=("cross_arms", "fier"), gags=["panneau:TOUT PAR PRIMAIRE"]),
            L("Pourquoi ? Il a gagné sa primaire avec plus de 66 % des voix.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="66 % À LA PRIMAIRE", maire=("arms_up", "fier", "micro")),
            L("Résultat : le bus vote sa route en primaire. Trois semaines.", "street_dolly",
              ["road", "car"], foule=("shrug", "fatigue"), carte=("compteur", "DÉBAT : 21 JOURS")),
            L("La boulangère fait une primaire de la baguette. Deuxième tour dimanche.", "closeup", ["shop"],
              perso=("arms_up", "fier"), carte=("compteur", "BAGUETTE : 2E TOUR")),
            L("Pire : à l'école primaire, une primaire supprime les devoirs.", "closeup", ["building"],
              perso=("arms_up", "content"), carte=("compteur", "DEVOIRS : 0")),
            L("Puis le maire veut être réélu. Il doit gagner la primaire.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:PRIMAIRE DU MAIRE"]),
            L("Mais sa loi est claire : tout le monde peut se présenter.", "closeup", ["mairie"],
              maire=("point", "choque"), carte=("loi", "TOUT PAR PRIMAIRE")),
            L("Résultat : la boulangère se présente. Croissants gratuits pour tous.", "closeup", ["shop"],
              perso=("point", "fier"), carte=("compteur", "CROISSANTS : GRATUITS")),
            L("Pire : elle gagne la primaire à 99 %. Le maire : zéro.", "closeup", ["tribune"],
              maire=("facepalm", "choque"), carte=("compteur", "MAIRE : 0 %")),
            L("Puis il s'enfuit avec l'urne. Toute la ville le poursuit.", "street_dolly", ["road", "mairie"],
              maire=("arms_up", "choque"), action="poursuite"),
            L("L'urne roule jusqu'à la mairie. Qui explose.", "orbit", ["mairie", "fountain"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "lsv-v104", "format": "court", "city": "lisnardville", "titre": "Le meilleur antidote",
        "mot_gag": "antidote", "tenue": "haut_de_forme",
        "partage": "ton pote qui a un remède pour tout",
        "ouvertures": ["Si Lisnard était maire", "Un antidote pour tout", "Flacons : 12 000"],
        "situation": "Si Lisnard était maire, chaque problème aurait son antidote ; la ville déborde de flacons, puis "
                     "découvre que son vrai problème, c'est le maire.",
        "buzz": "Sur France 2 (10 décembre), David Lisnard se pose en « meilleur antidote » contre les extrêmes.",
        "sujet": {"fait": "Pourquoi ? Sur France 2, il se pose en « meilleur antidote » contre les extrêmes.",
                  "source": SRC_ANTIDOTE},
        "lignes": [
            L("Si Lisnard était maire, chaque problème aurait son antidote. En flacon.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:ANTIDOTE POUR TOUT"]),
            L("Pourquoi ? Sur France 2, il se pose en « meilleur antidote » contre les extrêmes.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="LE MEILLEUR ANTIDOTE", maire=("arms_up", "fier", "micro")),
            L("Résultat : bus en retard ? Antidote dans le moteur. Il recule.", "street_dolly",
              ["road", "car"], perso=("shrug", "choque"), carte=("compteur", "MARCHE ARRIÈRE : 1")),
            L("La baguette brûle. La boulangère verse l'antidote. Elle devient bleue.", "closeup", ["shop"],
              perso=("facepalm", "choque"), carte=("compteur", "BAGUETTES BLEUES : 300")),
            L("Pire : antidote aux mauvaises notes. Tous les zéros deviennent des vingt.", "closeup",
              ["building"], perso=("arms_up", "content"), carte=("compteur", "ZÉROS : 0")),
            L("Toute la ville en stocke. Douze mille flacons sur la place.", "orbit", ["road", "fountain"],
              foule=("arms_up", "content"), carte=("compteur", "FLACONS : 12 000")),
            L("Puis le maire fait un grand discours : il est l'antidote de la ville.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:LE VRAI ANTIDOTE"]),
            L("Mais sa loi est claire : chaque problème a son antidote.", "closeup", ["mairie"],
              maire=("point", "fier"), carte=("loi", "ANTIDOTE POUR TOUT")),
            L("Et le problème de la ville, c'est lui. Douze mille flacons le poursuivent.", "street_dolly",
              ["road", "mairie"], maire=("arms_up", "choque"), action="poursuite"),
            L("Toute la ville vide ses flacons sur la mairie. Qui explose.", "orbit", ["mairie", "fountain"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "zmv-v104", "format": "court", "city": "zemmourville", "titre": "Pour que la France reste la France",
        "mot_gag": "reste", "tenue": "couronne",
        "partage": "ton pote qui commande le même plat depuis dix ans",
        "ouvertures": ["Si Zemmour était maire", "Tout reste pareil", "Lundi : 365 fois"],
        "situation": "Si Zemmour était maire, tout devrait rester pareil pour toujours ; la ville se fige, et le "
                     "maire reste coincé sur sa tribune.",
        "buzz": "« Pour que la France reste la France » : le slogan d'Éric Zemmour, repris un jour par Emmanuel Macron.",
        "sujet": {"fait": "Pourquoi ? Son slogan :", "citation": "Pour que la France reste la France",
                  "source": SRC_RESTE},
        "lignes": [
            L("Si Zemmour était maire, tout devrait rester pareil. Pour toujours.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:TOUT RESTE PAREIL"]),
            L("Pourquoi ? Son slogan : « Pour que la France reste la France »", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="LA FRANCE RESTE", maire=("arms_up", "fier", "micro")),
            L("Résultat : le bus reste à l'arrêt. Les passagers aussi. Depuis lundi.", "street_dolly",
              ["road", "car"], foule=("cross_arms", "fatigue"), carte=("compteur", "BUS : À L'ARRÊT")),
            L("La même baguette reste en vitrine. Depuis trois ans.", "closeup", ["shop"],
              perso=("shrug", "fier"), carte=("compteur", "BAGUETTE : 3 ANS")),
            L("Pire : le calendrier reste bloqué. C'est lundi tous les jours.", "closeup", ["building"],
              perso=("facepalm", "fatigue"), carte=("compteur", "LUNDI : 365 FOIS")),
            L("Les feux restent au rouge. Douze mille voitures attendent.", "street_dolly", ["road", "car"],
              foule=("cross_arms", "fatigue"), carte=("compteur", "FEU ROUGE : 3 MOIS")),
            L("Puis le maire veut une nouvelle affiche. Avec un nouveau slogan.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:NOUVEAU SLOGAN"]),
            L("Mais sa loi est claire : tout reste pareil. L'affiche aussi.", "closeup", ["mairie"],
              maire=("facepalm", "choque"), carte=("loi", "TOUT RESTE PAREIL")),
            L("Il veut quitter la tribune. Sa loi l'interdit. Il y reste.", "closeup", ["tribune"],
              maire=("shrug", "blase", "micro"), carte=("compteur", "TRIBUNE : 400 JOURS")),
            L("La tribune, elle, ne reste pas. Elle explose.", "orbit", ["tribune", "mairie"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
