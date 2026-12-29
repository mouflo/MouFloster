"""Alignement d'un groupe sur les posters d'une saga : décor inventé plutôt que zoom (29/12/2026, « Mon beau-père et nous »)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import coherence as C  # noqa: E402


class PlanPoint(unittest.TestCase):
    def test_groupe_colle_a_droite_demande_du_decor_a_droite(self):
        # image 1000x1500, milieu du groupe à 75 % de la largeur : pour le mettre au centre à taille égale, il manque du décor à droite
        b = 22
        s = (C.IMG_H - 2 * b) / 1500
        pl = C.plan_point(1000, 1500, 750, 300, s, (C.IMG_W - 2 * b) / 2, 300 * s, b)
        gauche, haut, droite, bas = pl["pads"]
        self.assertEqual((gauche, haut, bas), (0, 0, 0))
        self.assertTrue(230 <= droite <= 260)       # 250 px rognés à gauche, 236 px de cadre vide à droite (à l’échelle 0,97)
        self.assertAlmostEqual(pl["zoom"], 1.0, places=2)          # la taille ne change pas : rien n'est grossi

    def test_rien_ne_manque(self):
        b = 22
        s = (C.IMG_H - 2 * b) / 1500
        pl = C.plan_point(1000, 1500, 500, 300, s, (C.IMG_W - 2 * b) / 2, 300 * s, b)
        self.assertEqual(pl["pads"], (0, 0, 0, 0))


class VisageDesModeles(unittest.TestCase):
    def _m(self, visage):
        return {"haut": 0.2, "centre": 0.5, "largeur": 0.7, "bas": 0.72, "touche_bas": False, "visage": visage}

    def test_un_visage_sur_deux_posters_de_groupe_ne_suffit_pas(self):
        v = {"cx": 0.67, "cy": 0.26, "w": 0.07, "h": 0.065}
        self.assertNotIn("visage", C.resume_modeles([self._m(v), self._m(None)]))

    def test_visage_sur_tous_les_posters(self):
        v = {"cx": 0.5, "cy": 0.3, "w": 0.2, "h": 0.2}
        self.assertIn("visage", C.resume_modeles([self._m(v), self._m(v)]))

    def test_plus_grand_visage_qui_change_de_place_ignore(self):
        ms = [self._m({"cx": cx, "cy": 0.4, "w": 0.07, "h": 0.065}) for cx in (0.64, 0.35, 0.50)]
        self.assertNotIn("visage", C.resume_modeles(ms))


class RegistreEnvois(unittest.TestCase):
    def test_journal_relu_et_fichier_retrouve(self):
        import tempfile
        from pathlib import Path
        import envois
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "moufloster.log").write_text(
                "2026-12-29 10:52:26,824 - INFO - ✅ Sauvegardé: /nas/MouFloster/Titre_20261229_105226.jpg\n"
                "2026-12-29 10:52:28,714 - INFO - 📁 Médiathèque: Films 4k/Titre (2000)/poster.jpg (action=replace, sauvegarde=x)\n",
                encoding="utf-8")
            sortie = d / "sortie"
            sortie.mkdir()
            (sortie / "Titre_20261229_105226.jpg").write_bytes(b"x")
            ancien = (envois.FICHIER, envois._memo["data"])
            envois.FICHIER, envois._memo["data"] = d / "envois.json", None
            try:
                self.assertEqual(envois.fichier_envoye("Films 4k/Titre (2000)", "poster.jpg", sortie), sortie / "Titre_20261229_105226.jpg")
                self.assertIsNone(envois.fichier_envoye("Films 4k/Autre (2001)", "poster.jpg", sortie))
                envois.noter("Films 4k/Autre (2001)/poster.jpg", "/x/Autre.jpg")
                self.assertTrue((d / "envois.json").is_file())
            finally:
                envois.FICHIER, envois._memo["data"] = ancien


if __name__ == "__main__":
    unittest.main()
