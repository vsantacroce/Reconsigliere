"""La ligne de cases en bas de chaque page et la vue qu'elle ouvre. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

import assurances_fictives  # noqa: E402
import paie_fictive  # noqa: E402
from reconsigliere import (bandeau_verification, chaine, config, employes, impot_source, installation, ligne_chaine, onglet_fiches, onglet_salaires, onglets_societe, presence, salaires,  # noqa: E402
                           verification)
from reconsigliere.contrats import CONTRATS, PAGE, apres, avant  # noqa: E402
from reconsigliere.vue_chaine import montrer_page, page_affichee  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestVueChaine(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(d / "Reconsigliere")
        installation.creer_dossiers(config.RACINE)
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: d / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=d), mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox"), mock.patch.object(bandeau_verification, "messagebox")):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(config.RACINE)
        installation.ecrire_reglage("annee", 2025)   # l'année du haut
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f)
        paie_fictive.ajouter_etapes(f)
        salaires.lire_documents(2025)
        assurances_fictives.verifier(2025)
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.f.tk.update()
        self.c = self.f.chaine
        self.f.salaires.choix.set("2025")
        self.f.salaires._afficher()

    def onglet_ouvert(self):
        return next(cle for cle, cadre in self.f.cadres.items() if str(cadre.master) == self.f.onglets.select())

    def au_milieu(self):
        self.assertEqual(self.f.onglets.select(), str(self.f.page_chaine))
        self.f.tk.update()
        x0, y0, x1, y1 = self.c.boites[self.c.centre]
        cadre = self.c.toile.coords("centre")
        self.assertTrue(cadre[0] < x0 and cadre[1] < y0 and cadre[2] > x1 and cadre[3] > y1)
        return self.c.centre

    # -------------------------------------------------------- la ligne du bas

    def case(self, cle):
        """(fond, contour) de la case d'une page dans la ligne du bas."""
        t = self.f.ligne_chaine.toile
        [boite] = [i for i in t.find_withtag(cle) if t.type(i) == "rectangle"]
        return t.itemcget(boite, "fill"), t.itemcget(boite, "outline")

    def cliquer_case(self, cle):
        t = self.f.ligne_chaine.toile
        x0, y0, x1, y1 = t.bbox(cle)
        t.event_generate("<Motion>", x=(x0 + x1) // 2, y=(y0 + y1) // 2)
        t.event_generate("<Button-1>", x=(x0 + x1) // 2, y=(y0 + y1) // 2)
        self.f.tk.update()

    def test_ce_qui_manque_est_dans_la_chaine_pas_sur_la_page(self):
        """Demande de V : pas de liste de pages au-dessus du tableau. Un clic sur la case du bas la donne en entier."""
        self.f.salaires.v_page.set("reconciliation")
        self.f.salaires._afficher()
        manquent = chaine.a_verifier_avant("salaires/reconciliation/2025")
        self.assertEqual(manquent, ["Salaires 4. Fiches et payé", "Salaires 5. Calcul"])
        self.assertEqual(self.f.salaires.bandeau.lbl_detail.cget("text"), "")
        self.assertEqual(self.f.salaires.bandeau.lbl_raison.cget("text"), "Vérifie d'abord les pages d'avant.")
        self.c.aller((("salaires/reconciliation", 2025), "salaires/reconciliation", 2025))
        self.assertEqual(self.c.lbl_etat.cget("text"), f"À vérifier d'abord : {', '.join(manquent)}.")

    def test_pas_de_phrase_sous_le_titre_ni_en_haut_des_onglets(self):
        def textes(w):
            if w.winfo_class() == "TLabel":
                yield str(w.cget("text"))
            for enfant in w.winfo_children():
                yield from textes(enfant)
        tout = " ".join(textes(self.f.tk))
        for phrase in ("consigliere de ta compta", "Ce qui est à payer ou à récupérer", "Tes familles de brevets", "Rapprocher tes transactions"):
            self.assertNotIn(phrase, tout)

    def test_chaque_page_a_sa_ligne_et_plus_de_bouton(self):
        for cle, onglet in self.pages():
            self.assertEqual(self.f.ligne_chaine.page[0], cle)
            self.assertTrue(self.f.ligne_chaine.cadre.winfo_ismapped(), cle)
            montrees = {t for i in self.f.ligne_chaine.toile.find_withtag("case") for t in self.f.ligne_chaine.toile.gettags(i)} & set(CONTRATS)
            self.assertEqual(montrees, {c for etape in chaine.etapes(cle) for c in etape})
            self.attendre(lambda: self.f.ligne_chaine.toile.bbox("case")[2] <= self.f.ligne_chaine.toile.winfo_width(), cle)
            self.assertFalse([b for b in self.boutons(self.f.tk) if b.cget("text") == "Voir la chaîne"], cle)

    def test_fiches_et_paye_montre_ses_deux_documents_de_depart(self):
        self.assertEqual(chaine.etapes("salaires/paye")[:3], [["ext/releves"], ["releve_bancaire"], ["banques", "ext/fiches_odoo"]])
        self.assertFalse([c for e in chaine.etapes("salaires/calcul") for c in e if c.startswith("ext/")])
        self.f.montrer_onglet("salaires")
        self.f.salaires.v_page.set("paye")
        self.f.chaine.depuis("salaires")
        colonnes = {c.cle: c.colonne for c in self.f.chaine.vue.cases}
        self.assertEqual((colonnes["ext/releves"], colonnes["ext/fiches_odoo"]), (-3, -1))
        self.f.chaine.montrer("ext/fiches_odoo")
        self.assertEqual(self.f.chaine.btn_ouvrir.cget("text"), "Ouvrir le dossier")
        with mock.patch.object(self.f, "_ouvrir") as ouvrir:
            self.f.chaine.btn_ouvrir.invoke()
        ouvrir.assert_called_once_with(config.RACINE / "entrees/14_fiches_odoo")

    def test_toujours_une_seule_ligne(self):
        t = self.f.ligne_chaine.toile
        for large in (1240, 1000, 860):
            self.f.tk.minsize(400, 400)
            self.f.tk.geometry(f"{large}x800")
            self.attendre(lambda: self.f.tk.winfo_width() == large, large)
            pied = self.f.ligne_chaine.pied
            self.attendre(lambda: pied.winfo_width() >= pied.winfo_reqwidth(), large)
            for cle, _onglet in self.pages():
                self.attendre(lambda: t.bbox("case")[2] <= t.winfo_width(), (large, cle))
                self.assertEqual(len({t.coords(i)[1] for i in t.find_withtag("case") if t.type(i) == "rectangle"}), 1, (large, cle))

    def test_afficher_les_salaires_ne_parcourt_chaque_dossier_qu_une_fois(self):
        """L'ouverture était deux à trois fois plus lente sous Windows quand chaque employé relisait les dossiers."""
        self.remplir()
        self.f.montrer_onglet("salaires")
        self.f.tk.update()
        vus = []
        with mock.patch.object(Path, "rglob", autospec=True, side_effect=lambda d, m, vrai=Path.rglob: vus.append(d) or vrai(d, m)):
            self.f.salaires._afficher()
        chaines = [d for d in vus if d == config.DOSSIER_EMPLOYES]
        self.assertEqual(len(chaines), 1)

    def attendre(self, vrai, quoi):
        """L'écran donne la largeur définitive un instant après l'affichage."""
        fin = time.monotonic() + 3
        while not vrai() and time.monotonic() < fin:
            time.sleep(0.02)
            self.f.tk.update()
        self.assertTrue(vrai(), quoi)

    def boutons(self, w):
        for x in w.winfo_children():
            if x.winfo_class() == "TButton":
                yield x
            yield from self.boutons(x)

    def test_gris_orange_vert(self):
        gris, orange, vert = "#d0d5dd", bandeau_verification.ORANGE, bandeau_verification.VERT
        montrer_page(self.f, "salaires/calcul", 2025)
        self.f.tk.update()
        self.assertEqual([self.case(c)[0] for c in ("impot_source", "salaires/assurances", "salaires/calcul")], [gris, vert, orange])
        self.assertEqual([c for c in self.f.ligne_chaine.etats if self.case(c)[1] == ligne_chaine.ICI], ["salaires/calcul"])
        with mock.patch("reconsigliere.bandeau_verification.simpledialog") as d:
            d.askstring.return_value = "contrôlé"
            self.f.salaires.bandeau._agir()
        self.f.tk.update()
        self.assertEqual(self.case("salaires/calcul")[0], vert)
        verification.revoquer("assurances/laa/2025")   # une seule des données qui entrent
        self.f.salaires._afficher()
        self.f.tk.update()
        self.assertEqual([self.case(c)[0] for c in ("salaires/assurances", "salaires/calcul")], [orange, orange])

    def test_un_clic_ouvre_la_chaine_sur_la_case_puis_retour(self):
        montrer_page(self.f, "salaires/calcul", 2025)
        self.f.tk.update()
        self.cliquer_case("salaires/assurances")
        self.assertEqual(self.au_milieu(), "salaires/assurances")
        self.assertFalse(self.f.ligne_chaine.cadre.winfo_ismapped())   # la chaîne est déjà là
        self.c.btn_retour.invoke()
        self.f.tk.update()
        self.assertEqual(page_affichee(self.f, "salaires"), ("salaires/calcul", 2025))
        self.assertTrue(self.f.ligne_chaine.cadre.winfo_ismapped())

    def test_la_ligne_suit_l_annee_choisie(self):
        montrer_page(self.f, "salaires/calcul", 2025)
        self.f.tk.update()
        self.f.choix_annee.choisir(2031)
        self.f.tk.update()
        self.assertEqual(self.f.ligne_chaine.page, ("salaires/calcul", 2031))
        self.assertEqual(self.case("salaires/assurances")[0], "#d0d5dd")

    def test_chaque_onglet_se_place_au_milieu(self):
        for cle, _titre in onglets_societe.ONGLETS:
            self.f.montrer_onglet(cle)
            self.f.tk.update()
            self.cliquer_case(self.f.ligne_chaine.page[0])
            self.assertEqual(CONTRATS[self.au_milieu()].onglet, cle)
            self.assertEqual(self.f.v_onglet.get(), str(self.f.cadres[cle].master))   # l'onglet d'où l'on vient reste surligné

    def test_pas_d_onglet_chaine(self):
        titres = [b.cget("text") for b in self.boutons_onglets(self.f.barre_onglets)]
        self.assertEqual(titres, [titre for _cle, titre in onglets_societe.ONGLETS])
        self.assertNotIn("Chaîne", titres)

    def test_cliquer_sur_l_onglet_surligne_y_revient(self):
        self.f.montrer_onglet("banques")
        self.c.depuis("banques")
        next(b for b in self.boutons_onglets() if b.cget("text") == "Banques").invoke()
        self.f.tk.update()
        self.assertEqual(self.onglet_ouvert(), "banques")

    def boutons_onglets(self, w=None):
        for x in (w or self.f.tk).winfo_children():
            if x.winfo_class() == "TRadiobutton":
                yield x
            yield from self.boutons_onglets(x)

    def test_chaque_etape_de_salaires(self):
        for cle in self.f.salaires.pages:
            self.f.montrer_onglet("salaires")
            self.f.salaires.v_page.set(cle)
            self.f.salaires._montrer()
            self.f.rafraichir_chaine()
            self.f.tk.update()
            self.cliquer_case(self.f.ligne_chaine.page[0])
            self.assertEqual(self.au_milieu(), cle if cle == "impot_source" else f"salaires/{cle}")

    def test_pages_de_salaires_dans_l_ordre_voulu_et_contrats_au_meme_nom(self):
        titres = [titre for _cle, titre in onglet_salaires.PAGES]
        self.assertEqual(titres[:6], ["1. Employés", "2. Assurances", "3. Impôt à la source", "4. Fiches et payé",
                                      "5. Calcul", "6. Réconciliation"])
        self.assertEqual([b.grid_info()["row"] for b in self.boutons_onglets(self.f.salaires.barre)], [0] * 5 + [1] * 4)
        self.assertEqual([c.titre for c in CONTRATS.values() if c.onglet == "salaires"], [f"Salaires {t}" for t in titres])

    def test_impot_a_la_source_suit_l_annee_de_salaires(self):
        for annee in (2025, 2026):
            impot_source.ecrire(annee, [{"nom": "Employé A", "PBI": [1] * 12, "PNR": [None] * 12, "IS": [1] * 12, "Barème": [None] * 12,
                                         "Cor": [None] * 12, "annee": {}}])
        self.f.montrer_onglet("salaires")
        next(b for b in self.boutons_onglets(self.f.salaires.barre) if b.cget("text") == "3. Impôt à la source").invoke()
        self.assertEqual(self.f.impot_source.choix.get(), "2025")
        self.assertEqual(self.f.salaires.section_annee.winfo_manager(), "")
        montrer_page(self.f, "impot_source", 2026)
        self.assertEqual(page_affichee(self.f, "salaires"), ("impot_source", 2026))

    def test_chaque_type_de_document(self):
        for cle in [c for c in CONTRATS if c.startswith("documents/")]:
            self.f.montrer_onglet("documents")
            self.f.documents.montrer_type(cle.split("/")[1])
            self.f.chaine.depuis("documents")
            self.assertEqual(self.au_milieu(), cle)

    def test_ouvrir_chaque_page_depuis_la_chaine(self):
        for cle, contrat in CONTRATS.items():
            if contrat.genre != PAGE:
                continue
            self.c.montrer(cle)
            self.assertTrue(self.c.btn_ouvrir.winfo_manager())
            self.c.btn_ouvrir.invoke()
            self.assertEqual(self.onglet_ouvert(), contrat.onglet)
            self.c.depuis(contrat.onglet)
            self.assertEqual(self.c.centre, cle)

    def test_cliquer_centre_puis_revenir(self):
        self.f.montrer_onglet("salaires")
        self.f.salaires.v_page.set("calcul")
        self.c.depuis("salaires")
        self.c.montrer("salaires/assurances")
        self.assertEqual(self.au_milieu(), "salaires/assurances")
        self.c.btn_retour.invoke()
        self.assertEqual((self.onglet_ouvert(), self.f.salaires.v_page.get()), ("salaires", "calcul"))

    def test_toute_la_chaine(self):
        self.c.depuis("banques")
        self.c.btn_toute.invoke()
        self.f.tk.update()
        self.assertEqual(set(self.c.boites), set(CONTRATS))
        x0, y0, x1, y1 = map(float, self.c.toile.cget("scrollregion").split())
        self.assertTrue(all(b[0] >= x0 and b[1] >= y0 and b[2] <= x1 and b[3] <= y1 for b in self.c.boites.values()))

    def test_contrat_et_etat(self):
        self.f.montrer_onglet("salaires")
        self.f.salaires.v_page.set("calcul")
        self.c.depuis("salaires")
        textes = {cle: t.get("1.0", "end") for cle, t in self.c.contrat.items()}
        self.assertIn("Taux, plafonds et montants LPP ← Salaires 2. Assurances (✔ vérifié)", textes["entre"])
        self.assertIn("Net calculé → Salaires 6. Réconciliation", textes["sort"])
        self.assertIn("Salaires Excel fiduciaire", textes["change"])
        self.assertIn(chaine.A_VERIFIER, self.c.lbl_etat.cget("text"))

    def test_la_case_devient_verte_apres_la_verification(self):
        self.f.montrer_onglet("salaires")
        self.f.salaires.v_page.set("calcul")
        self.f.salaires._montrer()
        with mock.patch("reconsigliere.bandeau_verification.simpledialog") as d:
            d.askstring.return_value = "contrôlé"
            self.f.salaires.bandeau._agir()
        self.c.depuis("salaires")
        etats = {c.cle: c.etat.statut for c in self.c.vue.cases}
        self.assertEqual((etats["salaires/calcul"], etats["ext/polices"]), (chaine.VERIFIEE, chaine.VERIFIEE))

    # -------------------------------------------------------- la règle du vert et ce que dit la vue

    def couleurs(self, w):
        """[(texte, couleur)] de tout ce que montre une partie de la fenêtre."""
        for x in w.winfo_children():
            for option in ("background", "foreground", "highlightbackground"):
                try:
                    yield x.winfo_class(), option, str(x.cget(option))
                except tk.TclError:
                    pass
            if x.winfo_class() == "Treeview":
                for item in x.get_children():
                    for t in x.item(item, "tags"):
                        for option in ("background", "foreground"):
                            yield x.item(item, "values")[:1], option, str(x.tag_configure(t, option))
            yield from self.couleurs(x)

    def pages(self):
        for cle, contrat in CONTRATS.items():
            if contrat.genre == PAGE:
                montrer_page(self.f, cle, 2025)
                self.f.tk.update()
                yield cle, contrat.onglet

    def test_rien_n_est_vert_quand_rien_n_est_verifie(self):
        shutil.rmtree(config.DOSSIER_VERIFICATIONS)
        config.DOSSIER_VERIFICATIONS.mkdir()
        self.remplir()
        for cle, onglet in self.pages():
            for quoi, option, couleur in self.couleurs(self.f.cadres[onglet].master):
                if (onglet, option, couleur) == ("salaires", "background", onglet_fiches.ECART_NUL):
                    continue   # un écart de 0, seule exception demandée par V (D128)
                rgb = [v // 256 for v in self.f.tk.winfo_rgb(couleur)] if couleur else [0, 0, 0]
                self.assertFalse(rgb[1] >= rgb[0] + 12 and rgb[1] >= rgb[2] + 12, (cle, quoi, option, couleur))

    def remplir(self):
        """Des données partout où une case pourrait devenir verte."""
        e = employes.creer("Employé A")
        vide = {s: [] for s in employes.SECTIONS}
        employes.enregistrer(e, 2025, {**vide, "contrats": [{"debut": "2025-01-01", "fin": None, "salaire": 12.0, "taux": 100.0, "document": None}]})
        impot_source.ecrire(2025, [{"nom": "Employé A", "PBI": [1] * 12, "PNR": [None] * 12, "IS": [1] * 12, "Barème": [None] * 12,
                                    "Cor": [None] * 12, "annee": {}}])

    def test_aucune_page_ne_repete_la_chaine_en_haut(self):
        for cle, onglet in self.pages():
            textes = [str(x.cget("text")) for x in self.etiquettes(self.f.cadres[onglet].master)]
            self.assertFalse([t for t in textes if t in ("Ce qui entre", "Où ça va")], cle)

    def etiquettes(self, w):
        for x in w.winfo_children():
            if x.winfo_class() in ("Label", "TLabel"):
                yield x
            yield from self.etiquettes(x)

    def test_la_vue_dit_ce_qui_entre_combien_est_verifie_et_ou_ca_va(self):
        for cle, onglet in self.pages():
            self.c.depuis(onglet)
            textes = {zone: t.get("1.0", "end") for zone, t in self.c.contrat.items()}
            self.assertTrue(all(CONTRATS[x].titre in textes["entre"] for x in avant(cle)), cle)
            self.assertTrue(all(CONTRATS[x].titre in textes["sort"] for x in apres(cle)), cle)
        verification.revoquer("assurances/laa/2025")
        montrer_page(self.f, "salaires/calcul", 2025)
        self.c.depuis("salaires")
        self.assertIn("Salaires 2. Assurances (6 page(s) vérifiée(s) sur 7)", self.c.contrat["entre"].get("1.0", "end"))

    def test_un_clic_sur_un_nom_ouvre_la_page_ou_le_dossier(self):
        montrer_page(self.f, "salaires/calcul", 2025)
        self.c.depuis("salaires")
        self.f.tk.update()
        with mock.patch.object(self.f, "_ouvrir") as ouvrir:
            self.cliquer("entre", "ext/paie")
        ouvrir.assert_called_once_with(config.DOSSIER_SALAIRES)
        self.cliquer("entre", "salaires/assurances")
        self.assertEqual(page_affichee(self.f, "salaires"), ("salaires/assurances", 2025))

    def cliquer(self, zone, cle):
        t = self.c.contrat[zone]
        t.see(t.tag_ranges(f"vers {cle}")[0])
        self.f.tk.update()
        x, y, large, haut = t.bbox(t.tag_ranges(f"vers {cle}")[0])
        t.event_generate("<Motion>", x=x + 1, y=y + haut // 2)
        t.event_generate("<Button-1>", x=x + 1, y=y + haut // 2)
        self.f.tk.update()


if __name__ == "__main__":
    unittest.main()
