"""La télécommande dans la fenêtre : une demande de Claude, faite devant V. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import json
import sys
import unittest
from unittest import mock
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

import assurances_fictives  # noqa: E402
import banques_fictives  # noqa: E402
import pdf_fictif  # noqa: E402
import releves_fictifs as rf  # noqa: E402
from employes_fictifs import contrat, verifier  # noqa: E402
from reconsigliere import assurances, config, employes, impot_source, lpp, telecommande, verification  # noqa: E402
from reconsigliere.affichage import px  # noqa: E402
from reconsigliere.banques import journal, officiel, releve, travail  # noqa: E402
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
        maintenant = datetime.now().astimezone().isoformat()
        ordre = {"ordre_le": maintenant} if action == "verrouiller" else {}
        demande = {c: v for c, v in {"id": ident, "pc": "PC1", "le": maintenant, "action": action, **ordre, **suite}.items() if v is not None}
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


class Banques(Cas):
    COMPTE = "ZKB-CHF"

    def corriger(self, *changements, **suite):
        return self.demander("corriger_banque", compte=self.COMPTE, annee=2025, mots="corrige", **suite,
                             changements=[dict(zip(("numero", "champ", "avant", "apres"), c)) for c in changements])

    def ligne(self, numero):
        return next(l for l in travail.construire(self.COMPTE, 2025)["lignes"] if l["numero"] == numero)

    def lots(self):
        return journal.lire(self.COMPTE, 2025)[0]

    def test_corrige_la_ligne_devant_v_et_l_annule(self):
        banque = self.ligne("3")["partenaire"]
        r = self.corriger(("3", "categorie", "", "Loyer"), ("3", "partenaire", banque, "Régie Fictive"))
        self.assertEqual((r["etat"], r["message"], r["montre"]["page"]), ("faite", "", "banques"))
        l = self.ligne("3")
        self.assertEqual((l["categorie"], l["partenaire"], l["etats"]["categorie"]), ("Loyer", "Régie Fictive", "validé"))
        self.assertEqual(self.f.banques.arbre_travail.selection(), ("3",))
        self.assertIn("N° 3, catégorie", self.bande())
        self.assertEqual((self.lots()[0]["auteur"], self.lots()[0]["demande"]), ("V", "corrige"))
        self.boutons()["Annuler"].invoke()
        l = self.ligne("3")
        self.assertEqual((l["categorie"], l["partenaire"], l["etats"]["partenaire"]), ("", banque, ""))
        self.assertIn("Annulé", self.bande())

    def test_un_seul_changement_refuse_et_rien_n_est_ecrit(self):
        bon = ("3", "categorie", "", "Loyer")
        for faux in (("999", "note", "", "x"), ("3", "montant", "", "1"), ("3", "note", "autre chose", "x"), bon, ("3", "note", "", "")):
            with self.subTest(faux):
                r = self.corriger(bon, faux)
                self.assertEqual((r["etat"], self.lots()), ("refusée", []))
        self.assertEqual(self.demander("corriger_banque", compte=self.COMPTE, annee=2025, mots="x", changements=[{"numero": 3}])["etat"], "refusée")

    def test_le_refus_dit_ce_que_v_voit(self):
        r = self.corriger(("3", "partenaire", "Autre SA", "X"))
        self.assertIn(f"affichée est « {self.ligne('3')['partenaire']} » et non « Autre SA »", r["message"])

    def test_accepter_une_proposition(self):
        journal.ecrire(self.COMPTE, 2025, [{"numero": "3", "champ": "categorie", "ancienne": "", "nouvelle": "Loyer", "etat": "proposé", "motif": "x"}],
                       "Reconsigliere", "")
        self.assertEqual(self.corriger(("3", "categorie", "Loyer", "Loyer"))["etat"], "faite")
        self.assertEqual(self.ligne("3")["etats"]["categorie"], "validé")
        self.assertIn("proposé", self.bande())
        self.assertEqual(self.corriger(("3", "categorie", "Loyer", "Loyer"))["etat"], "refusée")
        self.assertEqual(self.demander("annuler", demande="d-0001", mots="annule")["etat"], "faite")
        self.assertEqual(self.ligne("3")["etats"]["categorie"], "proposé")

    def test_annuler_est_refuse_si_la_ligne_a_change_depuis(self):
        self.corriger(("3", "categorie", "", "Loyer"), ("3", "note", "", "a"))
        self.corriger(("3", "note", "a", "b"))
        self.assertEqual(self.demander("annuler", demande="d-0001", mots="annule")["etat"], "refusée")
        self.assertEqual((self.ligne("3")["categorie"], self.ligne("3")["note"]), ("Loyer", "b"))

    def test_une_page_verrouillee_refuse(self):
        banques_fictives.verifier()
        avant = sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))
        r = self.corriger(("3", "categorie", "", "Loyer"))
        self.assertEqual((r["etat"], self.lots(), sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))), ("refusée", [], avant))

    def test_un_filtre_ne_cache_pas_la_ligne_changee(self):
        self.demander("montrer", page="banques", annee=2025, compte=self.COMPTE)
        self.f.banques.v_recherche.set("introuvable")
        self.corriger(("3", "categorie", "", "Loyer"))
        self.assertEqual(self.f.banques.arbre_travail.selection(), ("3",))

    def test_aller_a_une_ligne_ou_a_une_date(self):
        b = self.f.banques
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")   # la taille du PC de V, quel que soit l'écran de l'essai
        for page, arbre in (("banques", b.arbre_travail), ("releve_bancaire", b.arbre_ecritures)):
            for ou, attendu in (({"ligne": "3"}, ("3",)), ({"ligne": "2.1"}, ("2.1",)), ({"date": "10.12.2025"}, ("3",)), ({"date": "11.12.2025"}, ("3",))):
                with self.subTest((page, ou)):
                    b.v_recherche.set("introuvable")
                    r = self.demander("montrer", page=page, compte=self.COMPTE, annee=2025, **ou)
                    self.assertEqual((r["etat"], r["message"], arbre.selection()), ("faite", "", attendu))
                    self.assertEqual([l["numero"] for l in r["montre"]["lignes"]], list(attendu))
                    self.attendre()
                    self.attendre()
                    place = arbre.bbox(attendu[0])
                    self.assertTrue(place and place[1] + place[3] <= arbre.winfo_height(), place)   # visible en entier
                    self.assertTrue(page == "banques" or b.arbre_mois.bbox("12"))

    def test_par_employe(self):
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")   # sinon le nom du haut est coupé sur un petit écran
        self.corriger(("3", "note", "", "x"))   # V était dans Travail
        r = self.demander("montrer", page="banques", annee=2025, employe="Exemple Alice")
        self.assertEqual((r["etat"], r["message"], r["montre"]["vue"]), ("faite", "", "employes"))
        self.assertEqual((r["montre"]["employe"], self.nom_en_haut()), ("Alice Exemple", "Alice Exemple"))
        self.assertEqual(self.f.banques.arbre_employes.selection(), ("Alice Exemple",))
        self.assertEqual(len(self.f.banques.arbre_versements.get_children()), 1)
        self.assertNotIn("lignes", r["montre"])
        self.assertEqual(self.demander("montrer", page="banques", annee=2025, vue="employes")["etat"], "faite")
        r = self.demander("montrer", page="banques", annee=2025, compte=self.COMPTE, ligne="3")
        self.assertEqual((r["etat"], r["montre"].get("vue"), self.nom_en_haut()), ("faite", None, ""))

    def test_par_employe_impossible_ne_bouge_rien(self):
        avant = self.n.ici
        for suite in ({"employe": "Inconnu Jean"}, {"vue": "x"}, {"vue": "employes", "ligne": "3"}, {"employe": "Alice Exemple", "annee": 2026},
                      {"vue": "employes", "compte": "X"}):
            with self.subTest(suite):
                r = self.demander("montrer", page="banques", **{"annee": 2025, **suite})
                self.assertEqual((r["etat"], self.n.ici), ("refusée", avant))

    def test_changer_une_etiquette_garde_le_reste_de_la_note(self):
        self.corriger(("4.1", "note", "", "Vu avec V"))
        r = self.demander("montrer", page="banques", annee=2025, employe="Alice Exemple")
        v, = r["montre"]["versements"]
        self.assertEqual((v["compte"], v["numero"]), (self.COMPTE, "4.1"))
        r = self.corriger(("4.1", "etiquettes", v["etiquettes"], "Salaire novembre, Bonus"))
        self.assertEqual((r["etat"], r["message"], r["montre"]["employe"]), ("faite", "", "Alice Exemple"))
        self.assertEqual(r["montre"]["versements"][0]["etiquettes"], "Salaire novembre + Bonus")
        self.assertEqual(self.ligne("4.1")["note"], "Étiquettes : Salaire novembre, Bonus; Vu avec V")
        self.assertEqual(self.f.banques.arbre_versements.selection(), ("ZKB-CHF 4.1",))
        self.assertIn(f"étiquettes : {v['etiquettes']} → Salaire novembre + Bonus", self.bande())
        self.boutons()["Annuler"].invoke()
        self.assertEqual((self.ligne("4.1")["note"], self.f.banques.versements_montres()), ("Vu avec V", [v]))

    def test_une_etiquette_impossible_est_refusee(self):
        self.demander("montrer", page="banques", annee=2025, employe="Alice Exemple")
        bonne = self.f.banques.versements_montres()[0]["etiquettes"]
        for x in (("3", "etiquettes", "", "Bonus"), ("4.1", "etiquettes", "autre", "Bonus"), ("4.1", "etiquettes", bonne, "a.b"), ("4.1", "etiquettes", bonne, "")):
            with self.subTest(x):
                self.assertEqual((self.corriger(x)["etat"], self.lots()), ("refusée", []))

    def test_un_mois_s_ouvre_a_son_premier_jour(self):
        b = self.f.banques
        self.f.tk.geometry(f"{px(1440)}x{px(560)}")   # basse : les écritures du mois dépassent, quelle que soit la police
        self.demander("montrer", page="releve_bancaire", compte=self.COMPTE, annee=2025, mois=12)
        self.attendre()
        b.arbre_ecritures.yview_moveto(1)
        self.assertGreater(b.arbre_ecritures.yview()[0], 0)
        b.choisir_mois(11)
        self.attendre()
        self.demander("montrer", page="releve_bancaire", compte=self.COMPTE, annee=2025, mois=12)
        self.attendre()
        self.assertEqual(b.arbre_ecritures.yview()[0], 0)

    def test_redemander_le_meme_mois_remonte_a_son_premier_jour(self):
        b = self.f.banques
        self.f.tk.geometry(f"{px(1440)}x{px(560)}")   # basse : les écritures du mois dépassent, quelle que soit la police
        self.demander("montrer", page="releve_bancaire", compte=self.COMPTE, annee=2025, mois=12)
        self.attendre()
        b.arbre_ecritures.yview_moveto(1)
        self.assertGreater(b.arbre_ecritures.yview()[0], 0)
        self.demander("montrer", page="releve_bancaire", compte=self.COMPTE, annee=2025, mois=12)
        self.attendre()
        self.assertEqual(b.arbre_ecritures.yview()[0], 0)

    def test_le_nom_en_haut_suit_la_liste_des_employes(self):
        """Quelle que soit la façon dont la ligne est choisie : clic, clavier, ou liste relue."""
        self.f.tk.geometry(f"{px(1800)}x{px(800)}")   # large : le nom tient en entier, quelle que soit la police
        self.attendre()
        self.demander("montrer", page="banques", annee=2025, employe="Alice Exemple")
        b, haut = self.f.banques, self.f.choix_annee.lbl_employe
        self.assertEqual(haut.cget("text"), "Alice Exemple")
        autre = next(n for n in b.arbre_employes.get_children() if n not in ("Alice Exemple", "Sans nom"))
        b.arbre_employes.selection_set(autre)
        self.attendre()
        self.assertEqual((haut.cget("text"), b.lbl_employe.cget("text").split(" : ")[0]), (autre, autre))

    def test_annuler_deux_etiquettes_de_suite(self):
        self.demander("montrer", page="banques", annee=2025, employe="Alice Exemple")
        texte = lambda: next(v["etiquettes"] for v in self.f.banques.versements_montres() if v["numero"] == "4.1")
        depart = texte()
        premiere, seconde = (self.corriger(("4.1", "etiquettes", texte(), x)) for x in ("Salaire novembre", "Bonus"))
        self.assertEqual((premiere["etat"], seconde["etat"], texte()), ("faite", "faite", "Bonus"))
        for ident, attendu in ((seconde["id"], "Salaire novembre"), (premiere["id"], depart)):
            r = self.demander("annuler", demande=ident, mots="annule")
            self.assertEqual((r["etat"], texte()), ("faite", attendu), r["message"])

    def test_corriger_un_employe_lu_dans_le_libelle(self):
        self.demander("montrer", page="banques", annee=2025, compte=self.COMPTE)
        lu = self.f.banques.arbre_travail.set("4.1", 8)
        self.assertEqual(lu, "Alice Exemple")
        r = self.corriger(("4.1", "employe", lu, "Exemple Alice"))
        self.assertEqual((r["etat"], r["message"], self.ligne("4.1")["employe"]), ("faite", "", "Exemple Alice"))

    def test_une_ligne_ou_une_date_impossible_ne_bouge_rien(self):
        avant = self.n.ici
        bon = {"page": "banques", "compte": self.COMPTE, "annee": 2025}
        for suite in ({**bon, "ligne": "99"}, {**bon, "date": "2025-12-10"}, {**bon, "date": "10.12.2024"}, {**bon, "date": "10.12.2025", "ligne": "3"},
                      {"page": "banques", "ligne": "3"}, {"page": "employes", "ligne": "3"}, {**bon, "page": "releve_bancaire", "mois": 1, "ligne": "3"}):
            with self.subTest(suite):
                self.assertEqual((self.demander("montrer", **suite)["etat"], self.n.ici), ("refusée", avant))

    def test_ajouter_un_releve(self):
        rf.excel(self.d / "fichiers" / "BCV CHF.xlsx", rf.BCV)
        r = self.demander("ajouter_releve", fichier="BCV CHF.xlsx", mots="ajoute")
        self.assertEqual((r["etat"], r["montre"]["page"], r["montre"]["compte"]), ("faite", "releve_bancaire", "BCV-CHF"))
        self.assertEqual(len(officiel.lire("BCV-CHF", 2025)["lignes"]), 3)
        self.assertNotIn("Annuler", self.boutons())

    def test_un_releve_impossible_est_refuse(self):
        rf.excel(self.d / "fichiers" / "inconnu.xlsx", rf.BCV)
        (self.d / "fichiers" / "x.csv").write_text("n'importe quoi", encoding="utf-8")
        for nom in ("inconnu.xlsx", "x.csv", "absent.csv", "../zkb.csv"):
            with self.subTest(nom):
                self.assertEqual(self.demander("ajouter_releve", fichier=nom, mots="ajoute")["etat"], "refusée")
        self.assertEqual(self.demander("ajouter_releve", fichier="inconnu.xlsx", compte="BCV-CHF", mots="ajoute")["etat"], "faite")


class Assurances(Cas):
    def setUp(self):
        super().setUp()
        self.a = self.s.assurances

    def modifier(self, *changements, assurance="ac", annee=2025, **suite):
        return self.demander("modifier_assurance", assurance=assurance, annee=annee, changements=list(changements), mots="change", **suite)

    def taux(self, avant, apres, code="AC SAL", des=1):
        return {"faire": "changer", "des": des, "code": code, "avant": avant, "apres": apres}

    def deverrouiller(self, *cles):
        for cle in cles or ("ac",):
            verification.revoquer(assurances.page(cle, 2025))

    def valeurs(self, cle="ac", annee=2025):
        return [(p["des"], p["valeurs"]) for p in (assurances.lire(cle, annee) or {"periodes": []})["periodes"]]

    def test_change_un_taux_devant_v_et_l_annule(self):
        self.deverrouiller()
        f = assurances.chemin("ac", 2025)
        avant = json.loads(f.read_text(encoding="utf-8"))
        r = self.modifier(self.taux("1.1", "1,2"))
        self.assertEqual((r["etat"], r["message"], self.a.lieu(), self.valeurs()[0][1]["AC SAL"]), ("faite", "", ("ac", 2025), 1.2))
        self.assertEqual((self.a.entourees, self.a.vars["AC SAL"].get()), (["AC SAL"], "1.20"))
        self.assertIn("1.10 % → 1.20 %", self.bande())
        self.boutons()["Annuler"].invoke()
        self.assertEqual((json.loads(f.read_text(encoding="utf-8")), self.a.vars["AC SAL"].get()), (avant, "1.10"))

    def test_tout_ou_rien(self):
        self.deverrouiller()
        avant = self.valeurs()
        bon = self.taux("1.1", "1.2")
        for faux in (self.taux("9", "1"), self.taux("1.1", "abc"), self.taux("1.1", "1", code="X"), self.taux("1.1", "1", des=5), {"faire": "x"},
                     {"faire": "serie", "des": 1}, {"faire": "retirer_serie", "des": 1}, {"faire": "employe", "nom": "Rossi Paul"},
                     {"faire": "pdf", "fichier": "absent.pdf"}, {**bon, "de_trop": 1}):
            with self.subTest(faux):
                self.assertEqual((self.modifier(bon, faux)["etat"], self.valeurs()), ("refusée", avant))
        (self.d / "fichiers" / "faux.pdf").write_text("pas un PDF", encoding="utf-8")
        self.assertEqual((self.modifier(bon, {"faire": "pdf", "fichier": "faux.pdf"})["etat"], self.valeurs()), ("refusée", avant))
        self.question.askyesno.assert_not_called()

    def test_une_serie_des_juillet(self):
        self.deverrouiller()
        self.assertEqual(self.modifier({"faire": "serie", "des": 7}, self.taux("1.1", "1.3", des=7))["etat"], "faite")
        self.assertEqual([(d, v["AC SAL"]) for d, v in self.valeurs()], [(1, 1.1), (7, 1.3)])
        self.assertEqual(self.a.vars["AC SAL"].get(), "1.30")   # la série changée est à l'écran
        self.assertEqual(self.modifier({"faire": "retirer_serie", "des": 7})["etat"], "faite")
        self.assertEqual(len(self.valeurs()), 1)

    def test_un_employe_de_la_lpp(self):
        self.deverrouiller("lpp")
        r = self.modifier({"faire": "employe", "nom": "Nouveau Luc"}, self.taux("", "250", code="Nouveau Luc|SAL"), assurance="lpp")
        self.assertEqual((r["etat"], self.valeurs("lpp")[0][1]["Nouveau Luc|SAL"]), ("faite", 250.0))
        self.assertIn("Nouveau Luc", self.bande())
        self.assertEqual(self.modifier({"faire": "retirer_employe", "nom": "Nouveau Luc"}, assurance="lpp")["etat"], "faite")
        self.assertNotIn("Nouveau Luc|SAL", self.valeurs("lpp")[0][1])

    def test_un_pdf_joint_aussi_aux_autres_assurances_de_la_caisse(self):
        self.deverrouiller(*assurances_fictives.TAUX)
        pdf_fictif.ecrire_pdf(self.d / "fichiers" / "caisse.pdf", [["Notice fictive"]])
        avant = assurances.brutes(2025)
        self.assertEqual(self.modifier({"faire": "pdf", "fichier": "caisse.pdf"}, assurance="avs")["etat"], "faite")
        apres = assurances.brutes(2025)
        self.assertGreater(len([c for c in avant if avant[c] != apres[c]]), 1)
        self.boutons()["Annuler"].invoke()
        self.assertEqual(assurances.brutes(2025), avant)

    def test_annuler_est_refuse_si_v_a_change_la_page_depuis(self):
        self.deverrouiller()
        self.modifier(self.taux("1.1", "1.2"))
        self.a.vars["AC EMP"].set("1.4")
        self.a._enregistrer()
        self.assertEqual(self.demander("annuler", demande="d-0001", mots="annule")["etat"], "refusée")
        self.assertEqual(self.valeurs()[0][1]["AC EMP"], 1.4)

    def test_une_page_verrouillee_refuse(self):
        avant = sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))
        self.assertEqual(self.modifier(self.taux("1.1", "1.2"))["etat"], "refusée")
        self.assertEqual((self.valeurs()[0][1]["AC SAL"], sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))), (1.1, avant))

    def proposition(self):
        """Une page jamais enregistrée : elle montre les taux repris du classeur de paie."""
        if verification.etat(assurances.page("ac", 2025)).verifiee:
            self.deverrouiller()
        assurances.chemin("ac", 2025).unlink(missing_ok=True)
        self.demander("montrer", page="salaires/assurances", assurance="ac", annee=2025)
        self.assertTrue(self.a._modifie())

    def test_une_proposition_ne_fait_pas_attendre_claude(self):
        self.proposition()
        for page in ("banques", "salaires/assurances", "salaires/calcul"):
            with self.subTest(page):
                self.assertEqual(self.demander("montrer", page=page, annee=2025)["etat"], "faite")
        self.question.askyesno.assert_not_called()

    def test_une_proposition_se_quitte_sans_question(self):
        for geste in (self.a.fermer, lambda: self.f.choix_annee.choisir(2026), lambda: self.lateral(8), self.f._demander_fermeture):
            with self.subTest(geste):
                self.proposition()
                with mock.patch.object(self.f, "_fermer") as fermer:
                    self.clic(geste)
                self.question.askyesno.assert_not_called()
        fermer.assert_called_once()

    def test_ce_que_v_a_ecrit_sur_une_proposition_se_quitte_avec_une_question(self):
        self.proposition()
        self.a.vars["AC SAL"].set("9")
        self.question.askyesno.return_value = False
        self.a.fermer()
        self.question.askyesno.assert_called_once()
        self.assertEqual(self.a.vars["AC SAL"].get(), "9")

    def test_ce_que_v_tape_sur_une_proposition_n_est_jamais_touche(self):
        self.proposition()
        self.a.vars["AC SAL"].set("9")
        self.assertEqual(self.demander("montrer", page="banques", annee=2025)["etat"], "en attente")
        self.assertEqual(self.a.vars["AC SAL"].get(), "9")

    def test_une_proposition_reprise_est_dite_et_s_annule(self):
        self.proposition()
        taux = self.a.vars["AC SAL"].get()
        r = self.modifier(self.taux(taux, "1.2"))
        self.assertEqual((r["etat"], r["changements"][-1]["quoi"]), ("faite", "Repris du classeur de paie"))
        self.boutons()["Annuler"].invoke()
        self.assertFalse(assurances.chemin("ac", 2025).exists())



class LppParMois(Cas):
    """Un employé de la LPP, ses douze mois et leurs cadenas."""
    modifier, taux, deverrouiller, valeurs = Assurances.modifier, Assurances.taux, Assurances.deverrouiller, Assurances.valeurs
    LPP = {"page": "salaires/assurances", "assurance": "lpp", "annee": 2025}

    def setUp(self):
        super().setUp()
        self.a = self.s.assurances
        self.deverrouiller("lpp")
        self.nom = lpp.noms(assurances.lire("lpp", 2025)["periodes"], "valeurs")[0]
        self.montant = f"{self.valeurs('lpp')[0][1][f'{self.nom}|SAL']:g}"

    def montrer(self, **suite):
        return self.demander("montrer", **{**self.LPP, "employe": self.nom, **suite})

    def cadenas(self, action="verrouiller", mois=3, **suite):
        return self.demander(action, **{**self.LPP, "employe": self.nom, "mots": "verrouille mars", **suite}, **({"mois": mois} if mois else {}))

    def verifie(self, mois=3):
        return verification.etat(lpp.page(self.nom, 2025, mois)).verifiee

    def historique(self):
        return sorted(config.DOSSIER_VERIFICATIONS.rglob("*"))

    def test_ouvre_un_employe_puis_la_liste(self):
        r = self.montrer(employe=" ".join(reversed(self.nom.split())))
        self.assertEqual((r["etat"], r["message"], r["montre"]["employe"], self.a.lieu()), ("faite", "", self.nom, ("lpp", 2025, self.nom)))
        self.assertEqual(self.demander("montrer", **self.LPP)["montre"].get("employe", ""), "")

    def test_ce_qui_ne_s_ouvre_pas(self):
        self.assertIn("n'y est pas en 2025", self.montrer(employe="Inconnu Luc")["message"])
        for faux in ({"assurance": "ac"}, {"mois": 13}):
            with self.subTest(faux):
                self.assertEqual(self.montrer(**faux)["etat"], "refusée")
        self.assertEqual(self.demander("montrer", page="salaires/assurances", annee=2025, employe=self.nom)["etat"], "refusée")

    def test_verrouiller_sur_ordre_puis_deverrouiller_un_mois(self):
        self.assertIn(f"{self.nom}, mars 2025", self.cadenas()["message"])
        self.assertEqual(verification.etat(lpp.page(self.nom, 2025, 3)).evenement["par"], "Claude, sur ordre de V")
        self.assertEqual((self.reponse(f"d-{self.n_demande:04}")["etat"], self.verifie(), self.verifie(4)), ("faite", True, False))
        self.assertEqual(self.demander("lire")["mois_verrouilles"], {self.nom: [3]})
        self.assertIn("déjà", self.cadenas()["message"])
        self.assertEqual((self.cadenas("deverrouiller")["etat"], self.verifie()), ("en attente", True))
        self.boutons()["Déverrouiller"].invoke()
        self.assertFalse(self.verifie())

    def test_non_n_ouvre_rien(self):
        self.cadenas()
        avant = self.historique()
        self.cadenas("deverrouiller")
        self.boutons()["Non"].invoke()
        self.assertEqual(self.historique(), avant)

    def test_un_employe_sans_mois_ne_verrouille_jamais_toute_l_annee(self):
        avant = self.historique()
        self.assertEqual(self.cadenas(mois=None)["etat"], "refusée")
        self.assertEqual(self.demander("verrouiller", **self.LPP, mois=3, mots="verrouille")["etat"], "refusée")
        self.assertEqual(self.historique(), avant)

    def test_un_mois_vide_ou_une_annee_verrouillee(self):
        self.modifier({"faire": "employe", "nom": "Nouveau Luc"}, assurance="lpp")
        self.assertIn("montant manque", self.cadenas(employe="Nouveau Luc")["message"])
        self.modifier({"faire": "retirer_employe", "nom": "Nouveau Luc"}, assurance="lpp")
        verification.verifier(assurances.page("lpp", 2025), assurances.lire("lpp", 2025))
        self.assertIn("année", self.cadenas()["message"])

    def test_une_demande_ne_change_pas_un_mois_verrouille(self):
        lpp.verrouiller(2025, self.nom, [3])
        avant = self.valeurs("lpp")
        for faux in ([self.taux(self.montant, "999", code=f"{self.nom}|SAL")], [{"faire": "retirer_employe", "nom": self.nom}]):
            with self.subTest(faux):
                r = self.modifier(*faux, assurance="lpp")
                self.assertEqual((r["etat"], self.valeurs("lpp"), self.verifie()), ("refusée", avant, True))
                self.assertIn("ce mois est verrouillé", r["message"])
        r = self.modifier({"faire": "serie", "des": 4}, self.taux(self.montant, "999", code=f"{self.nom}|SAL", des=4), assurance="lpp")
        self.assertEqual((r["etat"], self.verifie(), len(self.valeurs("lpp"))), ("faite", True, 2))

    def test_annuler_ne_change_pas_un_mois_verrouille_depuis(self):
        self.modifier(self.taux(self.montant, "999", code=f"{self.nom}|SAL"), assurance="lpp")
        fait, avant = f"d-{self.n_demande:04}", self.valeurs("lpp")
        lpp.verrouiller(2025, self.nom, [3])
        self.assertEqual((self.demander("annuler", demande=fait, mots="annule")["etat"], self.valeurs("lpp")), ("refusée", avant))

    def test_recopier_saute_un_mois_verrouille(self):
        lpp.verrouiller(2025, self.nom, [3])
        self.modifier({"faire": "serie", "des": 5}, self.taux(self.montant, "999", code=f"{self.nom}|SAL", des=5), assurance="lpp")
        self.montrer()
        with mock.patch("reconsigliere.vue_lpp.messagebox.askyesnocancel", return_value=True):
            self.a.lpp._recopier(5)
            self.a.lpp._recopier(1)
        self.a._enregistrer()
        self.assertTrue(self.verifie())
        self.assertEqual(lpp.avancement(2025)[2], False)


class Cadenas(Cas):
    """Verrouiller : tout de suite, sur l'ordre de V écrit dans la discussion. Déverrouiller : la question est posée dans le programme."""

    def verrou(self, action="deverrouiller", **suite):
        return self.demander(action, **{"page": "employes", "employe": "Rossi Paul", "annee": 2025, "mots": "verrouille Paul", **suite})

    def verifiee(self):
        return verification.etat(employes.page(PAUL, 2025)).verifiee

    def test_un_ordre_de_v_verrouille_sans_clic(self):
        ordre = (datetime.now().astimezone() - timedelta(hours=1)).replace(microsecond=0)
        r = self.verrou("verrouiller", mots="Verrouille ce qui est juste", ordre_le=ordre.isoformat())
        self.assertEqual((r["etat"], self.verifiee(), r["montre"]["verifiee"], "Verrouiller" in self.boutons()), ("faite", True, True, False))
        e = verification.etat(employes.page(PAUL, 2025)).evenement
        self.assertEqual((e["par"], e["ordre"]), ("Claude, sur ordre de V", {"mots": "Verrouille ce qui est juste", "le": ordre.isoformat()}))
        self.assertEqual(e["explication"], f"Verrouillé par Claude, sur ordre de V du {ordre:%d.%m.%Y à %H:%M} : « Verrouille ce qui est juste »")
        self.assertIn("sur ordre de V", self.bande())
        self.assertEqual(self.e.bandeau.lbl_detail.cget("text"), e["explication"])
        j = self.e.bandeau._journal()
        self.addCleanup(j.fenetre.destroy)
        self.assertEqual(j.arbre.item("0", "values")[1], "Vérifiée par Claude, sur ordre de V")

    def test_sans_ordre_ou_avec_un_vieil_ordre_rien_n_est_verrouille(self):
        heure = datetime.now().astimezone()
        for faux in ({"ordre_le": None}, {"ordre_le": "hier"}, {"ordre_le": (heure - timedelta(hours=25)).isoformat()},
                     {"ordre_le": (heure + timedelta(hours=1)).isoformat()}, {"mots": " "}):
            with self.subTest(faux):
                self.assertEqual((self.verrou("verrouiller", **faux)["etat"], self.verifiee()), ("refusée", False))

    def test_un_clic_de_v_ne_porte_pas_la_mention_de_claude(self):
        self.verrou("verrouiller")
        verification.revoquer(employes.page(PAUL, 2025))
        verification.verifier(employes.page(PAUL, 2025), employes.du_jour(2025)[PAUL])
        self.assertNotIn("par", verification.etat(employes.page(PAUL, 2025)).evenement)

    def test_une_saisie_commencee_fait_attendre_le_verrou(self):
        self.f.montrer_onglet("employes")
        self.e.aller((2025, PAUL))
        self.e.vars["contrats", 0, "taux"].set("80")
        self.assertEqual((self.verrou("verrouiller")["etat"], self.verifiee()), ("en attente", False))

    def test_deverrouiller_attend_le_clic_de_v(self):
        verifier(PAUL, 2025)
        self.assertEqual(self.verrou()["etat"], "en attente")
        self.p.regarder()
        self.assertTrue(self.verifiee())
        self.assertIn("Rossi Paul, 2025", self.bande())
        self.boutons()["Déverrouiller"].invoke()
        self.assertEqual((self.verifiee(), self.reponse("d-0001")["etat"]), (False, "faite"))

    def test_le_bouton_de_la_page_repond_a_la_question(self):
        verifier(PAUL, 2025)
        self.verrou()
        self.e.bandeau._agir()
        self.p.regarder()
        r = self.reponse("d-0001")
        self.assertEqual((r["etat"], r["message"], self.bande()), ("faite", "Déverrouillé par V avec le bouton de la page.", ""))

    def test_non_ou_une_autre_page_annule(self):
        verifier(PAUL, 2025)
        self.verrou()
        self.boutons()["Non"].invoke()
        self.assertEqual((self.reponse("d-0001")["etat"], self.verifiee(), self.bande()), ("refusée", True, ""))
        self.verrou()
        self.f.montrer_onglet("banques")
        self.clic()
        self.p.regarder()
        self.assertEqual((self.reponse("d-0002")["etat"], self.verifiee(), self.bande()), ("abandonnée", True, ""))

    def test_une_autre_demande_remplace_la_question(self):
        verifier(PAUL, 2025)
        self.verrou()
        self.demander("montrer", page="banques")
        self.assertEqual((self.reponse("d-0001")["etat"], self.reponse("d-0002")["etat"], self.verifiee()), ("abandonnée", "faite", True))

    def test_deja_verrouillee_ou_pas_possible(self):
        verifier(PAUL, 2025)
        self.assertEqual(self.verrou("verrouiller")["etat"], "refusée")
        self.assertEqual(self.verrou(employe="Blanc Anne")["etat"], "refusée")
        self.assertEqual(self.demander("verrouiller", page="employes", mots="x", annee=2025)["etat"], "refusée")

    def test_dix_minutes_sans_reponse_annulent_la_question(self):
        verifier(PAUL, 2025)
        self.verrou()
        self.p.regarder(datetime.now().astimezone() + timedelta(seconds=599))
        self.assertIn("Déverrouiller", self.boutons())
        self.p.regarder(datetime.now().astimezone() + timedelta(seconds=601))
        self.assertEqual((self.reponse("d-0001")["etat"], self.verifiee(), self.bande()), ("abandonnée", True, ""))

    def mois(self, action, mois, **suite):
        return self.demander(action, page="releve_bancaire", compte="ZKB-CHF", annee=2025, mois=mois, mots="verrouille jusqu'à novembre", **suite)

    def verrouilles(self):
        return [m for m in range(1, 13) if verification.etat(releve.page("ZKB-CHF", 2025, m)).verifiee]

    def test_les_mois_du_releve_bancaire(self):
        self.assertIn("ZKB-CHF jusqu'à novembre 2025 : verrouillé par Claude, sur ordre de V.", self.mois("verrouiller", 11)["message"])
        self.assertEqual({verification.etat(releve.page("ZKB-CHF", 2025, m)).evenement["par"] for m in range(1, 12)}, {"Claude, sur ordre de V"})
        self.assertEqual((self.verrouilles(), self.reponse("d-0001")["etat"]), (list(range(1, 12)), "faite"))
        self.assertEqual(self.reponse("d-0001")["montre"]["mois_verrouilles"], list(range(1, 12)))
        self.mois("deverrouiller", 11)
        self.assertEqual(self.bande(), "Déverrouiller ZKB-CHF novembre 2025 ?")
        self.boutons()["Déverrouiller"].invoke()
        self.assertEqual(self.verrouilles(), list(range(1, 11)))

    def test_un_autre_mois_choisi_annule_la_question(self):
        self.mois("verrouiller", 11)
        self.mois("deverrouiller", 11)
        self.f.banques.choisir_mois(3)
        self.p.regarder()
        self.assertEqual((self.reponse("d-0002")["etat"], self.verrouilles(), self.bande()), ("abandonnée", list(range(1, 12)), ""))

    def test_un_mois_qui_ne_se_verrouille_pas(self):
        self.assertIn("il faut", self.demander("verrouiller", page="releve_bancaire", compte="ZKB-CHF", annee=2025, mots="x")["message"])
        self.assertEqual(self.mois("deverrouiller", 5)["etat"], "refusée")
        self.assertIn("1 à 12", self.mois("verrouiller", 13)["message"])
        self.assertIn("1 à 12", self.demander("montrer", page="employes", mois=3)["message"])
        self.assertEqual(self.verrouilles(), [])

    def test_les_mois_de_l_impot(self):
        r = self.demander("verrouiller", page="impot_source", annee=2025, mois=11, mots="verrouille l'impôt jusqu'à novembre")
        self.assertEqual((r["etat"], r["message"][:46]), ("faite", "Salaires 3. Impôt à la source, jusqu'à novembr"))
        self.assertEqual((list(impot_source.verrous(2025)), r["montre"]["mois_verrouilles"]), (list(range(1, 12)),) * 2)
        self.assertEqual({e.evenement["par"] for e in impot_source.verrous(2025).values()}, {"Claude, sur ordre de V"})
        self.demander("deverrouiller", page="impot_source", annee=2025, mois=4, mots="ouvre avril")
        self.boutons()["Déverrouiller"].invoke()
        self.assertNotIn(4, impot_source.verrous(2025))
        self.assertEqual(self.demander("verrouiller", page="impot_source", annee=2025, mois=3, mots="x")["etat"], "refusée")   # déjà fait

    def test_l_impot_sans_mois_ne_verrouille_pas_l_annee(self):
        self.assertIn("il faut « mois »", self.demander("verrouiller", page="impot_source", annee=2025, mots="x")["message"])
        self.assertIn("1 à 12", self.demander("verrouiller", page="impot_source", annee=2025, mois=13, mots="x")["message"])
        verification.verifier("impot_source/2025", impot_source.contenu(2025))   # un verrou d'avant la version 0.42.0
        self.demander("deverrouiller", page="impot_source", annee=2025, mots="x")
        self.boutons()["Déverrouiller"].invoke()
        self.assertFalse(verification.etat("impot_source/2025").verifiee)

    def test_les_autres_pages(self):
        verifier(ANNE, 2025)
        self.demander("verrouiller", page="salaires/employes", employe="Blanc Anne", annee=2025, mots="x")
        self.assertTrue(verification.etat("salaires/employes/blanc-anne/2025").verifiee)


del Gestes   # sinon ses essais tournent une deuxième fois ici

if __name__ == "__main__":
    unittest.main()
