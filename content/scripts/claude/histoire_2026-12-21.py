# Format « histoire » — lot du 21/12 (routine quotidienne) : Bardellaville p.1, Macronville p.1, Lisnardville p.2.
# Trames : enquete, journal, journee. Fins : image, question, rappel. Aucune explosion.
SRC_BARD = "https://www.france24.com/fr/france/20261024-jordan-bardella-r%C3%A9%C3%A9lu-pr%C3%A9sident-du-rn-avec-98-98-des-voix"
# 2e source : https://echosplus.com/2026/10/25/congres-du-rn-jordan-bardella-reconduit-a-la-presidence-avec-9898-des-voix/
SRC_NOEL = ("https://www.boursorama.com/actualite-economique/actualites/macron-attendu-au-liban-pour-feter-noel-avec-"
            "les-troupes-aa4261f952b90778aa47d89d2173232e")
# 2e source : https://fr.news.yahoo.com/sport/emmanuel-macron-passera-dernier-no%C3%ABl-211254961.html
SRC_PRIMAIRE = ("https://www.dhnet.be/dernieres-depeches/2026/10/12/apres-une-primaire-reussie-les-choses-serieuses-"
                "commencent-pour-glucksmann-CTT2OEXMSRHHHPXJTOLDMSYU4M/")
# 2e source : https://lcp.fr/actualites/gagner-en-2027-raphael-glucksmann-lance-sa-campagne-et-veut-ramener-la-gauche-au-pouvoir
SRC_CAND = ("https://www.lalibre.be/international/europe/2026/05/03/jean-luc-melenchon-officialise-sa-candidature-a-la-"
            "presidentielle-2027-62WVGQMVUREGHCOMM2PKZ2DE7M/")
# 2e source : https://lcp.fr/actualites/presidentielle-jean-luc-melenchon-officialise-sa-candidature-pour-2027-435851
SRC_ANTIDOTE = ("https://www.dhnet.be/dernieres-depeches/2026/12/10/presidentielle-lisnard-se-pose-en-meilleur-"
                "antidote-contre-les-extremes-CWOOO44Z6VC3PLZAMNIKGGB6RY/")
# 2e source : https://lcp.fr/actualites/presidentielle-2027-retraites-immigration-sante-que-propose-david-lisnard-446793

BARD = {"fait": "Le 24 octobre 2026, seul candidat, Jordan Bardella est réélu président du Rassemblement national "
                "avec 98,98 % des voix.",
        "source": SRC_BARD,
        "repere": "24/10/2026 : Jordan Bardella, seul candidat, réélu président du RN avec 98,98 % des voix"}

EPISODES = [
    {
        "city": "bardellaville", "serie": "Bardellaville", "partie": 1, "titre": "Les 1,02 %",
        "trame": "enquete", "fin": "image", "rival": "glucksmannville",
        "question": "Et toi, à partir de quel score tu arrêterais de recompter ?",
        "faits": {
            "bard": BARD,
            "primaire": {"fait": "En octobre 2026, Raphaël Glucksmann gagne sa primaire avec plus de 66 % des voix.",
                         "source": SRC_PRIMAIRE,
                         "repere": "Octobre 2026 : Raphaël Glucksmann gagne sa primaire avec plus de 66 % des voix"},
        },
        "lignes": [
            H("À Bardellaville, le maire a un score parfait. Presque. Il manque 1,02 %.",
              "objet:trophee", params={"texte": "98,98 %"}),
            H("Le vrai chiffre : le 24 octobre, seul candidat, il est réélu président du RN avec 98,98 %.",
              "fait", fait="bard",
              panneau={"titre": "24 OCTOBRE 2026", "lignes": ["RÉÉLU PRÉSIDENT DU RN", "SEUL CANDIDAT"],
                       "chiffre": "98,98 %"}),
            H("Depuis, une seule question occupe la mairie : où sont passés les 1,02 % ?", "maire", visage="choque"),
            H("Une enquête officielle est ouverte. Un tableau, des flèches, et beaucoup de points d'interrogation.",
              "objet:tableau", params={"lignes": ["ENQUÊTE : 1,02 %"]}),
            H("Premier suspect : le boulanger. Il a vendu 1,02 % de croissants en moins ce jour-là.",
              "lieu:boulangerie"),
            H("Il jure qu'il n'y est pour rien.", "perso", bulle="J'AI FAIT DES CROISSANTS, C'EST TOUT !",
              visage="choque"),
            H("La mairie appelle alors chaque habitant, un par un. Personne n'avoue.",
              "objet:telephone", params={"lignes": ["ALLÔ ?", "VOUS ÊTES", "LES 1,02 % ?"]}),
            H("Trois heures du matin. L'enquête piétine. On recompte à la main, pour la sixième fois.",
              "objet:horloge", params={"heure": "03:00"}),
            H("Pendant ce temps, dans la ville d'à côté, on fait la fête pour beaucoup moins.", "rival",
              visage="content"),
            H("Le vrai chiffre : en octobre, Raphaël Glucksmann gagne sa primaire avec plus de 66 % des voix.",
              "fait", fait="primaire",
              panneau={"titre": "OCTOBRE 2026", "lignes": ["GLUCKSMANN", "PRIMAIRE GAGNÉE"], "chiffre": "+ DE 66 %",
                       "detail": "DES VOIX"}),
            H("À Bardellaville, personne ne comprend. Ils dansent avec un tiers qui manque ?",
              "perso", bulle="ET LE TIERS QUI MANQUE ?", visage="choque"),
            H("Dernière idée : toute la ville sur la place, et on compte les mains levées.",
              "foule", ecran="TOUS À 100 %"),
            H("Résultat du comptage : 98,98 %. Encore.", "objet:tableau", params={"lignes": ["98,98 %"]}),
            H("Le soir, le trophée de la mairie trône sur la cheminée. Il lui manque toujours un petit coin.",
              "objet:trophee", params={"texte": "98,98 %"}),
            H("Et toi, à partir de quel score tu arrêterais de recompter ?", "ville"),
        ],
        "ouvertures": ["Le maire cherche les 1,02 %", "Une enquête pour 1,02 %", "Recompté six fois"],
    },
    {
        "city": "macronville", "serie": "Macronville", "partie": 1, "titre": "Le dernier Noël",
        "trame": "journal", "fin": "question", "rival": "melenchonville",
        "question": "Et toi, si c'était ton dernier Noël quelque part, tu garderais quoi en souvenir ?",
        "faits": {
            "noel": {"fait": "Selon l'AFP, Emmanuel Macron passe Noël 2026 au Liban auprès des soldats français "
                             "de la Finul, son dernier Noël de président.",
                     "source": SRC_NOEL,
                     "repere": "Noël 2026 : selon l'AFP, Emmanuel Macron passe son dernier Noël de président auprès "
                               "des soldats français au Liban"},
            "cand": {"fait": "Le 3 mai 2026 sur TF1, Jean-Luc Mélenchon annonce sa 4e candidature à la présidentielle, "
                             "après 2012, 2017 et 2022.",
                     "source": SRC_CAND,
                     "repere": "03/05/2026, TF1 : Jean-Luc Mélenchon annonce sa 4e candidature (après 2012, 2017 et 2022)"},
        },
        "lignes": [
            H("À Macronville, c'est le dernier Noël du mandat. Alors tout porte une étiquette : « le dernier ».",
              "objet:calendrier", params={"jour": "24", "mois": "DÉCEMBRE", "annee": "2026"}),
            H("Le vrai repère : selon l'AFP, il passe Noël au Liban, auprès des soldats français.",
              "fait", fait="noel",
              panneau={"titre": "NOËL 2026", "lignes": ["AU LIBAN", "AUPRÈS DES SOLDATS", "FRANÇAIS"],
                       "detail": "DERNIER NOËL DE PRÉSIDENT"}),
            H("Huit heures. Le sapin de la place arrive, avec son étiquette : le dernier.", "lieu:place"),
            H("Midi. À la boulangerie, la dernière bûche du mandat est mise aux enchères.",
              "lieu:boulangerie", bulle="LA DERNIÈRE BÛCHE ! QUI DIT MIEUX ?"),
            H("Elle part à deux mille euros. Personne ne sait pourquoi. C'est la dernière.",
              "objet:billets", params={"texte": "2 000 €"}),
            H("Quatorze heures. À la mairie, on commence déjà les cartons. Le déménagement, c'est pour mai.",
              "objet:cartons", params={"texte": "MAI 2027"}),
            H("Un habitant pose la grande question du jour.", "perso", bulle="ON GARDE LE SAPIN ?", visage="choque"),
            H("Dix-huit heures. Le maire envoie ses vœux en vidéo. Ils durent quarante minutes.",
              "lieu:plateau_tv", ecran="VŒUX : 40 MIN"),
            H("Pendant ce temps, dans la ville d'à côté, personne ne parle de dernier Noël. Au contraire.", "rival",
              visage="fier"),
            H("Le vrai repère : le 3 mai, sur TF1, leur candidat s'annonce pour la quatrième fois.",
              "fait", fait="cand",
              panneau={"titre": "3 MAI 2026 · TF1", "lignes": ["MÉLENCHON CANDIDAT", "4E CANDIDATURE"],
                       "detail": "APRÈS 2012, 2017, 2022"}),
            H("À Macronville, on fait le calcul : eux en sont à quatre, nous à un dernier.",
              "perso", bulle="ET NOUS, ON A DROIT À QUOI ?", visage="fatigue"),
            H("Minuit moins une. Toute la ville attend le dernier coup de minuit du mandat.",
              "objet:horloge", params={"heure": "23:59"}),
            H("Au douzième coup, la foule réclame encore un Noël. Comme à la fin d'un concert.",
              "foule", ecran="ENCORE UN !"),
            H("Et toi, si c'était ton dernier Noël quelque part, tu garderais quoi en souvenir ?", "ville"),
        ],
        "ouvertures": ["Le dernier Noël du maire", "La dernière bûche à 2 000 €", "Tout est le dernier"],
    },
    {
        "city": "lisnardville", "serie": "Lisnardville", "partie": 2, "titre": "Ticket 4012",
        "trame": "journee", "fin": "rappel", "rival": "bardellaville",
        "question": "Et toi, pour un seul guichet, tu attendrais combien de temps ?",
        "faits": {
            "antidote": {"fait": "Le 10 décembre 2026 sur France 2, David Lisnard se pose en « meilleur antidote » "
                                 "contre les extrêmes.",
                         "source": SRC_ANTIDOTE,
                         "repere": "10/12/2026, France 2 : David Lisnard se pose en « meilleur antidote » contre les extrêmes"},
            "bard": BARD,
        },
        "lignes": [
            H("À Lisnardville, il ne reste qu'un seul guichet. La file d'attente traverse toute la ville.",
              "lieu:guichet", ecran="GUICHET UNIQUE"),
            H("Sept heures. Un habitant prend son ticket, plein d'espoir.", "perso", bulle="J'AI LE TICKET 4012 !",
              visage="content"),
            H("Dix heures. Il a avancé de trois mètres. Il reste presque trois kilomètres.",
              "objet:horloge", params={"heure": "10:00", "vite": True}),
            H("Midi. La file passe devant chez lui. Son voisin lui tend un café par la fenêtre.", "lieu:rue"),
            H("Vrai repère : le 10 décembre, sur France 2, Lisnard se pose en « meilleur antidote » contre les extrêmes.",
              "fait", fait="antidote",
              panneau={"titre": "10 DÉCEMBRE 2026", "lignes": ["SUR FRANCE 2", "« MEILLEUR ANTIDOTE »",
                                                              "CONTRE LES EXTRÊMES"]}),
            H("Ici, les extrêmes, on connaît : le guichet à un bout, la file à l'autre.",
              "objet:tableau", params={"lignes": ["GUICHET ICI", "FIN DE LA FILE : 3 KM"]}),
            H("Quinze heures. Le maire passe en voiture et salue la file. La file fait la ola.", "maire",
              visage="content"),
            H("Pendant ce temps, dans la ville d'à côté, aucune file : il n'y avait qu'un seul candidat.", "rival",
              visage="fier"),
            H("Le vrai chiffre : le 24 octobre, seul candidat, Jordan Bardella est réélu président du RN avec 98,98 %.",
              "fait", fait="bard",
              panneau={"titre": "24 OCTOBRE 2026", "lignes": ["RÉÉLU PRÉSIDENT DU RN", "SEUL CANDIDAT"],
                       "chiffre": "98,98 %"}),
            H("Dans la file, on refait les comptes. Au rythme actuel, son tour arrive en 2027.",
              "perso", bulle="MON TOUR ? EN 2027 !", visage="fatigue"),
            H("Dix-neuf heures moins une. Il arrive enfin devant le guichet, ticket à la main.",
              "objet:horloge", params={"heure": "18:59"}),
            H("Le rideau tombe. L'agent sourit et lui tend un ticket pour demain.", "lieu:guichet", ecran="FERMÉ"),
            H("Il regarde le numéro. 4012. Encore.", "perso", bulle="ENCORE 4012 ?!", visage="choque"),
            H("Et toi, pour un seul guichet, tu attendrais combien de temps ?", "ville"),
        ],
        "ouvertures": ["Ticket 4012", "Une file de 3 km pour un guichet", "Son tour arrive en 2027"],
    },
]
