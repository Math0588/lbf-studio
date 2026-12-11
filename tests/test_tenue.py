"""Tenue de l'épisode (objet du gag porté par tout le monde) et ville de plein jour. Sans Blender."""
import ast
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lbf import planner_v2  # noqa: E402

SCRIPT = ROOT / "content" / "scripts" / "bank_v6" / "durifville" / "dfv-v003.json"


def _tenues_moteur() -> tuple:
    arbre = ast.parse((ROOT / "blender" / "engine.py").read_text(encoding="utf-8"))
    for n in arbre.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "TENUES" for t in n.targets):
            return ast.literal_eval(n.value)
    raise AssertionError("TENUES absent de blender/engine.py")


class Tenue(unittest.TestCase):
    def test_noms_normalises_et_refus(self):
        self.assertEqual(planner_v2.tenue_of("Couronne en carton"), "couronne_carton")
        self.assertEqual(planner_v2.tenue_of("haut-de-forme"), "haut_de_forme")
        self.assertEqual(planner_v2.tenue_of("gants de boxe"), "gants_boxe")
        self.assertIsNone(planner_v2.tenue_of(None))
        with self.assertRaises(ValueError):
            planner_v2.tenue_of("chaussettes")

    def test_moteur_et_planificateur_d_accord(self):
        self.assertEqual(tuple(planner_v2.TENUES), _tenues_moteur())

    @unittest.skipUnless(SCRIPT.exists(), "épisode d'exemple absent")
    def test_tout_le_monde_porte_la_tenue(self):
        s = json.loads(SCRIPT.read_text(encoding="utf-8"))
        s["tenue"] = "couronne"
        s["scenes"][2]["tenue"] = None                      # une scène peut l'enlever
        with mock.patch.dict(os.environ, {"STYLE_VILLE": "brique"}):
            ep = planner_v2.plan(s)
        gens = [x for x in ep["extra_set"] if x.get("type") in ("char", "crowd")]
        self.assertTrue(gens)
        sans = [x["id"] for x in gens if x.get("tenue") != "couronne" and not x["id"].startswith("s2_")]
        self.assertEqual(sans, [])
        self.assertFalse(any(x.get("tenue") for x in gens if x["id"].startswith("s2_")))
        monde = next(x for x in ep["city_set"]["set"] if x.get("type") == "monde")
        self.assertEqual(monde["maire"]["tenue"], "couronne")
        self.assertNotIn("tenue", planner_v2.MAYORS["durifville"])     # données partagées intactes

    def test_tenue_inconnue_refusee(self):
        s = json.loads(SCRIPT.read_text(encoding="utf-8")) if SCRIPT.exists() else None
        if s is None:
            self.skipTest("épisode d'exemple absent")
        s["tenue"] = "chaussettes"
        with self.assertRaises(ValueError):
            planner_v2.plan(s)


class PleinJour(unittest.TestCase):
    def test_toutes_les_villes_de_jour(self):
        self.assertNotIn("couchant", planner_v2.AMBIANCES)
        with mock.patch.dict(os.environ, {"STYLE_VILLE": "brique"}):
            for ville in planner_v2.villes_brique():
                m = planner_v2.city_set_v3(ville, "t", {"narration_segments": []})["mood"]
                self.assertEqual(m["view"], "Standard", ville)
                self.assertEqual(m.get("hdri"), "", ville)
                self.assertTrue(m.get("sky_top"), ville)
                r, g, b = (int(m["sky"][i:i + 2], 16) for i in (1, 3, 5))
                self.assertGreater(0.299 * r + 0.587 * g + 0.114 * b, 150, f"{ville} : ciel trop sombre")


if __name__ == "__main__":
    unittest.main()
