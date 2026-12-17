# Format court « Si X était maire » : Lisnard (« 500 promesses de parrainage »), Durif (candidature annoncée en
# vidéo Instagram le 23 août), Mélenchon (LFI doit « impérativement élargir » sa base, meeting du Havre, 5 décembre).

# À revérifier avant publication : l'URL RCF vient d'un résumé de recherche (fin peut-être tronquée).
SRC_RCF = ("https://www.rcf.fr/articles/actualite/david-lisnard-assure-avoir-deja-recueilli-500-promesses-de-"
           "parrainage-en-vue-de")
SRC_DURIF = "https://www.letribunaldunet.fr/politique/sylvain-durif-grand-monarque-candidat-presidentielle-2027.html"
# 2e source Durif : https://www.sudradio.fr/politique/qui-est-ce-sylvain-durif-le-christ-cosmique-candidat-a-la-presidentielle-2027
SRC_DHNET = ("https://www.dhnet.be/dernieres-depeches/2026/12/05/elections-presidentielle-en-france-lfi-doit-"
             "imperativement-elargir-sa-base-electorale-lance-melenchon-en-meeting-T3WZ6ZP3JVGXFAZMCJOQTGSQFI/")
# 2e source Mélenchon : https://www.lagazettefrance.fr/article/presidentielle-lfi-doit-imperativement-elargir-sa-base-electorale-lance-melenchon-en-meeting

EPISODES = [
    {
        "id": "lsv-v103", "format": "court", "city": "lisnardville", "titre": "500 promesses",
        "mot_gag": "promesse", "tenue": "cravate",
        "partage": "ton pote qui dit « je te rembourse lundi »",
        "ouvertures": ["Si Lisnard était maire", "On paie en promesses", "Caisse : 0 €"],
        "situation": "Si Lisnard était maire, on paierait tout avec des promesses ; la ville tourne à crédit, puis "
                     "le maire veut une baguette et on la lui promet.",
        "buzz": "David Lisnard assure avoir déjà recueilli 500 promesses de parrainage pour la présidentielle.",
        "sujet": {"fait": "Pourquoi ? Il assure avoir déjà recueilli 500 promesses de parrainage.",
                  "source": SRC_RCF},
        "lignes": [
            L("Si Lisnard était maire, on paierait tout avec des promesses.", "drone", ["mairie", "tribune"],
              maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:ON PAIE EN PROMESSES"]),
            L("Pourquoi ? Il assure avoir déjà recueilli 500 promesses de parrainage.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="500 PROMESSES", maire=("arms_up", "fier", "micro")),
            L("Résultat : la boulangère reçoit douze promesses. Et zéro euro.", "closeup", ["shop"],
              perso=("shrug", "choque"), carte=("compteur", "CAISSE : 0 €")),
            L("Le chauffeur promet de partir à l'heure. Le bus ne part jamais.", "street_dolly",
              ["road", "car"], perso=("shrug", "content"), carte=("compteur", "BUS PARTIS : 0")),
            L("Pire : le prof note en promesses. Toute la classe aura vingt. Un jour.", "closeup",
              ["building"], perso=("arms_up", "content"), carte=("compteur", "NOTES : 20 PROMIS")),
            L("Toute la ville vit à crédit : douze mille promesses par jour.", "orbit", ["road", "shop"],
              foule=("arms_up", "content"), carte=("compteur", "PROMESSES : 12 000")),
            L("Puis le maire a faim. Il veut une baguette. Avec de vrais euros.", "dolly_in",
              ["shop", "mairie"], maire=("point", "fier"), gags=["affiche:PAIEMENT EN EUROS"]),
            L("Mais sa loi est claire : la boulangère lui fait une promesse.", "closeup", ["shop"],
              maire=("facepalm", "choque"), carte=("loi", "ON PAIE EN PROMESSES")),
            L("Il attend sa baguette promise devant la vitrine. Trois semaines.", "closeup", ["shop"],
              maire=("cross_arms", "blase"), carte=("compteur", "ATTENTE : 21 JOURS")),
            L("Il tape sur la caisse. Pleine de promesses, elle explose.", "orbit", ["shop", "road"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "dfv-v104", "format": "court", "city": "durifville", "titre": "Annoncé en vidéo",
        "mot_gag": "vidéo", "tenue": "lunettes_soleil",
        "partage": "ton pote qui annonce tout en story",
        "ouvertures": ["Si Durif était maire", "Tout s'annonce en vidéo", "Vues : 0"],
        "situation": "Si Durif était maire, tout devrait s'annoncer en vidéo ; toute la ville filme, plus personne "
                     "ne regarde, et la grande annonce du maire fait zéro vue.",
        "buzz": "Le 23 août, Sylvain Durif annonce sa candidature à la présidentielle dans une vidéo Instagram, "
                "en « Grand Monarque ».",
        "sujet": {"fait": "Pourquoi ? Le 23 août, il annonce sa candidature dans une vidéo Instagram.",
                  "source": SRC_DURIF},
        "lignes": [
            L("Si Durif était maire, tout devrait s'annoncer en vidéo.", "drone", ["mairie", "tribune"],
              maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:TOUT EN VIDÉO"]),
            L("Pourquoi ? Le 23 août, il annonce sa candidature dans une vidéo Instagram.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="CANDIDAT EN VIDÉO", maire=("arms_up", "fier", "micro")),
            L("Résultat : le chauffeur annonce le départ en vidéo. Le bus part vide.", "street_dolly",
              ["road", "car"], perso=("shrug", "choque"), carte=("compteur", "PASSAGERS : 0")),
            L("La boulangère filme chaque croissant. Douze minutes de vidéo par croissant.", "closeup",
              ["shop"], perso=("arms_up", "fier"), carte=("compteur", "CROISSANTS VENDUS : 3")),
            L("Pire : le prof fait cours en vidéo. Les élèves regardent en accéléré.", "closeup",
              ["building"], perso=("facepalm", "fatigue"), carte=("compteur", "VITESSE : X2")),
            L("Toute la ville filme. Plus personne ne regarde les vidéos des autres.", "orbit",
              ["road", "shop"], foule=("arms_up", "content"), carte=("compteur", "VIDÉOS : 12 000")),
            L("Puis le maire annonce sa grande victoire. Lunettes noires, musique épique.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:GRANDE ANNONCE"]),
            L("Mais toute la ville est occupée à filmer. Sa vidéo fait zéro vue.", "closeup", ["mairie"],
              maire=("facepalm", "choque"), carte=("compteur", "VUES : 0")),
            L("Il s'accroche à un drone pour filmer d'en haut. Le drone l'emporte.", "orbit",
              ["mairie", "road"], maire=("arms_up", "choque"), action="envol"),
            L("Le drone percute la mairie. Qui explose. Enfin, douze mille vues.", "orbit",
              ["mairie", "building"], foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "mlv-v102", "format": "court", "city": "melenchonville", "titre": "Impérativement élargir",
        "mot_gag": "élargir", "tenue": "haut_de_forme",
        "partage": "ton pote qui rajoute des chaises jusque dans le couloir",
        "ouvertures": ["Si Mélenchon était maire", "Tout élargir, impérativement", "Public : à 2 km"],
        "situation": "Si Mélenchon était maire, il faudrait tout élargir ; la ville déborde, et sa tribune devient "
                     "si large que son public est à deux kilomètres.",
        "buzz": "En meeting au Havre (5 décembre), Jean-Luc Mélenchon : LFI doit « impérativement élargir » sa "
                "base électorale.",
        "sujet": {"fait": "Pourquoi ? Au Havre, il dit que LFI doit « impérativement élargir » sa base.",
                  "source": SRC_DHNET},
        "lignes": [
            L("Si Mélenchon était maire, il faudrait tout élargir. Impérativement.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:ON ÉLARGIT TOUT"]),
            L("Pourquoi ? Au Havre, il dit que LFI doit « impérativement élargir » sa base.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="IMPÉRATIVEMENT ÉLARGIR", maire=("arms_up", "fier", "micro")),
            L("Résultat : il faut élargir la rue. Elle traverse la boulangerie.", "street_dolly",
              ["road", "shop"], foule=("facepalm", "choque"), carte=("compteur", "RUE : 80 MÈTRES")),
            L("Le bus est élargi. Il ne passe plus sous aucun pont.", "street_dolly",
              ["road", "car"], perso=("shrug", "choque"), carte=("compteur", "PONTS PASSÉS : 0")),
            L("Pire : la boulangère doit élargir sa baguette. Elle ne passe plus la porte.", "closeup",
              ["shop"], perso=("facepalm", "fatigue"), carte=("compteur", "BAGUETTE : 3 MÈTRES")),
            L("Le prof élargit son tableau. Il faut un bus pour l'effacer.", "closeup", ["building"],
              perso=("shrug", "fatigue"), carte=("compteur", "TABLEAU : 1 KM")),
            L("Puis le maire veut un meeting. Sur une tribune élargie, impérativement.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:ÉLARGIR !"]),
            L("Mais la tribune est si large que son public est à deux kilomètres.", "closeup", ["tribune"],
              maire=("shrug", "choque", "micro"), carte=("compteur", "PUBLIC : À 2 KM")),
            L("Il court rejoindre son public. Trois heures après, il court encore.", "street_dolly",
              ["road", "tribune"], maire=("arms_up", "choque"), action="fuite"),
            L("Il élargit encore la tribune. Elle pousse la mairie. Qui explose.", "orbit",
              ["tribune", "mairie"], foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
