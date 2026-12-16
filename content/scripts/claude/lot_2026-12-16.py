# Format court « Si X était maire » : Bardella (la pique à Mbappé), Glucksmann (« si la France tombe, toute
# l'Europe tombera », meeting du 6 décembre), Zemmour (« C'est ma dernière campagne »).

SRC_LAVENIR = ("https://www.lavenir.net/sports/football/2026/05/13/bardella-repond-a-mbappe-apres-sa-prise-de-"
               "position-sur-la-montee-de-lextreme-droite-en-france-je-sais-ce-qui-arrive-lorsquil-quitte-le-psg-"
               "NJRNYSEVJNGQZNIKVZI634D5OE/")
# 2e source Bardella : https://www.europe1.fr/politique/kylian-mbappe-quitte-le-psg-le-club-gagne-la-ligue-des-champions-jordan-bardella-repond-a-la-star-des-bleus-apres-ses-critiques-du-rn-934142
SRC_TOUTELEUROPE = ("https://www.touteleurope.eu/vie-politique-des-etats-membres/programmes-de-la-presidentielle-2027-"
                    "l-europe-puissante-de-raphael-glucksmann/")
# 2e source Glucksmann : https://fr.timesofisrael.com/glucksmann-promet-un-chemin-pour-eviter-un-second-tour-suicidaire-entre-rn-et-lfi/
SRC_ZEMMOUR = "https://www.lagazettefrance.fr/article/presidentielle-c-est-ma-derniere-campagne-annonce-zemmour"

EPISODES = [
    {
        "id": "bdv-v102", "format": "court", "city": "bardellaville", "titre": "Quand il part, on gagne",
        "mot_gag": "quitte", "tenue": "baskets",
        "partage": "ton pote qui dit « bon débarras » dès que quelqu'un part",
        "ouvertures": ["Si Bardella était maire", "Tu critiques ? Tu pars", "Habitants : 1"],
        "situation": "Si Bardella était maire, qui critique la ville devrait la quitter ; la ville se vide, le maire "
                     "la trouve nulle, et sa propre loi le met dehors.",
        "buzz": "Critiqué par Kylian Mbappé, Jordan Bardella répond : « Je sais ce qui arrive lorsqu'il quitte le PSG ».",
        "sujet": {"fait": "Pourquoi ? À Mbappé, il répond :",
                  "citation": "Je sais ce qui arrive lorsqu'il quitte le PSG", "source": SRC_LAVENIR},
        "lignes": [
            L("Si Bardella était maire, qui critique la ville devrait la quitter.", "drone", ["mairie", "tribune"],
              maire=("point", "fier", "micro"), foule=("cross_arms", "choque"),
              gags=["panneau:TU CRITIQUES ? TU PARS"]),
            L("Pourquoi ? À Mbappé, il répond : « Je sais ce qui arrive lorsqu'il quitte le PSG »", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="JE SAIS CE QUI ARRIVE", maire=("point", "fier", "micro")),
            L("Résultat : un passager râle contre le bus. Il quitte la ville.", "street_dolly",
              ["road", "car"], perso=("shrug", "choque"), carte=("compteur", "HABITANTS : 11 999")),
            L("Tout le bus part. Le bus arrive enfin à l'heure.", "street_dolly",
              ["road", "car"], foule=("shrug", "content"), carte=("compteur", "BUS À L'HEURE : 1")),
            L("Pire : la classe critique les devoirs. Elle part. Moyenne : vingt.", "closeup",
              ["building"], perso=("shrug", "content"), carte=("compteur", "MOYENNE : 20 / 20")),
            L("La boulangère critique sa baguette. Elle quitte sa boulangerie.", "closeup",
              ["shop"], perso=("facepalm", "choque"), carte=("compteur", "BOULANGERIES : 0")),
            L("Puis le maire voit la ville vide : « Elle est nulle. »", "dolly_in",
              ["tribune", "mairie"], maire=("facepalm", "blase", "micro"), carte=("compteur", "HABITANTS : 1")),
            L("Mais sa loi est claire : il a critiqué. Il doit quitter la ville.", "closeup", ["mairie"],
              maire=("shrug", "choque"), carte=("loi", "TU CRITIQUES ? TU PARS")),
            L("Il quitte la ville en courant. Personne pour lui dire adieu.", "street_dolly",
              ["road", "mairie"], maire=("arms_up", "choque"), action="fuite"),
            L("Le lendemain, la ville gagne la Ligue des champions. Le stade explose.", "orbit",
              ["ground", "building"], foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "glv-v103", "format": "court", "city": "glucksmannville", "titre": "L'effet domino",
        "mot_gag": "tombe", "tenue": "cravate",
        "partage": "ton pote qui entraîne tout le monde dans ses galères",
        "ouvertures": ["Si Glucksmann était maire", "Un tombe, tous tombent", "Douze mille chutes"],
        "situation": "Si Glucksmann était maire, quand un habitant tombe, toute la ville tombe ; le maire fait un "
                     "discours sur l'équilibre, debout sur une chaise.",
        "buzz": "À son premier meeting (6 décembre), Raphaël Glucksmann : si la France tombe en 2027, toute "
                "l'Europe tombera.",
        "sujet": {"fait": "Pourquoi ? Pour lui, si la France tombe en 2027, toute l'Europe tombera.",
                  "source": SRC_TOUTELEUROPE},
        "lignes": [
            L("Si Glucksmann était maire, quand un habitant tombe, toute la ville tombe.", "drone",
              ["mairie", "tribune"], maire=("arms_up", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:UN TOMBE, TOUS TOMBENT"]),
            L("Pourquoi ? Pour lui, si la France tombe en 2027, toute l'Europe tombera.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="LA FRANCE TOMBE ?", maire=("point", "fier", "micro")),
            L("Résultat : un passant glisse sur une peau de banane. Douze mille chutes.", "street_dolly",
              ["road", "shop"], foule=("facepalm", "choque"), carte=("compteur", "CHUTES : 12 000")),
            L("Le bus freine. Tous les passagers tombent. Et toute la rue.", "street_dolly",
              ["road", "car"], perso=("facepalm", "choque"), carte=("compteur", "PASSAGERS AU SOL : 40")),
            L("Pire : la boulangère trébuche. Toutes les baguettes de la ville tombent.", "closeup", ["shop"],
              perso=("shrug", "choque"), carte=("compteur", "BAGUETTES AU SOL : 3 000")),
            L("Un élève tombe de sa chaise. Toute l'école suit.", "closeup", ["building"],
              perso=("facepalm", "fatigue"), carte=("compteur", "ÉLÈVES AU SOL : 800")),
            L("Puis le maire fait un grand discours sur l'équilibre. Debout sur une chaise.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:TENEZ BON"]),
            L("Mais sa chaise penche. Et sa loi est formelle : s'il tombe, tout tombe.", "closeup", ["tribune"],
              maire=("shrug", "choque"), carte=("loi", "UN TOMBE, TOUS TOMBENT")),
            L("Il tombe. Douze mille habitants tombent. Puis la statue.", "orbit", ["mairie", "road"],
              maire=("arms_up", "choque"), action="chute"),
            L("La statue tombe sur la fontaine. Qui explose.", "orbit", ["fountain", "building"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "zmv-v103", "format": "court", "city": "zemmourville", "titre": "Ma dernière campagne",
        "mot_gag": "dernière", "tenue": "lunettes_soleil",
        "partage": "ton pote qui dit « dernier verre » depuis trois heures",
        "ouvertures": ["Si Zemmour était maire", "Tout, une dernière fois", "Le micro déjà utilisé"],
        "situation": "Si Zemmour était maire, tout ne se ferait qu'une fois, la dernière ; la ville part en "
                     "tournée d'adieux, et le maire ne peut plus faire son discours.",
        "buzz": "Éric Zemmour annonce que la présidentielle 2027 sera « sa dernière campagne ».",
        "sujet": {"fait": "Pourquoi ? Candidat pour 2027, il annonce :", "citation": "C'est ma dernière campagne",
                  "source": SRC_ZEMMOUR},
        "lignes": [
            L("Si Zemmour était maire, tout se ferait une seule fois. La dernière.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:TOUT, UNE DERNIÈRE FOIS"]),
            L("Pourquoi ? Candidat pour 2027, il annonce : « C'est ma dernière campagne »", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="MA DERNIÈRE CAMPAGNE", maire=("arms_up", "fier", "micro")),
            L("Résultat : le bus fait son dernier trajet. Il ne revient jamais.", "street_dolly",
              ["road", "car"], foule=("shrug", "choque"), carte=("compteur", "BUS DE RETOUR : 0")),
            L("La boulangère cuit sa dernière baguette. Vendue neuf mille euros.", "closeup",
              ["shop"], perso=("arms_up", "fier"), carte=("compteur", "BAGUETTE : 9 000 €")),
            L("Pire : le prof donne son dernier cours. Les élèves restent au CP à vie.", "closeup",
              ["building"], perso=("facepalm", "fatigue"), carte=("compteur", "CLASSE : CP À VIE")),
            L("Toute la ville part en tournée d'adieux. En lunettes noires.", "orbit", ["road", "shop"],
              foule=("arms_up", "content"), carte=("compteur", "ADIEUX : 12 000")),
            L("Puis le maire veut se représenter. Pour une dernière, dernière campagne.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:VRAIMENT LA DERNIÈRE"]),
            L("Mais sa loi l'interdit : tout ne se fait qu'une fois.", "closeup", ["mairie"],
              maire=("facepalm", "choque"), carte=("loi", "TOUT, UNE DERNIÈRE FOIS")),
            L("Il tente son discours d'adieu. Le micro refuse : déjà utilisé.", "closeup",
              ["tribune"], maire=("shrug", "choque", "micro"), carte=("compteur", "MICRO : DÉJÀ UTILISÉ")),
            L("Il tape sur le micro. La tribune explose. Pour la dernière fois.", "orbit", ["tribune", "mairie"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
