# Lot du 11/12 (fiche : docs/ECRITURE.md) : Durifville (le « Grand Monarque » candidat à la présidentielle).
# Personnage public seulement : titre autoproclamé, couronne, soucoupe. Rien sur la religion ni la santé.
# Recherche Glucksmann / Zemmour : rien de daté de décembre, et le seul échange trouvé touche à l'origine : écarté.

SRC_LEGEND = "https://shows.acast.com/legend-1/episodes/sylvain-durif-il-se-presente-comme-le-christ-cosmique-et-veu"
SRC_LIVE = "https://www.youtube.com/watch?v=PHbt-u6jrdU"
SRC_CANDIDAT = "https://candidatpresidentielle2027.fr/candidat/sylvain-durif/"

EPISODES = [
    {
        "id": "dfv-v003", "city": "durifville", "titre": "Le Grand Monarque", "mot_gag": "couronne",
        "partage": "ton pote qui se prend pour le roi du monde",
        "ouvertures": ["La révérence devant un Burger King ?", "12 000 couronnes en carton",
                       "Le roi à genoux devant ses sujets"],
        "situation": "À Durifville, il faut faire la révérence devant toute couronne ; le soir du couronnement, "
                     "toute la ville arrive couronnée et sa loi oblige le maire à s'incliner devant chacun.",
        "buzz": "Candidat à la présidentielle, Sylvain Durif se fait appeler le Grand Monarque (interview Legend).",
        "sujet": {"fait": "Pourquoi ? Candidat à la présidentielle, il se fait appeler le Grand Monarque.",
                  "source": SRC_LEGEND, "concordantes": [SRC_LIVE, SRC_CANDIDAT]},
        "lignes": [
            L("Dans cette ville, la révérence devant une couronne est obligatoire. Sinon ?", "closeup", ["fountain", "sign"],
              perso=("shrug", "blase"), gags=["panneau:RÉVÉRENCE OBLIGATOIRE"]),
            L("Moi, j'ai oublié de saluer un Burger King : trois cents euros.", "closeup", ["shop"],
              perso=("facepalm", "choque")),
            L("Les galettes des rois sont interdites : une seule couronne ici, la sienne.", "dolly_in", ["shop"],
              foule=("shrug", "blase"), ecran="GALETTE = 300 €"),
            L("Ton Uber Eats ? Livré à genoux.", "street_dolly", ["road", "car"],
              foule=("point", "choque")),
            L("Pourquoi ? Candidat à la présidentielle, il se fait appeler le Grand Monarque.", "orbit",
              ["tribune", "screen"], fait=True, maire=("point", "fier", "micro")),
            L("Depuis, c'est la loi : pas de révérence, trois cents euros.", "closeup",
              ["tribune"], carte=("loi", "PAS DE RÉVÉRENCE : 300 €"), maire=("cross_arms", "sourire_pro")),
            L("Une semaine plus tard, mamie s'incline devant tout ce qui brille. Même le grille-pain.",
              "street_dolly", ["shop", "road"], carte=("temps", "1 SEMAINE PLUS TARD"), gags=["perso:mamie"]),
            L("Révérences : douze mille par jour. Les vendeurs de genouillères deviennent millionnaires.",
              "closeup", ["screen"], carte=("compteur", "RÉVÉRENCES : 12 000 / JOUR"), foule=("facepalm", "fatigue")),
            L("Puis le maire annonce le pire : son couronnement. En direct sur TikTok.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:COURONNEMENT EN DIRECT"]),
            L("Tout le monde était cuit. Sauf moi. J'avais un plan.", "closeup", ["fountain"],
              perso=("cross_arms", "fier"), foule=("facepalm", "choque")),
            L("Sa loi dit : une couronne. Elle ne dit pas laquelle.", "closeup", ["tribune"],
              perso=("point", "fier")),
            L("Alors j'achète douze mille couronnes en carton. Au Burger King.", "dolly_in", ["shop"],
              perso=("arms_up", "content"), carte=("compteur", "COURONNES : 12 000")),
            L("Vingt heures. Toute la ville arrive couronnée.", "street_dolly",
              ["road", "tribune"], carte=("temps", "20 H 00"), foule=("arms_up", "content")),
            L("Sa loi l'oblige à s'incliner devant chacun.", "dolly_in", ["tribune"],
              maire=("shrug", "choque", "micro")),
            L("Puis il s'incline. Puis il rampe. Puis il fait la révérence au livreur Uber Eats.", "closeup",
              ["tribune", "road"], maire=("facepalm", "choque")),
            L("Chaque oubli : trois cents euros. Total : trois millions six cent mille.", "closeup", ["screen"],
              carte=("compteur", "AMENDES DU MAIRE : 3 600 000 €"), maire=("shrug", "choque")),
            L("Ruiné par sa propre couronne, ce guignol. Mais la foule veut la sienne.", "closeup", ["mairie"],
              maire=("facepalm", "choque")),
            L("Il s'enfuit, poursuivi par douze mille sujets couronnés.", "street_dolly",
              ["road", "car"], maire=("arms_up", "choque"), action="poursuite"),
            L("Il saute dans sa soucoupe volante. Elle explose au décollage.", "orbit", ["mairie", "building"],
              foule=("arms_up", "content"), action="explosion"),
            L("Partie 2 : le Grand Monarque va se faire couronner sur Vénus.", "orbit", ["ground", "mairie"]),
        ],
    },
]
