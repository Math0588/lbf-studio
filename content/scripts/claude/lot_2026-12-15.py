# Format court « Si X était maire » : Durif (la fin du Wi-Fi à l'école), Riner (candidat qui n'exclut pas les JO
# de 2028), Marine Le Pen (« Macron n'a plus la légitimité » pour signer, Mayotte, 13 décembre).

SRC_75 = "https://www.75secondes.fr/actualites/science-cosmique-robotique-et-fin-du-wi-fi-changent-lecole-selon-durif"
SRC_RINER = ("https://lcp.fr/actualites/le-judoka-teddy-riner-annonce-sa-candidature-a-l-election-presidentielle-de-"
             "2027-444920")
# 2e source Riner : https://www.brut.media/fr/articles/presidentielle-teddy-riner-annonce-sa-candidature
SRC_LEPEN = ("https://www.dhnet.be/dernieres-depeches/2026/12/13/budget-ue-le-pen-reaffirme-que-macron-na-plus-la-"
             "legitimite-pour-signer-un-accord-2AYJNE6IAFEOZJ2WNSJ6R6AWUE/")
# 2e source Le Pen : https://n1info.rs/svet/le-pen-makron-vise-nema-legitimitet/

EPISODES = [
    {
        "id": "dfv-v103", "format": "court", "city": "durifville", "titre": "Fin du Wi-Fi",
        "mot_gag": "Wi-Fi", "tenue": "casque_vr",
        "partage": "ton pote qui panique dès qu'il n'a plus de Wi-Fi",
        "ouvertures": ["Si Durif était maire", "Douze mille casques en panne", "Le vaisseau sans réseau"],
        "situation": "Si Durif était maire, le Wi-Fi serait interdit partout ; la ville perd ses casques, ses GPS, "
                     "et le maire ne peut même plus appeler son vaisseau.",
        "buzz": "Le programme de Sylvain Durif pour l'école : science cosmique, robotique et fin du Wi-Fi.",
        "sujet": {"fait": "Pourquoi ? Dans son programme pour l'école : la fin du Wi-Fi.", "source": SRC_75},
        "lignes": [
            L("Si Durif était maire, le Wi-Fi serait interdit. Partout.", "drone", ["mairie", "tribune"],
              maire=("arms_up", "fier", "micro"), foule=("cross_arms", "choque"), gags=["panneau:WI-FI INTERDIT"]),
            L("Pourquoi ? Dans son programme pour l'école : la fin du Wi-Fi.", "dolly_in", ["tribune", "screen"],
              fait=True, ecran="FIN DU WI-FI", maire=("point", "fier", "micro")),
            L("Résultat : douze mille casques de réalité virtuelle. Plus aucun ne marche.", "street_dolly",
              ["road", "shop"], foule=("shrug", "blase"), carte=("compteur", "CASQUES MORTS : 12 000")),
            L("Le chauffeur de bus perd son GPS. Trois tours de ville.", "street_dolly", ["road", "car"],
              perso=("facepalm", "fatigue"), carte=("compteur", "TOURS DE VILLE : 3")),
            L("Pire : la boulangère prend les commandes par télégramme.", "closeup", ["shop"],
              perso=("shrug", "choque"), carte=("compteur", "TÉLÉGRAMMES : 400")),
            L("Le prof enseigne la science cosmique. Interro sur les ovnis vendredi.", "closeup", ["building"],
              perso=("point", "fier"), carte=("compteur", "INTERRO : OVNIS")),
            L("Puis le maire veut appeler un vaisseau. Par visio.", "dolly_in", ["tribune", "mairie"],
              maire=("arms_up", "fier", "micro"), gags=["affiche:APPEL COSMIQUE"]),
            L("Mais sa loi l'interdit : pas de Wi-Fi, pas de visio.", "closeup", ["mairie"],
              maire=("facepalm", "choque"), carte=("loi", "WI-FI INTERDIT")),
            L("Le vaisseau ne reçoit rien. Il atterrit au hasard. Sur la mairie.", "orbit",
              ["mairie", "building"], foule=("point", "choque"), carte=("compteur", "MESSAGE REÇU : 0")),
            L("La mairie explose. Le maire cherche encore du réseau.", "orbit", ["mairie", "fountain"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "rnv-v102", "format": "court", "city": "rinerville", "titre": "Président et judoka",
        "mot_gag": "judo", "tenue": "baskets",
        "partage": "ton pote qui veut toujours faire deux trucs en même temps",
        "ouvertures": ["Si Teddy Riner était maire", "Toutes les disputes au judo", "Ippon en plein conseil"],
        "situation": "Si Teddy Riner était maire, chaque dispute se réglerait au judo ; quand l'opposition conteste "
                     "son départ aux JO, sa propre loi le fait projeter par-dessus la mairie.",
        "buzz": "Candidat à la présidentielle, Teddy Riner n'exclut pas de disputer les JO de Los Angeles 2028.",
        "sujet": {"fait": "Pourquoi ? Candidat à l'Élysée, il n'exclut pas de disputer les JO de 2028.",
                  "source": SRC_RINER},
        "lignes": [
            L("Si Teddy Riner était maire, chaque dispute se réglerait au judo.", "drone", ["mairie", "tribune"],
              maire=("arms_up", "fier", "micro"), foule=("arms_up", "content"),
              gags=["panneau:LES DISPUTES : AU JUDO"]),
            L("Pourquoi ? Candidat à l'Élysée, il n'exclut pas de disputer les JO de 2028.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="JO 2028 ? PAS EXCLU", maire=("point", "fier", "micro")),
            L("Résultat : douze mille judokas. En baskets.", "street_dolly", ["road", "shop"],
              foule=("cross_arms", "fier"), carte=("compteur", "JUDOKAS : 12 000")),
            L("Un retard de bus ? Le chauffeur se fait projeter par ses passagers.", "street_dolly",
              ["road", "car"], perso=("facepalm", "choque"), carte=("compteur", "CHAUFFEURS PROJETÉS : 14")),
            L("Pire : la boulangère gagne chaque dispute. La dernière baguette, c'est ippon.", "closeup", ["shop"],
              perso=("arms_up", "fier"), carte=("compteur", "IPPON : 1 BAGUETTE")),
            L("Le prof rend les copies. Un zéro ? L'élève le met au tapis.", "closeup", ["building"],
              perso=("shrug", "choque"), carte=("compteur", "PROFS AU TAPIS : 31")),
            L("Puis le maire part aux JO de Los Angeles. En plein conseil municipal.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:LOS ANGELES 2028"]),
            L("L'opposition conteste. Sa loi est claire : la dispute se règle au judo.", "closeup", ["tribune"],
              maire=("shrug", "choque"), carte=("loi", "LES DISPUTES : AU JUDO")),
            L("Le chef de l'opposition, un petit comptable, le projette. Ippon.", "orbit", ["tribune", "mairie"],
              maire=("arms_up", "choque"), action="envol"),
            L("Le maire retombe dans la fontaine. Qui explose.", "orbit", ["fountain", "building"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "mrv-v102", "format": "court", "city": "marineville", "titre": "Plus de légitimité",
        "mot_gag": "légitimité", "tenue": "couronne",
        "partage": "ton pote qui ne fait plus rien la veille des vacances",
        "ouvertures": ["Si Marine Le Pen était maire", "Qui s'en va ne signe rien", "Le stylo refuse d'écrire"],
        "situation": "Si Marine Le Pen était maire, qui s'en va bientôt perdrait toute légitimité ; la ville "
                     "s'arrête avant chaque départ, et le maire en fin de mandat ne peut plus rien signer.",
        "buzz": "À Mayotte, Marine Le Pen réaffirme que Macron « n'a plus la légitimité » pour signer un accord sur "
                "le budget européen.",
        "sujet": {"fait": "Pourquoi ? Pour elle, Macron n'a plus la légitimité pour signer un accord européen.",
                  "source": SRC_LEPEN},
        "lignes": [
            L("Si Marine Le Pen était maire, qui s'en va perdrait toute légitimité.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:QUI S'EN VA NE SIGNE RIEN"]),
            L("Pourquoi ? Pour elle, Macron n'a plus la légitimité pour signer un accord européen.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="PLUS DE LÉGITIMITÉ", maire=("point", "fier", "micro")),
            L("Résultat : le chauffeur finit à midi. Dès onze heures, plus d'arrêts.", "street_dolly",
              ["road", "car"], perso=("shrug", "blase"), carte=("compteur", "ARRÊTS : ANNULÉS")),
            L("La boulangère ferme à dix-neuf heures. Dès dix-huit, plus de monnaie.", "closeup", ["shop"],
              perso=("cross_arms", "fier"), carte=("compteur", "MONNAIE RENDUE : 0 €")),
            L("Pire : en juin, le prof perd sa légitimité. Bac sans notes.", "closeup", ["building"],
              perso=("shrug", "content"), carte=("compteur", "NOTES DU BAC : 0")),
            L("Le flic part en vacances lundi. Vendredi, il laisse filer les voleurs.", "street_dolly",
              ["road", "shop"], perso=("shrug", "blase"), carte=("compteur", "VOLEURS LIBRES : 312")),
            L("Puis le maire arrive en fin de mandat. Dernier décret à signer.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:MANDAT : DERNIER JOUR"]),
            L("Mais sa loi l'interdit : qui s'en va n'a plus aucune légitimité.", "closeup", ["mairie"],
              maire=("facepalm", "choque"), carte=("loi", "QUI S'EN VA NE SIGNE RIEN")),
            L("Son stylo refuse d'écrire. On lui retire sa couronne.", "closeup", ["tribune"],
              maire=("shrug", "choque"), carte=("compteur", "SIGNATURES : 0")),
            L("Le stylo tombe dans la fontaine. Qui explose.", "orbit", ["fountain", "building"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
