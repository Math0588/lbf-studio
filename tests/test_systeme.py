"""Tests du cahier des charges (§18). Lancer : python -m unittest discover -s tests -v"""
import datetime as dt
import importlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["PYTHONUTF8"] = "1"

from lbf import captions_v2, config, db, editorial, tts  # noqa: E402


def base_episode(**kw):
    ep = {"id": "t-s01e01", "city_id": "bardellaville", "episode_number": 1, "caption": "x",
          "disclosure": "", "cta_primary": {"type": "comment", "text": "?"}, "cta_commercial": {"text": "bio"},
          "sources": [], "narration_segments": [
              {"id": f"n{i}", "text": "Dans cette ville le rond point a un ring light géant et brillant.",
               "claim_type": "fiction_satirique"} for i in range(6)]}
    ep.update(kw)
    return ep


class ModeGratuit(unittest.TestCase):
    def test_aucune_depense_en_mode_gratuit(self):
        with mock.patch.dict(os.environ, {"FREE_MODE": "true", "MAX_API_SPEND": "0"}):
            with self.assertRaises(PermissionError):
                config.assert_free_mode_spend(0.01, "appel payant")

    def test_x_desactive(self):
        from lbf import veille
        with mock.patch.dict(os.environ, {"X_ENABLED": "false"}):
            self.assertEqual(veille.fetch_x(), [])
        with mock.patch.dict(os.environ, {"X_ENABLED": "true", "FREE_MODE": "true"}):
            self.assertEqual(veille.fetch_x(), [])


class Editorial(unittest.TestCase):
    def test_citation_sans_source_bloquee(self):
        ep = base_episode()
        ep["narration_segments"][0]["claim_type"] = "citation_exacte"
        self.assertEqual(editorial.check(ep)["decision"], "rejected")

    def test_citation_sourcee_passe(self):
        ep = base_episode(sources=[{"url": "https://exemple.fr", "date": "2026-11-21"}])
        ep["narration_segments"][0]["claim_type"] = "citation_exacte"
        self.assertEqual(editorial.check(ep)["decision"], "pass")

    def test_motif_sensible_en_relecture(self):
        ep = base_episode()
        ep["narration_segments"][1]["text"] = "Le maire a été condamné hier."
        self.assertEqual(editorial.check(ep)["decision"], "needs_review")


class Licences(unittest.TestCase):
    def test_voix_non_autorisee_bloquee(self):
        with self.assertRaises(PermissionError):
            tts.synthesize("test", Path(tempfile.gettempdir()) / "x.wav", model="fr_FR-tom-medium")

    def test_voix_retenue_valide(self):
        self.assertTrue(tts.check_voice("fr_FR-siwis-medium")["hash_ok"])


class SousTitres(unittest.TestCase):
    def test_pas_de_debordement(self):
        ep = base_episode()
        ep["narration_segments"] = [{"id": "n1", "text": "Anticonstitutionnellement, l'arrière-boutique-studio.",
                                     "claim_type": "fiction_satirique"}]
        tl = {"segments": [{"id": "n1", "start": 0, "end": 3}], "shots": [{"id": "s1", "start": 0, "dur": 3}],
              "total": 3}
        r = captions_v2.build(ep, tl, Path(tempfile.gettempdir()) / "t.ass")
        self.assertTrue(all(c["max_px"] <= 960 for c in r["cards"]), r["cards"])


class FileEtReprise(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.con = db.connect(self.tmp / "t.db")
        for i in range(2):
            self.con.execute("INSERT INTO episodes(id,state,created,updated) VALUES(?,?,?,?)",
                             (f"e{i}", "render_queued", db.now(), db.now()))

    def test_verrou_pas_de_doublon(self):
        a = db.claim_episode(self.con, "w1")
        b = db.claim_episode(self.con, "w2")
        self.assertNotEqual(a, b)
        self.assertIsNone(db.claim_episode(self.con, "w3"))

    def test_reprise_apres_expiration(self):
        a = db.claim_episode(self.con, "w1")
        past = (dt.datetime.now() - dt.timedelta(minutes=1)).isoformat(timespec="seconds")
        self.con.execute("UPDATE episodes SET lock_until=? WHERE id=?", (past, a))
        self.assertIsNotNone(db.claim_episode(self.con, "w2"))

    def test_sauvegarde_restauration(self):
        with mock.patch.object(db, "BACKUPS", self.tmp / "bk"), mock.patch.object(db, "DB_PATH", self.tmp / "t.db"):
            b = db.backup(self.con)
            self.con.execute("DELETE FROM episodes")
            self.con.close()
            db.restore(b)
            n = sqlite3.connect(self.tmp / "t.db").execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
            self.assertEqual(n, 2)


class Diffuseur(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        sys.path.insert(0, str(ROOT / "cloud"))
        import publisher
        self.p = importlib.reload(publisher)
        self.p.ROOT, self.p.RESERVE, self.p.STATE = self.tmp, self.tmp / "reserve", self.tmp / "state"
        d = self.tmp / "reserve" / "e1"
        d.mkdir(parents=True)
        (d / "video.mp4").write_bytes(b"0")
        (d / "caption.txt").write_text("Légende unique e1", encoding="utf-8")
        (d / "manifest.json").write_text('{"video_sha256": "x"}', encoding="utf-8")
        (self.tmp / "reserve" / "queue.json").write_text('[{"episode_id": "e1"}]', encoding="utf-8")
        self.env = {"LIVE_PUBLISH": "true", "IG_ACCESS_TOKEN": "tok", "IG_USER_ID": "1"}
        # aucun appel réseau réel dans les tests : ni GitHub (release privée) ni envoi de vidéo
        from types import SimpleNamespace
        self.p.gh = lambda *a: SimpleNamespace(returncode=1, stdout="", stderr="test")
        self.uploads = []
        self.p.upload_video = lambda uri, path: self.uploads.append((uri, path.name)) or {"success": True}
        self.p.signed_asset_url = lambda name: f"https://signed.invalid/{name}?sig=x"

    def pubs(self):
        return json.loads((self.tmp / "state" / "publications.json").read_text(encoding="utf-8"))

    def test_simulation_jamais_publie(self):
        with mock.patch.dict(os.environ, {"LIVE_PUBLISH": "false"}):
            self.p.main.__globals__["sys"].argv = ["x", "--force"]
            self.p.main()
        self.assertEqual(self.pubs()[0]["status"], "simulated")

    def test_pause_empeche_publication(self):
        (self.tmp / "state").mkdir(exist_ok=True)
        (self.tmp / "state" / "control.json").write_text('{"paused": true}', encoding="utf-8")
        with mock.patch.dict(os.environ, self.env), mock.patch.object(self.p, "call") as c:
            self.p.main()
            c.assert_not_called()

    def test_timeout_reconciliation_sans_doublon(self):
        calls = []

        posted = []

        def fake(method, path, params=None, timeout=60):
            calls.append(path)
            if path.endswith("/media") and method == "POST":
                posted.append(params or {})
            if path.endswith("content_publishing_limit"):
                return {}
            if path.endswith("/media") and method == "POST":
                return {"id": "c1"}
            if path == "c1":
                return {"status_code": "FINISHED"}
            if path.endswith("media_publish"):
                raise TimeoutError("timeout")
            if path.endswith("/media") and method == "GET":
                return {"data": [{"id": "m9", "caption": "Légende unique e1", "permalink": "https://ig/p/m9"}]}
            return {}
        with mock.patch.dict(os.environ, self.env), mock.patch.object(self.p, "call", side_effect=fake), \
                mock.patch.object(self.p.time, "sleep"), mock.patch.object(sys, "argv", ["x", "--force"]):
            self.p.main()
        pub = self.pubs()[0]
        self.assertEqual(pub["status"], "published")
        self.assertTrue(pub.get("reconciled"))
        self.assertEqual(sum(1 for c in calls if c.endswith("media_publish")), 1)
        # vidéo fournie par lien signé temporaire vers la release privée (aucune adresse publique permanente)
        self.assertEqual(len(posted), 1)
        self.assertEqual(posted[0]["video_url"], "https://signed.invalid/e1.mp4?sig=x")
        self.assertEqual(self.uploads, [])

    def test_envoi_direct_si_demande(self):
        def fake(method, path, params=None, timeout=60):
            if path.endswith("/media") and method == "POST":
                return {"id": "c2"}
            if path == "c2":
                return {"status_code": "FINISHED"}
            if path.endswith("media_publish"):
                return {"id": "m2"}
            return {}
        env = {**self.env, "IG_UPLOAD_METHOD": "resumable"}
        with mock.patch.dict(os.environ, env), mock.patch.object(self.p, "call", side_effect=fake),                 mock.patch.object(self.p.time, "sleep"), mock.patch.object(sys, "argv", ["x", "--force"]):
            self.p.main()
        self.assertEqual(self.pubs()[0]["status"], "published")
        self.assertEqual(len(self.uploads), 1)
        self.assertTrue(self.uploads[0][0].endswith("/c2"))

    def test_jeton_expire_pas_de_faux_publie(self):
        def fake(method, path, params=None, timeout=60):
            raise self.p.ApiError(401, "token expired")
        with mock.patch.dict(os.environ, self.env), mock.patch.object(self.p, "call", side_effect=fake), \
                mock.patch.object(sys, "argv", ["x", "--force"]):
            with self.assertRaises(self.p.ApiError):
                self.p.main()
        p = self.tmp / "state" / "publications.json"
        statuses = [x["status"] for x in json.loads(p.read_text(encoding="utf-8"))] if p.exists() else []
        self.assertNotIn("published", statuses)


if __name__ == "__main__":
    unittest.main()


class UsineAGags(unittest.TestCase):
    def test_jamais_deux_fois_la_meme_combinaison(self):
        from lbf import gagmatrix
        tmp = Path(tempfile.mkdtemp()) / "used.json"
        with mock.patch.object(gagmatrix, "USED", tmp):
            keys, memes_week = set(), []
            for i in range(25):
                c = gagmatrix.next_candidate("bardellaville", seed=i)
                self.assertIsNotNone(c)
                self.assertNotIn(c["key"], keys)
                keys.add(c["key"])
                memes_week.append(c["meme_key"])
                gagmatrix.mark_used("bardellaville", c)
            # un même mème au plus une fois par semaine tant qu'il reste des mèmes frais
            n = len(gagmatrix.memes("bardellaville"))
            self.assertEqual(len(set(memes_week[:min(n, 25)])), min(n, 25))


class MusiqueLibre(unittest.TestCase):
    """Fond « libre » : morceaux de Kevin MacLeod (CC BY 4.0), choix par la graine, coupe, crédit dans la légende."""

    def test_liste_et_credit(self):
        from lbf import musique_libre as ml
        self.assertTrue(10 <= len(ml.PISTES) <= 14)
        self.assertEqual(len({ml.slug(p) for p in ml.PISTES}), len(ml.PISTES))
        for p in ml.PISTES:
            self.assertTrue(ml.url(p).startswith(ml.BASE) and ml.url(p).endswith(".mp3"))
            self.assertNotIn(" ", ml.url(p))
            self.assertTrue(p.get("humeur"))
        self.assertEqual(ml.credit({"titre": "Monkeys Spinning Monkeys"}),
                         "🎵 « Monkeys Spinning Monkeys » Kevin MacLeod (incompetech.com) · CC BY 4.0")
        self.assertIn(ml.LICENCE_URL, ml.attribution(ml.PISTES[0]))

    def test_choix_deterministe(self):
        from lbf import musique_libre as ml
        for seed in (0, 7, 1454, 10006):
            self.assertEqual(ml.choisir(seed)[0], ml.PISTES[seed % len(ml.PISTES)])
            self.assertEqual(len(ml.choisir(seed)), len(ml.PISTES))
            self.assertEqual(ml.choisir(seed), ml.choisir(seed))

    def test_legende_creditee_une_fois(self):
        from lbf import seo
        piste = {"titre": "Sneaky Snitch"}
        cap = "Accroche\n\nTexte\n\n#a #b #c"
        c = seo.crediter(cap, piste)
        self.assertEqual(c, "Accroche\n\nTexte\n\n🎵 « Sneaky Snitch » Kevin MacLeod (incompetech.com) · CC BY 4.0"
                            "\n\n#a #b #c")
        self.assertEqual(seo.crediter(c, piste), c)                       # pas de doublon
        c2 = seo.crediter(c, {"titre": "Investigations"})                 # autre morceau : remplacé
        self.assertEqual(c2.count("Kevin MacLeod"), 1)
        self.assertIn("« Investigations »", c2)
        self.assertEqual(seo.crediter(c2, None), cap)                     # plus de morceau libre : retiré
        self.assertEqual(seo.crediter(cap, None), cap)
        ep = {"id": "mcv-v001", "city_id": "macronville", "episode_number": 1, "musique_libre": piste}
        meta = seo.build(ep)
        self.assertIn("« Sneaky Snitch » Kevin MacLeod (incompetech.com) · CC BY 4.0", meta["caption"])
        self.assertIn("creativecommons.org/licenses/by/4.0", meta["yt_description"])

    def _mp3(self, f: Path, dur: float) -> None:
        import shutil
        import subprocess
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg absent")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=330:duration={dur}",
                            "-f", "lavfi", "-i", f"anoisesrc=d={dur}:a=0.2", "-filter_complex", "amix=inputs=2",
                            "-ac", "2", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "128k", str(f)])
        if r.returncode:
            self.skipTest("encodeur mp3 absent")

    def test_fond_coupe_boucle_et_chute(self):
        import numpy as np
        from lbf import audio, musique_libre as ml
        d = Path(tempfile.mkdtemp())
        seed = 1454
        p = ml.choisir(seed)[0]
        with mock.patch.dict(os.environ, {"LBF_MUSIQUE_DIR": str(d / "mp3"), "MUSIQUE_TELECHARGER": "false"}):
            (d / "mp3").mkdir()
            self._mp3(ml.chemin(p), 30)
            info = ml.fond({"total": 50.0}, d / "music.wav", seed, punch=(40.0, 42.0), log=lambda *_: None)
        self.assertEqual(info["titre"], p["titre"])
        self.assertTrue(info["boucle"])                                   # 30 s de morceau pour 50 s de vidéo
        self.assertEqual(info["credit"], ml.credit(p))
        x = audio.read_wav(d / "music.wav")
        self.assertEqual(len(x), 50 * ml.SR)

        def db(a, b):
            return 20 * np.log10(np.sqrt((x[int(a * ml.SR):int(b * ml.SR)] ** 2).mean()) + 1e-9)
        self.assertLess(db(40.2, 41.8), db(20, 30) - 25)                   # la chute tombe presque dans le silence
        self.assertGreater(db(43, 45), db(20, 30) - 3)                    # puis la musique revient
        self.assertLess(np.abs(x[-200:]).max(), 0.01)                     # fondu de sortie

    def test_sans_morceau_repli(self):
        from lbf import musique_libre as ml
        d = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"LBF_MUSIQUE_DIR": str(d), "MUSIQUE_TELECHARGER": "false"}):
            self.assertIsNone(ml.fond({"total": 20.0}, d / "music.wav", 3, None, log=lambda *_: None))
        self.assertFalse((d / "music.wav").exists())
