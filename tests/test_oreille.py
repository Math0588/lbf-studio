"""La réécoute de la voix avant le rendu : vraies erreurs relevées dans les contrôles des 22 et 23/12."""
import sys
import unittest

sys.path.insert(0, ".")
from lbf import oreille  # noqa: E402
from lbf.oreille import SEUIL, ecart, reprendre  # noqa: E402

BIEN_DITES = [
    ("Toute la ville accourt.", "Toute la ville à cours."),
    ("Lui, un mardi, treize heures, numéro inconnu.", "Lui, un mardi, 13 heures, numéro inconnu."),
    ("Vingt heures, la télé.", "20h la télé."),
    ("En même temps, mamie a raccroché onze fois.", "En même temps, Mami a raccroché 11 fois."),
    ("Un sondage, c'est mille Français.", "Un sondage, c'est 1000 Français."),
    ("L'opinion des Français, c'est donc l'avis de mille personnes qui décrochent aux numéros inconnus.",
     "L'opinion des Français, c'est donc la vie de 1000 personnes qui décrochent au numéro inconnu."),
    ("Madame la maire a une sueur froide : 31 % chez ceux qui décrochent.",
     "Mme la mère a une sueur froide, 31% chez ceux qui décrochent."),
    ("Celui du 17 décembre met la vraie Marine Le Pen en tête, à 31 %.",
     "Celui du 17 décembre met la vraie Marine Le Pen en tête à 31%."),
    ("Au matin, la maire de Marineville arrive, les mains dans les poches. C'est quoi, le sujet ?",
     "Au matin, la mer de Marineville arrive, les mains dans les poches. C'est quoi le sujet ?"),
]
MAL_DITES = [
    ("Mardi, treize heures pile : ça sonne.", "Mardi, trésor pile, ça sonne."),
    ("Treize heures. Ça sonne.", "Réserve. Ça sonne."),
    ("On a évacué la rame.", "On a évacué l'arabe."),
    ("Bienvenue à Glucksmannville.", "Bienvenue à Glutsch-maldivie."),
]


class Oreille(unittest.TestCase):
    def test_homophones_et_chiffres_acceptes(self):
        for ecrit, entendu in BIEN_DITES:
            self.assertLess(ecart(ecrit, entendu), SEUIL, f"{oreille.cle(ecrit)} / {oreille.cle(entendu)}")

    def test_phrases_mal_dites_reperees(self):
        for ecrit, entendu in MAL_DITES:
            self.assertGreaterEqual(ecart(ecrit, entendu), SEUIL, entendu)

    def test_garde_la_meilleure_prise(self):
        sons = {"a0": "Bonjour la ville.", "b0": "Mardi, trésor pile, ça sonne.", "b1": "Mardi, réserve pile, ça sonne.",
                "b2": "Mardi, 13h pile, ça sonne."}
        prises, demandes = ["a0", "b0"], []

        def enregistrer(liste):
            demandes.extend(liste)
            return {(i, k): f"b{k}" for i, _, k in liste}
        j = reprendre(["Bonjour la ville.", "Mardi, treize heures pile : ça sonne."], prises, enregistrer, sons.get)
        self.assertEqual(prises, ["a0", "b2"])
        self.assertEqual({i for i, _, _ in demandes}, {1})
        self.assertEqual(j[0]["prise"], 2)

    def test_garde_l_original_si_rien_de_mieux(self):
        prises = ["b0"]
        reprendre(["Mardi, treize heures pile."], prises, lambda liste: {(i, k): "x" for i, _, k in liste},
                  {"b0": "Mardi, trésor pile.", "x": "Mardi, trésor pile."}.get)
        self.assertEqual(prises, ["b0"])


if __name__ == "__main__":
    unittest.main()
