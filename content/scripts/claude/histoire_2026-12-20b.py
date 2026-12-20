# Format « histoire » — lot du 20/12 (routine quotidienne) : Mélenchonville, Glucksmannville, Rinerville, partie 1.
# Trames : chantier, duel (contre Mélenchonville), panne. Fins : question, retournement, rappel. Aucune explosion.
SRC_HAVRE = ("https://www.dhnet.be/dernieres-depeches/2026/12/05/elections-presidentielle-en-france-lfi-doit-"
             "imperativement-elargir-sa-base-electorale-lance-melenchon-en-meeting-T3WZ6ZP3JVGXFAZMCJOQTGSQFI/")
# 2e source : https://www.lagazettefrance.fr/article/presidentielle-lfi-doit-imperativement-elargir-sa-base-electorale-lance-melenchon-en-meeting
SRC_CAND = ("https://www.lalibre.be/international/europe/2026/05/03/jean-luc-melenchon-officialise-sa-candidature-a-la-"
            "presidentielle-2027-62WVGQMVUREGHCOMM2PKZ2DE7M/")
# 2e source : https://lcp.fr/actualites/presidentielle-jean-luc-melenchon-officialise-sa-candidature-pour-2027-435851
SRC_ECART = "https://www.europe1.fr/politique/presidentielle-2027-jean-luc-melenchon-officialise-sa-candidature-930947"
# 2e source : https://senego.com/france-jean-luc-melenchon-candidat-en-2027-et-lecart-qui-lavait-stoppe-en-2022_1956584.html
SRC_PRIMAIRE = ("https://www.dhnet.be/dernieres-depeches/2026/10/12/apres-une-primaire-reussie-les-choses-serieuses-"
                "commencent-pour-glucksmann-CTT2OEXMSRHHHPXJTOLDMSYU4M/")
# 2e source : https://lcp.fr/actualites/gagner-en-2027-raphael-glucksmann-lance-sa-campagne-et-veut-ramener-la-gauche-au-pouvoir
SRC_RINER = ("https://www.lalibre.be/dernieres-depeches/2026/11/09/des-tatamis-a-lelysee-teddy-riner-annonce-sa-"
             "candidature-a-la-presidentielle-TN24TXUYZBDHLNYIUW4YHZJEI4/")
# 2e source : https://brut.media/fr/articles/france/politique/presidentielle-teddy-riner-annonce-sa-candidature
SRC_ANTIDOTE = ("https://www.dhnet.be/dernieres-depeches/2026/12/10/presidentielle-lisnard-se-pose-en-meilleur-"
                "antidote-contre-les-extremes-CWOOO44Z6VC3PLZAMNIKGGB6RY/")
# 2e source : https://lcp.fr/actualites/presidentielle-2027-retraites-immigration-sante-que-propose-david-lisnard-446793

CAND = {"fait": "Le 3 mai 2026 sur TF1, Jean-Luc Mélenchon annonce sa 4e candidature à la présidentielle, "
                "après 2012, 2017 et 2022.",
        "source": SRC_CAND,
        "repere": "03/05/2026, TF1 : Jean-Luc Mélenchon annonce sa 4e candidature (après 2012, 2017 et 2022)"}

EPISODES = [
    {
        "city": "melenchonville", "serie": "Mélenchonville", "partie": 1, "titre": "Élargir la base",
        "trame": "chantier", "fin": "question",
        "question": "Et toi, pour élargir ta ville, tu pousserais les murs ou tu inviterais les voisins ?",
        "faits": {
            "havre": {"fait": "Le 5 décembre 2026 au Havre, Jean-Luc Mélenchon dit que LFI doit « impérativement "
                              "élargir » sa base électorale.",
                      "source": SRC_HAVRE,
                      "repere": "05/12/2026, meeting au Havre : LFI doit « impérativement élargir » sa base électorale"},
            "ecart": {"fait": "En 2022, Jean-Luc Mélenchon obtient 22 % des voix et manque le second tour à "
                              "420 000 voix près.",
                      "source": SRC_ECART,
                      "repere": "2022 : 22 % des voix, le second tour manqué à environ 420 000 voix"},
            "cand": CAND,
        },
        "lignes": [
            H("À Mélenchonville, la mairie a lancé le plus grand chantier de France : élargir la ville.",
              "lieu:chantier", ecran="ÉLARGISSEMENT"),
            H("Tout part d'une vraie phrase, le 5 décembre au Havre : LFI doit « impérativement élargir » sa base.",
              "fait", fait="havre",
              panneau={"titre": "5 DÉCEMBRE 2026", "lignes": ["MEETING AU HAVRE", "« IMPÉRATIVEMENT ÉLARGIR »",
                                                              "LA BASE ÉLECTORALE"]}),
            H("Le maire a tout pris au pied de la lettre. Dès lundi, on élargit tout.",
              "maire", bulle="ON ÉLARGIT TOUT !", visage="fier"),
            H("La place du marché passe à huit hectares. Les marchands se parlent au talkie-walkie.",
              "lieu:place", visage="choque"),
            H("La porte de la mairie devient si large qu'on ne trouve plus le mur.",
              "objet:travaux", params={"texte": "PORTE XXL"}),
            H("Les habitants se perdent sur leur propre trottoir. Il fait quarante mètres.",
              "perso", bulle="ON EST OÙ, LÀ ?", visage="choque"),
            H("Pourquoi tant d'efforts ? En 2022, il manque le second tour à 420 000 voix près.",
              "fait", fait="ecart",
              panneau={"titre": "PRÉSIDENTIELLE 2022", "lignes": ["22 % DES VOIX"], "chiffre": "420 000",
                       "detail": "VOIX POUR LE SECOND TOUR"}),
            H("Alors la mairie fait ses comptes : il faut 420 000 places de plus.",
              "objet:tableau", params={"lignes": ["420 000 PLACES"]}),
            H("En attendant, les anciens habitants s'étalent. Chacun a désormais sa propre rue.",
              "lieu:rue", visage="content"),
            H("Et le 3 mai, sur TF1, il annonce sa quatrième candidature. Après 2012, 2017 et 2022.",
              "fait", fait="cand",
              panneau={"titre": "3 MAI 2026 · TF1", "lignes": ["4E CANDIDATURE"], "detail": "APRÈS 2012, 2017, 2022"}),
            H("Résultat : le calendrier aussi est élargi. L'année compte désormais quatre mois de mai.",
              "objet:calendrier", params={"jour": "3", "mois": "MAI", "annee": "×4"}),
            H("Le conseil municipal ne tient plus dans sa salle. Elle a la taille d'un stade.",
              "objet:hemicycle"),
            H("Le soir, on compte les présents sur la place. Il manque toujours quelques voix.",
              "perso", bulle="IL MANQUE QUI ?", visage="fatigue"),
            H("Et toi, pour élargir ta ville, tu pousserais les murs ou tu inviterais les voisins ?", "ville"),
        ],
        "ouvertures": ["Une ville élargie pour 420 000 voix", "La porte de mairie XXL", "Tout est élargi"],
    },
    {
        "city": "glucksmannville", "serie": "Glucksmannville", "partie": 1, "titre": "La primaire de tout",
        "trame": "duel", "fin": "retournement", "rival": "melenchonville",
        "question": "Et toi, dans ta ville, tu organiserais une primaire pour décider quoi ?",
        "faits": {
            "primaire": {"fait": "En octobre 2026, Raphaël Glucksmann gagne sa primaire avec plus de 66 % des voix.",
                         "source": SRC_PRIMAIRE,
                         "repere": "Octobre 2026 : Raphaël Glucksmann gagne sa primaire avec plus de 66 % des voix"},
            "cand": CAND,
        },
        "lignes": [
            H("À Glucksmannville, on vote sur tout. Même pour savoir si on vote.", "objet:urne"),
            H("C'est parti d'un vrai scrutin : en octobre, il gagne sa primaire avec plus de 66 % des voix.",
              "fait", fait="primaire",
              panneau={"titre": "OCTOBRE 2026", "lignes": ["PRIMAIRE GAGNÉE"], "chiffre": "+ DE 66 %",
                       "detail": "DES VOIX"}),
            H("Depuis, le maire adore ça. Une question ? Une primaire.",
              "maire", bulle="ET SI ON VOTAIT ?", visage="content"),
            H("À la boulangerie, baguette ou croissant se décide en deux tours.", "lieu:boulangerie"),
            H("Au second tour, le croissant gagne de justesse. La baguette demande un recomptage.",
              "objet:tableau", params={"lignes": ["CROISSANT 51 %"]}),
            H("À l'école, les élèves votent pour ou contre la récré. Participation record.",
              "lieu:ecole", ecran="VOTE : LA RÉCRÉ"),
            H("Le soir, on vote l'heure du coucher. Le dépouillement finit à minuit.",
              "objet:horloge", params={"heure": "23:59"}),
            H("Pendant ce temps, dans la ville d'à côté, pas de primaire du tout.", "rival", visage="fier"),
            H("Le 3 mai, sur TF1, le candidat d'à côté s'annonce directement. Pour la quatrième fois.",
              "fait", fait="cand",
              panneau={"titre": "3 MAI 2026 · TF1", "lignes": ["MÉLENCHON CANDIDAT", "4E CANDIDATURE"],
                       "detail": "APRÈS 2012, 2017, 2022"}),
            H("À Glucksmannville, on n'en revient pas. Comment on décide, sans voter ?",
              "perso", bulle="ET NOUS, ON VOTE QUAND ?", visage="choque"),
            H("Alors la ville pose une grande question : faut-il arrêter les primaires ?",
              "foule", ecran="STOP OU ENCORE ?"),
            H("Le oui l'emporte. Fini les primaires, fini les votes, pour tout.", "objet:urne", params={}),
            H("Petit problème : pour choisir le prochain candidat, il faudrait une primaire.",
              "maire", bulle="ATTENDEZ…", visage="choque"),
            H("Et toi, dans ta ville, tu organiserais une primaire pour décider quoi ?", "ville"),
        ],
        "ouvertures": ["Ici on vote pour tout", "Le croissant gagne à 51 %", "Une primaire pour la récré"],
    },
    {
        "city": "rinerville", "serie": "Rinerville", "partie": 1, "titre": "Tout droit",
        "trame": "panne", "fin": "rappel", "rival": "lisnardville",
        "question": "Et toi, dans ta ville, tu tournerais ou tu foncerais tout droit ?",
        "faits": {
            "riner": {"fait": "En novembre 2026, Teddy Riner annonce sa candidature à la présidentielle et se dit "
                              "« ni de droite ni de gauche ».",
                      "source": SRC_RINER,
                      "repere": "Novembre 2026 : Teddy Riner, candidat à la présidentielle, se dit « ni de droite ni de gauche »"},
            "antidote": {"fait": "Le 10 décembre 2026 sur France 2, David Lisnard se pose en « meilleur antidote » "
                                 "contre les extrêmes.",
                         "source": SRC_ANTIDOTE,
                         "repere": "10/12/2026, France 2 : David Lisnard se pose en « meilleur antidote » contre les extrêmes"},
        },
        "lignes": [
            H("À Rinerville, toutes les boussoles sont tombées en panne le même matin.",
              "objet:boussole", params={"folle": True}),
            H("Tout part d'une vraie phrase : en novembre, le candidat se dit « ni de droite ni de gauche ».",
              "fait", fait="riner",
              panneau={"titre": "NOVEMBRE 2026", "lignes": ["TEDDY RINER CANDIDAT", "« NI DE DROITE",
                                                            "NI DE GAUCHE »"]}),
            H("Le maire en a fait une règle de circulation : ici, on va tout droit.",
              "maire", bulle="ON VA TOUT DROIT !", visage="fier"),
            H("Les voitures ne tournent plus. Elles traversent les ronds-points en ligne droite.", "lieu:rue"),
            H("Le GPS ne connaît plus qu'une phrase : continuez tout droit pendant neuf cents kilomètres.",
              "objet:telephone", params={"lignes": ["GPS", "TOUT DROIT", "900 KM"]}),
            H("Ceux qui habitent à gauche de la rue ne peuvent plus rentrer chez eux.",
              "perso", bulle="J'HABITE À GAUCHE…", visage="choque"),
            H("La boulangerie est à droite. Les clients passent devant, tout droit, en la regardant.",
              "lieu:boulangerie", visage="fatigue"),
            H("Puis vient la grande panne : les câbles électriques refusent de tourner au coin des rues.",
              "objet:pylones"),
            H("Le soir, toute la ville dîne aux bougies. Alignées, évidemment.", "objet:bougies"),
            H("Pendant ce temps, dans la ville d'à côté, on se présente comme un remède.", "rival", visage="fier"),
            H("Le 10 décembre, sur France 2, Lisnard se pose en « meilleur antidote » contre les extrêmes.",
              "fait", fait="antidote",
              panneau={"titre": "10 DÉCEMBRE 2026", "lignes": ["SUR FRANCE 2", "« MEILLEUR ANTIDOTE »",
                                                              "CONTRE LES EXTRÊMES"]}),
            H("À Rinerville, on cherche surtout un antidote contre la ligne droite.",
              "perso", bulle="UN ANTIDOTE AUX VIRAGES ?", visage="fatigue"),
            H("Le maire trouve enfin la solution : une boussole qui indique deux fois tout droit.",
              "objet:boussole", params={"double": True}),
            H("Et toi, dans ta ville, tu tournerais ou tu foncerais tout droit ?", "ville"),
        ],
        "ouvertures": ["Toutes les boussoles en panne", "Le GPS dit tout droit 900 km", "Interdit de tourner"],
    },
]
