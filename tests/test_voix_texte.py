"""Ce que la voix doit dire (texte préparé avant la synthèse)."""
import sys
import unittest

sys.path.insert(0, ".")
from lbf.tts_elevenlabs import clean, en_lettres  # noqa: E402
from tools.ecouter import SENSIBLES, mots  # noqa: E402


class TexteDeLaVoix(unittest.TestCase):
    def test_decimales_en_lettres(self):
        self.assertEqual(clean("Élu à 98,98 %."), "Élu à quatre-vingt-dix-huit virgule quatre-vingt-dix-huit pour cent.")
        self.assertEqual(clean("il faisait 7,07 %."), "il faisait sept virgule zéro sept pour cent.")
        self.assertEqual(clean("3 631 milliards, 648, 1 %"), "3 631 milliards, 648, 1 %")

    def test_nombres(self):
        self.assertEqual([en_lettres(n) for n in (0, 21, 71, 80, 81, 99, 200, 264)],
                         ["zéro", "vingt et un", "soixante et onze", "quatre-vingts", "quatre-vingt-un",
                          "quatre-vingt-dix-neuf", "deux cents", "deux cent soixante-quatre"])

    def test_alarme_mots_mal_entendus(self):
        self.assertTrue([w for w in mots("On a évacué l'Arabe") if SENSIBLES.match(w)])
        self.assertFalse([w for w in mots("On a évacué toute la ligne 13") if SENSIBLES.match(w)])


if __name__ == "__main__":
    unittest.main()
