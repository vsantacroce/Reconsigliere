"""La télécommande dans la fenêtre : une demande de Claude, faite devant V. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import json
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from employes_fictifs import contrat, verifier  # noqa: E402
from reconsigliere import config, employes, telecommande, verification  # noqa: E402
from reconsigliere.affichage import px  # noqa: E402
from reconsigliere.banques import releve  # noqa: E402
from reconsigliere.contrats import CONTRATS, PAGE  # noqa: E402
from test_fenetre_retour import ECRAN, Gestes  # noqa: E402

PAUL, ANNE = "rossi-paul", "blanc-anne"


@unittest.skipUnless(ECRAN, "pas d'écran")
class Cas(Gestes):
    def setUp(self):
        super().setUp()
        self.p = self.f.pilote
        self.n_demande = 0
        self.d = config.RACINE / "telecommande"

    def demander(self, action, regarder=True, **suite):
        self.n_demande += 1
        ident = f"d-{self.n_demande:04}"
        demande = {"id": ident, "pc": "PC1", "le": datetime.now().astimezone().isoformat(), "action": action, **suite}
        (self.d / "demandes" / f"{ident}.json").write_text(json.dumps(demande), encoding="utf-8")
        if regarder:
            self.p.regarder()
        return self.reponse(ident)

    def reponse(self, ident):
        f = self.d / "reponses" / f"{ident}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def changer(self, *changements, employe="Rossi Paul", annee=2025, **suite):
        return self.demander("modifier_employe", employe=employe, annee=annee, changements=list(changements), mots="change-le", **suite)

    def salaire(self, avant="60000", apres="75'000", **suite):
        return self.changer({"faire": "changer", "section": "contrats", "ligne": 1, "champ": "salaire", "avant": avant, "apres": apres}, **suite)

    def bande(self):
        return self.p.lbl.cget("text") if self.p.bande.winfo_manager() else ""

    def boutons(self):
        return {b.cget("text"): b for b in self.p.boutons}

    def nom_en_haut(self):
        lbl = self.f.choix_annee.lbl_employe
        return lbl.cget("text") if lbl.winfo_manager() else ""


class Montrer(Cas):
    def test_un_employe_son_nom_en_haut_et_retour(self):
        self.f.montrer_onglet("banques")
        self.clic()
        r = self.demander("montrer", page="employes", employe="Rossi Paul", annee=2025)
        self.assertEqual((r["etat"], r["montre"]["page"], r["montre"]["employe"], r["montre"]["annee"]), ("faite", "employes", "Rossi Paul", 2025))
        self.assertEqual((self.e.lieu(), self.f.choix_annee.valeur, self.nom_en_haut()), ((2025, PAUL), 2025, "Rossi Paul"))
        self.assertIn("Claude a affiché cette page", self.bande())
        self.boutons()["◀ Revenir à ma page"].invoke()
        self.assertEqual((self.n.ici[1], self.f.choix_annee.valeur, self.nom_en_haut(), self.bande()), ("banques", 2026, "", ""))

    def test_toutes_les_pages_du_programme_s_ouvrent(self):
        for cle, c in CONTRATS.items():
            if c.genre == PAGE:
                with self.subTest(cle):
                    r = self.demander("montrer", page=cle, annee=2025)
                    self.assertEqual((r["etat"], r["message"], r["montre"]["page"]), ("faite", "", cle))

    def test_l_employe_dans_les_autres_pages(self):
        for cle in ("impot_source", "controle_canton", "salaires/employes"):
            with self.subTest(cle):
                r = self.demander("montrer", page=cle, annee=2025, employe="Rossi Paul")
                self.assertEqual((r["etat"], r["montre"].get("employe"), self.nom_en_haut()), ("faite", "Rossi Paul", "Rossi Paul"))

    def test_un_compte_et_une_assurance(self):
        compte = next(iter(self.f.banques._relire_choix()))
        r = self.demander("montrer", page="banques", annee=2025, compte=compte)
        self.assertEqual((r["etat"], self.f.banques._compte()), ("faite", compte))
        r = self.demander("montrer", page="salaires/assurances", annee=2025, assurance="avs")
        self.assertEqual((r["etat"], self.s.assurances.lieu()), ("faite", ("avs", 2025)))

    def test_ce_qui_n_existe_pas_est_refuse_et_rien_ne_bouge(self):
        avant = self.n.ici
        for suite in ({"page": "employes", "employe": "Inconnu Jean"}, {"page": "banques", "compte": "X"}, {"page": "brevets", "employe": "Rossi Paul"},
                      {"page": "salaires/assurances", "assurance": "x"}, {"page": "employes", "annee": 1850}, {"page": "employes", "compte": "X"}):
            with self.subTest(suite):
                r = self.demander("montrer", **suite)
                self.assertEqual((r["etat"], self.n.ici, self.bande()), ("refusée", avant, ""))

    def test_lire_dit_ce_qui_est_a_l_ecran(self):
        self.demander("montrer", page="employes", employe=PAUL, annee=2025)
        r = self.demander("lire")
        self.assertEqual((r["montre"]["employe"], r["cases"]["contrats"][0]["salaire"]), ("Rossi Paul", "60000"))
        self.assertIn("Vérifier et verrouiller…", r["texte"])
        self.assertIn("5'000.00", " ".join(r["texte"]))


class NomEnHaut(Cas):
    def test_suit_les_gestes_de_v(self):
        self.f.montrer_onglet("employes")
        self.clic()
        self.assertEqual(self.nom_en_haut(), "")
        self.e.ouvrir(ANNE, 2025)
        self.clic()
        self.assertEqual(self.nom_en_haut(), "Blanc Anne")
        self.f.montrer_onglet("banques")
        self.clic()
        self.assertEqual(self.nom_en_haut(), "")

    def test_un_nom_long_laisse_la_place_a_l_annee(self):
        a = self.f.choix_annee
        a.ecrire_employe("Nom Très Long " * 12, 500)
        self.assertTrue(a.lbl_employe.cget("text").endswith("…"))
        self.assertLessEqual(a.lbl_employe.winfo_reqwidth(), 500)


class Attendre(Cas):
    def en_saisie(self):
        self.f.montrer_onglet("employes")
        self.e.ouvrir(PAUL, 2025)
        self.e.vars["contrats", 0, "taux"].set("80")

    def test_une_saisie_de_v_n_est_jamais_touchee(self):
        self.en_saisie()
        r = self.demander("montrer", page="banques", annee=2025)
        self.assertEqual((r["etat"], self.e.lieu(), self.e.vars["contrats", 0, "taux"].get()), ("en attente", (2025, PAUL), "80"))
        self.assertIn("Claude attend", self.bande())
        self.p.regarder()
        self.assertEqual(self.reponse("d-0001")["etat"], "en attente")
        self.boutons()["Enregistrer"].invoke()
        self.p.regarder()
        self.assertEqual((self.reponse("d-0001")["etat"], self.n.ici[1], employes.lire(PAUL)["contrats"][0]["taux"]), ("faite", "banques", 80.0))
        self.question.askyesno.assert_not_called()

    def test_apres_dix_minutes_la_demande_est_abandonnee(self):
        self.en_saisie()
        self.demander("montrer", page="banques")
        self.p.regarder(datetime.now().astimezone() + timedelta(seconds=601))
        self.assertEqual((self.reponse("d-0001")["etat"], self.bande(), self.e.saisie_en_attente()), ("abandonnée", "", True))

    def test_une_petite_fenetre_ouverte_fait_attendre(self):
        import tkinter as tk
        petite = tk.Toplevel(self.f.tk)
        self.f.tk.update()
        self.assertEqual(self.demander("montrer", page="banques")["etat"], "en attente")
        petite.destroy()
        self.p.regarder()
        self.assertEqual(self.reponse("d-0001")["etat"], "faite")


class Modifier(Cas):
    def test_change_la_case_enregistre_et_note_la_valeur_d_avant(self):
        r = self.salaire()
        self.assertEqual((r["etat"], r["message"], r["cases"]["contrats"][0]["salaire"]), ("faite", "", "75000"))
        self.assertEqual(employes.lire(PAUL)["contrats"][0]["salaire"], 75000)
        self.assertEqual((self.e.lieu(), self.e.vars["contrats", 0, "salaire"].get()), ((2025, PAUL), "75000"))
        self.assertIn("60'000", self.bande())
        self.assertIn("75'000", self.bande())
        x, = telecommande.lire_journal()
        self.assertEqual((x["etat"], x["demande"]["mots"], len(x["changements"])), ("faite", "change-le", 1))

    def test_une_case_plus_bas_dans_la_page_devient_visible(self):
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")
        self.changer({"faire": "ajouter", "section": "primes", "valeurs": {"mois": "11.2025", "montant": "1000"}})
        self.f.tk.update()
        case, toile = self.e.entrees["primes", 0, "montant"], self.e.grille_mois.master.master
        haut, bas = toile.winfo_rooty(), toile.winfo_rooty() + toile.winfo_height()
        self.assertTrue(haut <= case.winfo_rooty() < bas, f"case à {case.winfo_rooty()}, page visible de {haut} à {bas}, défilée à {toile.yview()}")

    def test_les_douze_mois_restent_visibles_avec_la_bande(self):
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")
        self.changer({"faire": "changer", "section": "contrats", "ligne": 1, "champ": "salaire", "avant": "60000", "apres": "75000"},
                     {"faire": "ajouter", "section": "contrats", "valeurs": {"debut": "01.07.2025", "salaire": "80000", "taux": "100"}})
        self.f.tk.update()
        toile = self.e.grille_mois.master.master
        self.assertNotEqual(self.bande(), "")
        self.assertLessEqual(self.e.grille_mois.winfo_reqheight(), toile.winfo_height())

    def test_annuler_remet_le_fichier_a_l_identique(self):
        """Une fiche d'avant la version 0.26.0 n'a ni choix ni vacances : elle les perd de nouveau."""
        f = employes.chemin(PAUL)
        ancienne = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if k != "choix"}
        f.write_text(json.dumps(ancienne), encoding="utf-8")
        self.salaire()
        self.boutons()["Annuler"].invoke()
        self.assertEqual(json.loads(f.read_text(encoding="utf-8")), ancienne)

    def test_un_refus_ne_touche_pas_a_l_historique_des_verifications(self):
        verifier(PAUL, 2025)
        avant = sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))
        self.assertEqual(self.salaire()["etat"], "refusée")
        self.assertEqual(self.demander("retirer_employe", employe="Rossi Paul", mots="x")["etat"], "refusée")
        self.assertEqual(sorted(config.DOSSIER_VERIFICATIONS.rglob("*")), avant)
        self.assertEqual([x["etat"] for x in telecommande.lire_journal()], ["refusée", "refusée"])

    def test_annuler_remet_la_valeur_d_avant(self):
        self.salaire()
        self.boutons()["Annuler"].invoke()
        self.assertEqual((employes.lire(PAUL)["contrats"][0]["salaire"], self.e.vars["contrats", 0, "salaire"].get()), (60000, "60000"))
        self.assertEqual([x["annule"] for x in telecommande.lire_journal()], ["d-0001", ""])
        self.assertEqual(self.demander("annuler", demande="d-0001", mots="annule")["etat"], "refusée")

    def test_annuler_refuse_si_v_a_change_l_employe_depuis(self):
        self.salaire()
        self.e.vars["contrats", 0, "taux"].set("80")
        self.e._enregistrer()
        r = self.demander("annuler", demande="d-0001", mots="annule")
        self.assertEqual((r["etat"], employes.lire(PAUL)["contrats"][0]["salaire"]), ("refusée", 75000))

    def test_une_valeur_qui_n_est_plus_celle_attendue_est_refusee(self):
        r = self.salaire(avant="58000")
        self.assertEqual((r["etat"], employes.lire(PAUL)["contrats"][0]["salaire"], self.e.saisie_en_attente()), ("refusée", 60000, False))
        self.assertIn("60'000", r["message"])

    def test_tout_ou_rien_sans_petite_fenetre(self):
        r = self.changer({"faire": "changer", "section": "contrats", "ligne": 1, "champ": "salaire", "avant": "60000", "apres": "75000"},
                         {"faire": "changer", "section": "contrats", "ligne": 1, "champ": "taux", "avant": "100", "apres": "150"})
        self.assertEqual((r["etat"], employes.lire(PAUL)["contrats"][0]["salaire"], self.e.saisie_en_attente()), ("refusée", 60000, False))
        self.assertIn("1 à 100", r["message"])
        self.question.showerror.assert_not_called()

    def test_ajouter_ferme_le_contrat_d_avant_et_le_dit(self):
        r = self.changer({"faire": "ajouter", "section": "contrats", "valeurs": {"debut": "01.07.2025", "salaire": "80000", "taux": "100"}},
                         {"faire": "ajouter", "section": "etat_civil", "valeurs": {"debut": "01.05.2025", "etat": "marié(e)"}})
        self.assertEqual((r["etat"], r["message"]), ("faite", ""))
        self.assertEqual([(x["debut"], x["fin"]) for x in employes.lire(PAUL)["contrats"]], [("2025-01-01", "2025-06-30"), ("2025-07-01", None)])
        self.assertIn(("", "30.06.2025"), [(x["avant"], x["apres"]) for x in telecommande.lire_journal()[0]["changements"]])

    def test_retirer_une_ligne_et_choisir_le_contrat_d_un_mois(self):
        self.changer({"faire": "ajouter", "section": "contrats", "valeurs": {"debut": "01.07.2025", "salaire": "80000", "taux": "100"}})
        r = self.changer({"faire": "mois", "mois": 7, "avant": 2, "apres": 1})
        self.assertEqual((r["etat"], employes.lire(PAUL)["choix"]["2025-07"]), ("faite", "2025-01-01"))
        self.assertEqual(self.changer({"faire": "retirer", "section": "contrats", "ligne": 2, "avant": "01.08.2025"})["etat"], "refusée")
        r = self.changer({"faire": "retirer", "section": "contrats", "ligne": 2, "avant": "01.07.2025"})
        self.assertEqual((r["etat"], len(employes.lire(PAUL)["contrats"])), ("faite", 1))

    def test_attacher_un_pdf_depose_pour_ca(self):
        (self.d / "fichiers" / "contrat.pdf").write_bytes(b"%PDF-1.4 essai")
        r = self.changer({"faire": "pdf", "ligne": 1, "fichier": "contrat.pdf"})
        self.assertEqual((r["etat"], employes.lire(PAUL)["contrats"][0]["document"]["nom"]), ("faite", "contrat.pdf"))
        self.assertEqual(self.changer({"faire": "pdf", "ligne": 1, "fichier": "../../entrees/x.pdf"})["etat"], "refusée")

    def test_une_demande_mal_ecrite_est_refusee(self):
        for x in ({"faire": "x"}, "texte", {"faire": "changer", "section": "contrats", "ligne": 9, "champ": "salaire", "avant": "1", "apres": "2"},
                  {"faire": "changer", "section": "contrats", "ligne": 1, "champ": "document", "avant": "", "apres": "x"},
                  {"faire": "changer", "section": "contrats", "ligne": 1, "champ": "salaire", "avant": "60000", "apres": 75000},
                  {"faire": "ajouter", "section": "primes", "valeurs": {}}, {"faire": "ajouter", "section": "primes", "valeurs": {"x": "1"}},
                  {"faire": "mois", "mois": 13, "avant": 1, "apres": 1}, {"faire": "changer", "section": "contrats", "ligne": 0, "champ": "taux", "avant": "100", "apres": "80"}):
            with self.subTest(x):
                r = self.changer(x)
                self.assertEqual((r["etat"], self.e.saisie_en_attente()), ("refusée", False))
                self.assertNotIn("inattendue", r["message"])

    def test_une_page_verrouillee_refuse(self):
        verifier(PAUL, 2025)
        r = self.salaire()
        self.assertEqual((r["etat"], employes.lire(PAUL)["contrats"][0]["salaire"]), ("refusée", 60000))
        self.assertIn("vérifiée", r["message"])
        self.assertEqual(telecommande.lire_journal()[0]["etat"], "refusée")

    def test_nouvel_employe_puis_retire(self):
        r = self.demander("nouvel_employe", nom="Weber Lea", annee=2026, mots="ajoute Lea")
        self.assertEqual((r["etat"], self.e.lieu(), self.nom_en_haut()), ("faite", (2026, "weber-lea"), "Weber Lea"))
        self.assertEqual(self.demander("nouvel_employe", nom="Weber Lea", annee=2026, mots="ajoute Lea")["etat"], "refusée")
        r = self.demander("retirer_employe", employe="Weber Lea", mots="retire Lea")
        self.assertEqual((r["etat"], "weber-lea" in employes.liste(), self.e.employe), ("faite", False, ""))

    def test_la_liste_de_ce_que_claude_a_fait(self):
        self.salaire()
        self.boutons()["Tout ce que Claude a fait"].invoke()
        t = self.p.liste.arbre
        self.assertEqual(len(t.get_children()), 1)
        self.assertIn("75'000", " ".join(map(str, t.item(t.get_children()[0], "values"))))
        self.p.liste.fenetre.destroy()


class Cadenas(Cas):
    def verrou(self, action="verrouiller", **suite):
        return self.demander(action, **{"page": "employes", "employe": "Rossi Paul", "annee": 2025, "mots": "verrouille Paul", **suite})

    def verifiee(self):
        return verification.etat(employes.page(PAUL, 2025)).verifiee

    def test_rien_sans_le_clic_de_v(self):
        self.assertEqual((self.verrou()["etat"], self.verifiee()), ("en attente", False))
        self.p.regarder()
        self.assertFalse(self.verifiee())
        self.assertIn("Rossi Paul, 2025", self.bande())
        self.boutons()["Verrouiller"].invoke()
        self.assertEqual((self.verifiee(), self.reponse("d-0001")["etat"], self.reponse("d-0001")["montre"]["verifiee"]), (True, "faite", True))
        self.assertEqual(self.verrou("deverrouiller")["etat"], "en attente")
        self.assertTrue(self.verifiee())
        self.boutons()["Déverrouiller"].invoke()
        self.assertEqual((self.verifiee(), self.reponse("d-0002")["etat"]), (False, "faite"))

    def test_non_ou_une_autre_page_annule(self):
        self.verrou()
        self.boutons()["Non"].invoke()
        self.assertEqual((self.reponse("d-0001")["etat"], self.verifiee(), self.bande()), ("refusée", False, ""))
        self.verrou()
        self.f.montrer_onglet("banques")
        self.clic()
        self.p.regarder()
        self.assertEqual((self.reponse("d-0002")["etat"], self.verifiee(), self.bande()), ("abandonnée", False, ""))

    def test_une_autre_demande_remplace_la_question(self):
        self.verrou()
        self.demander("montrer", page="banques")
        self.assertEqual((self.reponse("d-0001")["etat"], self.reponse("d-0002")["etat"], self.verifiee()), ("abandonnée", "faite", False))

    def test_une_saisie_commencee_pendant_la_question_bloque_le_verrou(self):
        self.verrou()
        self.e.vars["contrats", 0, "taux"].set("80")
        self.boutons()["Verrouiller"].invoke()
        self.assertEqual((self.verifiee(), self.reponse("d-0001")["etat"], self.e.saisie_en_attente()), (False, "refusée", True))

    def test_deja_verrouillee_ou_pas_possible(self):
        verifier(PAUL, 2025)
        self.assertEqual(self.verrou()["etat"], "refusée")
        self.assertEqual(self.verrou("deverrouiller", employe="Blanc Anne")["etat"], "refusée")
        self.assertEqual(self.demander("verrouiller", page="employes", mots="x", annee=2025)["etat"], "refusée")
        self.assertIn("pas encore", self.demander("verrouiller", page="annee", mots="x", annee=2025)["message"])

    def test_dix_minutes_sans_reponse_annulent_la_question(self):
        self.verrou()
        self.p.regarder(datetime.now().astimezone() + timedelta(seconds=599))
        self.assertIn("Verrouiller", self.boutons())
        self.p.regarder(datetime.now().astimezone() + timedelta(seconds=601))
        self.assertEqual((self.reponse("d-0001")["etat"], self.verifiee(), self.bande()), ("abandonnée", False, ""))

    def mois(self, action, mois, **suite):
        return self.demander(action, page="releve_bancaire", compte="ZKB-CHF", annee=2025, mois=mois, mots="verrouille jusqu'à novembre", **suite)

    def verrouilles(self):
        return [m for m in range(1, 13) if verification.etat(releve.page("ZKB-CHF", 2025, m)).verifiee]

    def test_les_mois_du_releve_bancaire(self):
        self.assertEqual((self.mois("verrouiller", 11)["etat"], self.verrouilles()), ("en attente", []))
        self.assertEqual(self.bande(), "Verrouiller ZKB-CHF jusqu'à novembre 2025 ?")
        self.boutons()["Verrouiller"].invoke()
        self.assertEqual((self.verrouilles(), self.reponse("d-0001")["etat"]), (list(range(1, 12)), "faite"))
        self.assertEqual(self.reponse("d-0001")["montre"]["mois_verrouilles"], list(range(1, 12)))
        self.mois("deverrouiller", 11)
        self.assertEqual(self.bande(), "Déverrouiller ZKB-CHF novembre 2025 ?")
        self.boutons()["Déverrouiller"].invoke()
        self.assertEqual(self.verrouilles(), list(range(1, 11)))

    def test_un_autre_mois_choisi_annule_la_question(self):
        self.mois("verrouiller", 11)
        self.f.banques.choisir_mois(3)
        self.p.regarder()
        self.assertEqual((self.reponse("d-0001")["etat"], self.verrouilles(), self.bande()), ("abandonnée", [], ""))

    def test_un_mois_qui_ne_se_verrouille_pas(self):
        self.assertIn("il faut", self.demander("verrouiller", page="releve_bancaire", compte="ZKB-CHF", annee=2025, mots="x")["message"])
        self.assertEqual(self.mois("deverrouiller", 5)["etat"], "refusée")
        self.assertIn("1 à 12", self.mois("verrouiller", 13)["message"])
        self.assertIn("1 à 12", self.demander("montrer", page="employes", mois=3)["message"])
        self.assertEqual(self.verrouilles(), [])

    def test_les_autres_pages(self):
        r = self.demander("verrouiller", page="impot_source", annee=2025, mots="verrouille l'impôt")
        self.assertEqual((r["etat"], r["message"]), ("en attente", "La question est posée à V dans le programme."))
        self.boutons()["Verrouiller"].invoke()
        self.assertTrue(verification.etat("impot_source/2025").verifiee)
        verifier(ANNE, 2025)
        self.demander("verrouiller", page="salaires/employes", employe="Blanc Anne", annee=2025, mots="x")
        self.boutons()["Verrouiller"].invoke()
        self.assertTrue(verification.etat("salaires/employes/blanc-anne/2025").verifiee)


del Gestes   # sinon ses essais tournent une deuxième fois ici

if __name__ == "__main__":
    unittest.main()
