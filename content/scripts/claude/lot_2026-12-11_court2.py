# Format court « Si X était maire » : reprise de deux de nos sujets les plus vus (« Lâchez-moi les baskets »,
# « Je bats n'importe qui »), même fait et même source que glv-v002 et mlv-v004.

SRC_OZAP = ("https://www.ozap.com/actu/-lachez-moi-les-baskets-furieux-raphael-glucksmann-riposte-apres-des-attaques-"
            "de-manon-aubry-sur-bfmtv/644147")
SRC_TDN = ("https://www.letribunaldunet.fr/actualites/la-reaction-tres-cash-de-jean-luc-melanchon-sur-la-candidature-"
           "de-marine-le-pen.html")

EPISODES = [
    {
        "id": "glv-v101", "format": "court", "city": "glucksmannville", "titre": "Lâchez-moi les baskets",
        "mot_gag": "baskets", "tenue": "baskets",
        "partage": "ton pote qui dit « lâche-moi les baskets » dès qu'on lui parle",
        "ouvertures": ["Si Glucksmann était maire", "Trois mètres entre chaque basket", "Zéro poignée de main"],
        "situation": "Si Glucksmann était maire, approcher les baskets de quelqu'un serait interdit ; la ville vit à "
                     "trois mètres de distance, et son meeting tourne au fiasco.",
        "buzz": "« Lâchez-moi les baskets » : la riposte de Raphaël Glucksmann à Manon Aubry sur BFMTV.",
        "sujet": {"fait": "Pourquoi ? Attaqué sur BFMTV, il riposte, furieux :", "citation": "Lâchez-moi les baskets",
                  "source": SRC_OZAP},
        "lignes": [
            L("Si Glucksmann était maire, approcher les baskets de quelqu'un serait interdit.", "drone",
              ["mairie", "tribune"], maire=("point", "fier", "micro"), foule=("cross_arms", "fier"),
              gags=["panneau:INTERDIT D'APPROCHER LES BASKETS"]),
            L("Pourquoi ? Attaqué sur BFMTV, il riposte, furieux : « Lâchez-moi les baskets »", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="LÂCHEZ-MOI LES BASKETS", maire=("point", "choque", "micro")),
            L("Résultat : trois mètres entre chaque paire de baskets.", "street_dolly", ["road", "shop"],
              foule=("cross_arms", "blase"), carte=("compteur", "DISTANCE : 3 MÈTRES")),
            L("Le métro à l'heure de pointe ? Trois passagers par rame.", "street_dolly", ["road", "car"],
              foule=("shrug", "fatigue"), carte=("compteur", "PASSAGERS PAR RAME : 3")),
            L("Ton coiffeur te coupe les cheveux à trois mètres. Avec une perche.", "closeup", ["shop"],
              perso=("facepalm", "choque"), ecran="COUPE À 3 MÈTRES : 40 €"),
            L("Puis le maire lance sa campagne. Objectif : serrer des mains.", "dolly_in", ["tribune", "mairie"],
              maire=("arms_up", "fier", "micro"), gags=["affiche:SERREZ LA MAIN DU MAIRE"]),
            L("Personne n'a le droit d'approcher ses baskets. Zéro poignée de main.", "closeup", ["tribune"],
              maire=("shrug", "choque"), carte=("compteur", "POIGNÉES DE MAIN : 0")),
            L("Son meeting : douze mille fans, à trois mètres chacun. Sur six kilomètres.", "orbit",
              ["road", "mairie"], foule=("arms_up", "content"), carte=("compteur", "MEETING : 6 KM DE LONG")),
            L("Il court vers ses fans. Ils reculent. Ses baskets à lui, c'est la loi.", "street_dolly",
              ["road", "car"], maire=("arms_up", "choque"), action="fuite"),
            L("Il marche sur ses lacets, s'écrase dans la fontaine. Qui explose.", "orbit", ["fountain", "building"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
    {
        "id": "mlv-v101", "format": "court", "city": "melenchonville", "titre": "Je bats n'importe qui",
        "mot_gag": "gants", "tenue": "gants_boxe",
        "partage": "ton pote qui dit qu'il bat n'importe qui à FIFA",
        "ouvertures": ["Si Mélenchon était maire", "Gants de boxe obligatoires", "Battu par n'importe qui"],
        "situation": "Si Mélenchon était maire, les gants de boxe seraient obligatoires ; il organise le combat du "
                     "siècle contre n'importe qui, et n'importe qui, c'est mamie.",
        "buzz": "Interrogé sur un duel face à Marine Le Pen, Jean-Luc Mélenchon assure qu'il battrait n'importe qui.",
        "sujet": {"fait": "Pourquoi ? Face à Marine Le Pen, il assure qu'il battrait n'importe qui.",
                  "source": SRC_TDN},
        "lignes": [
            L("Si Mélenchon était maire, les gants de boxe seraient obligatoires. Partout.", "drone",
              ["mairie", "tribune"], maire=("arms_up", "fier", "micro"), foule=("arms_up", "content"),
              gags=["panneau:GANTS DE BOXE OBLIGATOIRES"]),
            L("Pourquoi ? Face à Marine Le Pen, il assure qu'il battrait n'importe qui.", "dolly_in",
              ["tribune", "screen"], fait=True, ecran="JE BATS N'IMPORTE QUI", maire=("point", "fier", "micro")),
            L("Résultat : avec ses gants, toute la ville se croit invincible.", "street_dolly", ["road", "shop"],
              foule=("cross_arms", "fier"), carte=("compteur", "BOXEURS : 12 000")),
            L("Ouvrir une porte avec des gants de boxe : quarante minutes.", "closeup", ["shop"],
              perso=("facepalm", "fatigue"), carte=("compteur", "UNE PORTE : 40 MIN")),
            L("Écrire un SMS ? Impossible. La ville n'envoie plus que des vocaux.", "closeup", ["screen"],
              perso=("shrug", "blase"), ecran="VOCAUX : 12 000 000"),
            L("Puis le maire annonce le combat du siècle : lui contre n'importe qui.", "dolly_in",
              ["tribune", "mairie"], maire=("arms_up", "fier", "micro"), gags=["affiche:LE MAIRE CONTRE N'IMPORTE QUI"]),
            L("N'importe qui monte sur le ring. C'est mamie.", "closeup", ["tribune"],
              gags=["perso:mamie"], maire=("shrug", "choque")),
            L("Il veut enlever ses gants pour tricher. Mais sa loi l'interdit.", "closeup", ["tribune"],
              maire=("facepalm", "choque"), carte=("loi", "GANTS DE BOXE OBLIGATOIRES")),
            L("Mamie frappe une fois. Le maire s'envole par-dessus la mairie.", "orbit", ["mairie", "building"],
              foule=("arms_up", "content"), action="envol"),
            L("Il atterrit sur le ring de la fête foraine. Qui explose.", "orbit", ["ground", "mairie"],
              foule=("arms_up", "content"), action="explosion"),
        ],
    },
]
