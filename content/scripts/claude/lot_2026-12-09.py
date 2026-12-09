# Lot du 09/12 (fiche : docs/ECRITURE.md) : Zemmourville (repris du 08/12, 2e source trouvée) et Glucksmannville.
# Pas de moment Durif sourcé de façon fiable dans les deux recherches du jour : deux épisodes.
# Faits repris des titres et résumés des sources, sans guillemets.

SRC_LCP_APP = "https://lcp.fr/actualites/presse-presidentielle-ce-qu-il-faut-retenir-du-grand-oral-des-candidats-a-l-elysee"
SRC_AFP_APP = ("https://www.lagazettefrance.fr/article/rapport-a-la-presse-liberte-d-informer-huit-candidats-a-l-elysee-"
               "sur-le-gril")
SRC_PM_INFLU = "https://www.politiquematin.fr/eric-zemmour-lcp-public-senat-acces-elysee-influenceurs-7-decembre-2026"
SRC_FI_MEETING = ("https://www.franceinfo.fr/elections/reportage-ca-donne-de-l-energie-raphael-glucksmann-pour-son-premier-"
                  "grand-meeting-a-paris-remobilise-ses-soutiens-et-espere-lancer-sa-campagne_8317170.html")

EPISODES = [
    {
        "id": "zmv-v004", "city": "zemmourville", "titre": "L'Élysée aux influenceurs", "mot_gag": "influenceur",
        "partage": "ton pote qui ne répond qu'aux influenceurs",
        "ouvertures": ["La mairie réservée aux influenceurs ?", "10 000 abonnés pour entrer",
                       "Désabonné de sa propre mairie"],
        "situation": "À Zemmourville, il faut être influenceur pour tout et 10 000 abonnés pour entrer à la "
                     "mairie ; pendant le grand live du maire, toute la ville se désabonne et sa loi le met dehors.",
        "buzz": "Au grand oral de la presse présidentielle (7 déc.), Éric Zemmour veut pour les influenceurs les "
                "mêmes droits que les détenteurs de carte de presse.",
        "sujet": {"fait": "Pourquoi ? Devant la presse présidentielle, il veut les mêmes droits pour les "
                          "influenceurs que pour les journalistes.", "source": SRC_LCP_APP,
                  "concordantes": [SRC_AFP_APP, SRC_PM_INFLU]},
        "lignes": [
            L("Dans cette ville, être influenceur est obligatoire. Sinon ? Trois cents euros.", "closeup",
              ["fountain", "sign"], perso=("shrug", "blase"), gags=["panneau:INFLUENCEURS SEULEMENT"]),
            L("Moi, mon boulanger fait un unboxing par baguette. Code promo : BAGUETTE10.", "closeup",
              ["shop"], perso=("facepalm", "fatigue")),
            L("Ton plombier se filme en story avant de déboucher tes toilettes. Vingt minutes.",
              "street_dolly", ["shop", "road"], foule=("point", "choque")),
            L("Parcoursup ? Dix mille abonnés, statut influenceur. Les notes, on s'en fout.",
              "dolly_in", ["screen"], ecran="PARCOURSUP : 10 000 ABONNÉS", foule=("shrug", "blase")),
            L("Pourquoi ? Devant la presse présidentielle, il veut les mêmes droits pour les influenceurs "
              "que pour les journalistes.", "orbit", ["tribune", "screen"], fait=True, maire=("point", "fier", "micro")),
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
    {
        "id": "glv-v004", "city": "glucksmannville", "titre": "Donner de l'énergie", "mot_gag": "énergie",
        "partage": "ton pote qui fait un discours de quatre heures à ton anniversaire",
        "ouvertures": ["Bâiller ici coûte 90 € ?", "12 000 personnes endormies", "Il voulait de l'énergie, il l'a vidée"],
        "situation": "À Glucksmannville, donner de l'énergie est obligatoire ; au grand meeting du maire, toute la "
                     "salle s'endort et sa loi lui colle douze mille amendes.",
        "buzz": "En difficulté dans les sondages, Raphaël Glucksmann tient son premier grand meeting à Paris (6 déc.).",
        "sujet": {"fait": "Pourquoi ? En difficulté dans les sondages, il réunit ses soutiens pour son premier grand "
                          "meeting.", "source": SRC_FI_MEETING},
        "lignes": [
            L("Dans cette ville, donner de l'énergie est obligatoire. Même à six heures.", "closeup",
              ["fountain", "sign"], perso=("shrug", "blase"), gags=["panneau:ÉNERGIE OBLIGATOIRE"]),
            L("Moi, j'ai bâillé au boulot. Amende : quatre-vingt-dix euros pour manque d'énergie.", "closeup",
              ["shop"], perso=("facepalm", "fatigue")),
            L("Ton pote regarde Netflix affalé ? Contrôle d'énergie, canapé confisqué.", "street_dolly",
              ["road", "bench"], foule=("point", "choque"), ecran="CANAPÉ CONFISQUÉ"),
            L("Au McDo, on danse en attendant ses frites. Sinon ? Pas de sauce.", "dolly_in", ["shop"],
              foule=("arms_up", "content")),
            L("Pourquoi ? En difficulté dans les sondages, il réunit ses soutiens pour son premier grand meeting.",
              "orbit", ["tribune", "screen"], fait=True, maire=("point", "fier", "micro")),
            L("Depuis, c'est la loi : de l'énergie, vingt-quatre heures sur vingt-quatre.", "closeup", ["tribune"],
              carte=("loi", "ÉNERGIE : 24 H / 24"), maire=("cross_arms", "sourire_pro")),
            L("Une semaine plus tard, mamie fait du trampoline sur le toit du bus.", "street_dolly",
              ["road", "car"], carte=("temps", "1 SEMAINE PLUS TARD"), gags=["perso:mamie"]),
            L("Compteur de canettes énergisantes : douze mille. Par jour.", "closeup", ["screen"],
              carte=("compteur", "CANETTES : 12 000 / JOUR"), foule=("facepalm", "fatigue")),
            L("Puis le maire annonce le pire : son grand meeting. Quatre heures. Sur les traités européens.",
              "dolly_in", ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:MEETING CE SOIR"]),
            L("Tout le monde était cuit. Sauf moi. J'avais un plan.", "closeup", ["fountain"],
              perso=("cross_arms", "fier"), foule=("facepalm", "choque")),
            L("Sa loi est claire : celui qui fait baisser l'énergie paie trois cents euros.", "closeup",
              ["tribune"], perso=("point", "fier")),
            L("Vingt heures. Je branche un compteur d'énergie géant sur la scène.", "dolly_in", ["tribune", "screen"],
              carte=("temps", "20 H 00"), perso=("point", "content")),
            L("Première heure : le compteur baisse. Deuxième : mamie dort debout.", "closeup", ["screen"],
              ecran="ÉNERGIE DE LA SALLE : 12 %", gags=["perso:mamie"]),
            L("Puis le boulanger ronfle. Puis le DJ. Puis douze mille personnes s'endorment.", "street_dolly",
              ["tribune", "road"], foule=("facepalm", "fatigue")),
            L("Énergie de la salle : zéro. Mais qui l'a vidée ? Le maire.", "closeup", ["screen"],
              carte=("compteur", "ÉNERGIE : 0 %"), maire=("facepalm", "choque")),
            L("Douze mille amendes, pour lui. Trois millions six cent mille euros, ce guignol.", "closeup",
              ["tribune"], ecran="AMENDE : 3 600 000 €", maire=("shrug", "choque", "micro")),
            L("Il s'enfuit en trottinette électrique. Batterie : zéro énergie.", "street_dolly", ["road", "car"],
              maire=("arms_up", "choque"), action="fuite"),
            L("La trottinette percute le compteur géant. Le compteur explose.", "orbit", ["tribune", "building"],
              foule=("arms_up", "content"), action="explosion"),
            L("Partie 2 : le meeting reprend demain. Six heures.", "orbit", ["ground", "mairie"]),
        ],
    },
]
