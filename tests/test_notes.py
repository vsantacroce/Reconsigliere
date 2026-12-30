"""Les notes : le fichier, l'endroit où elles se voient, les gestes de V et la télécommande. Fenêtre ignorée sans écran."""

import json
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402,F401

from employes_fictifs import verifier  # noqa: E402
from reconsigliere import config, employes, notes, telecommande, verification, vue_notes  # noqa: E402
from test_fenetre_pilote import ANNE, PAUL, Cas  # noqa: E402
from test_fenetre_retour import ECRAN  # noqa: E402

ASSURANCES = "salaires/assurances"


class Fichier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(tmp.name)

    def test_ecrire_modifier_effacer_garde_tout(self):
        n = notes.creer("  un ", PAUL, ASSURANCES, 2026)
        m = notes.modifier(n["id"], n["le"], notes.CLAUDE, texte="deux")
        self.assertEqual((m["texte"], m["employe"], m["annee"], m["par"], m["versions"][0]["texte"]), ("deux", PAUL, 2026, "Claude", "un"))
        notes.effacer(m["id"], m["le"])
        self.assertEqual(notes.lister(), ([], []))
        self.assertEqual(len(list(config.DOSSIER_NOTES.glob("*.json"))), 1)

    def test_une_note_changee_ailleurs_n_est_pas_remplacee(self):
        n = notes.creer("un")
        notes.modifier(n["id"], n["le"], texte="deux")
        for action in (lambda: notes.modifier(n["id"], n["le"], texte="trois"), lambda: notes.effacer(n["id"], n["le"])):
            with self.assertRaises(notes.NoteInvalide):
                action()
        self.assertEqual(notes.lister()[0][0]["texte"], "deux")

    def test_annuler_chaque_changement(self):
        n = notes.creer("un")
        m = notes.modifier(n["id"], n["le"], texte="deux")
        self.assertEqual(notes.annuler(m["id"], m["le"])["texte"], "un")
        n = notes.lire(n["id"])
        e = notes.effacer(n["id"], n["le"])
        self.assertFalse(notes.annuler(e["id"], e["le"])["effacee"])
        seule = notes.creer("trois")
        notes.annuler(seule["id"], seule["le"])
        self.assertEqual([x["texte"] for x in notes.lister()[0]], ["un"])

    def test_refus(self):
        for faire in (lambda: notes.creer("  "), lambda: notes.creer("a", page="inconnue"), lambda: notes.lire("../../autre"), lambda: notes.lire("20260101-000000-000000")):
            with self.assertRaises(notes.NoteInvalide):
                faire()

    def test_un_fichier_illisible_est_signale(self):
        notes.creer("un")
        (config.DOSSIER_NOTES / "20260101-000000-000000.json").write_text('{"id": "x"', encoding="utf-8")
        bonnes, abimees = notes.lister()
        self.assertEqual((len(bonnes), abimees), (1, ["20260101-000000-000000.json"]))

    def test_ou_une_note_se_voit(self):
        n = [notes.creer("a", PAUL, ASSURANCES, 2026)]
        for page, employe, annee, vue in ((ASSURANCES, "", 2026, True), (ASSURANCES, "", 2025, False), ("employes", PAUL, 2026, True),
                                          ("banques", "paul-rossi", 2026, True), ("employes", ANNE, 2026, False), (ASSURANCES, ANNE, 2026, False),
                                          ("employes", "", 2026, False)):
            with self.subTest(page=page, employe=employe, annee=annee):
                self.assertEqual(bool(notes.ici(n, page, employe, annee)), vue)
        self.assertTrue(notes.ici([notes.creer("b", page="banques")], "banques", ANNE, 2025))


@unittest.skipUnless(ECRAN, "pas d'écran")
class Fenetre(Cas):
    def setUp(self):
        super().setUp()
        self.message = mock.Mock()
        p = mock.patch.object(vue_notes, "messagebox", self.message)
        p.start()
        self.addCleanup(p.stop)
        self.v = self.f.notes

    def bande(self):
        if not self.v.bande.winfo_manager():
            return []
        return [w.cget("text") for ligne in self.v.bande.winfo_children() for w in (ligne.winfo_children() or [ligne])]

    def petite(self):
        return next(w for w in self.f.tk.winfo_children() if isinstance(w, vue_notes.FenetreNote))

    def test_v_ecrit_modifie_et_efface_a_la_main(self):
        self.f.montrer_onglet("employes")
        self.f.employes.aller((2026, PAUL))
        self.clic()
        self.v.btn_plus.invoke()
        w = self.petite()
        self.assertEqual((w.valeurs()["employe"], w.valeurs()["page"], w.valeurs()["annee"]), (PAUL, "employes", 2026))
        w.texte.insert("1.0", "Contrat à revoir")
        self.assertTrue(w.modifie())
        w.enregistrer()
        self.assertIn("Contrat à revoir", self.bande())
        self.assertEqual(self.v.btn_liste.cget("text"), "Notes (1)")
        self.v.ouvrir(notes.lister()[0][0]["id"])
        self.petite().texte.insert("end", " en 2027")
        self.petite().enregistrer()
        self.assertIn("Contrat à revoir en 2027", self.bande())
        self.v.ouvrir(notes.lister()[0][0]["id"])
        self.petite().effacer()
        self.assertEqual((self.bande(), notes.lister()[0]), ([], []))

    def test_une_note_vide_n_est_pas_ecrite_et_la_petite_fenetre_reste(self):
        self.v.btn_plus.invoke()
        self.petite().enregistrer()
        self.message.showwarning.assert_called_once()
        self.petite().destroy()

    def test_la_croix_demande_avant_de_perdre_une_note(self):
        self.v.btn_plus.invoke()
        self.petite().texte.insert("1.0", "à garder")
        self.message.askyesno.return_value = False
        self.petite().fermer()
        self.assertTrue(self.petite().winfo_exists())
        self.petite().destroy()

    def test_claude_ecrit_devant_v_puis_annule(self):
        texte = "Sous les seuils en 2026 : pas de LPP ni d'AVS."
        r = self.demander("noter", texte=texte, employe="Rossi Paul", page=ASSURANCES, annee=2026, mots="mets une note")
        self.assertEqual((r["etat"], r["montre"]["page"], r["montre"]["annee"]), ("faite", ASSURANCES, 2026))
        self.assertEqual(self.bande()[1:], ["", "Rossi Paul", texte])
        self.assertEqual(self.demander("lire")["notes"][0]["note"], r["note"])
        m = self.demander("modifier_note", note=r["note"], texte="Autre texte", mots="change")
        self.assertIn("Autre texte", self.bande())
        self.assertEqual(self.demander("annuler", demande=m["id"], mots="non")["etat"], "faite")
        self.assertIn(texte, self.bande())
        e = self.demander("effacer_note", note=r["note"], mots="efface")
        self.assertEqual(self.bande(), [])
        self.demander("annuler", demande=e["id"], mots="non")
        self.assertIn(texte, self.bande())

    def test_annuler_une_note_neuve_l_efface(self):
        r = self.demander("noter", texte="a", employe="Rossi Paul", annee=2026, mots="note")
        self.assertEqual((r["montre"]["page"], r["montre"]["employe"]), ("employes", "Rossi Paul"))
        self.assertEqual(self.demander("annuler", demande=r["id"], mots="non")["etat"], "faite")
        self.assertEqual(notes.lister()[0], [])

    def test_une_page_verrouillee_ne_bouge_pas(self):
        verifier(PAUL, 2025)
        page = employes.page(PAUL, 2025)
        dossiers = (config.DOSSIER_VERIFICATIONS, config.DOSSIER_EMPLOYES)
        photo = lambda: {f: f.read_bytes() for d in dossiers for f in d.rglob("*") if f.is_file()}  # noqa: E731
        avant = photo()
        r = self.demander("noter", texte="a", employe="Rossi Paul", page="employes", annee=2025, mots="note")
        self.assertEqual((r["etat"], photo() == avant), ("faite", True))
        self.assertTrue(verification.etat(page).verifiee)

    def test_refus_sans_rien_ecrire(self):
        for suite in ({"texte": "a", "employe": "Inconnu"}, {"texte": "a", "annee": 12}, {"texte": "a", "page": "inconnue"}, {}):
            self.assertEqual(self.demander("noter", mots="note", **suite)["etat"], "refusée")
        n = notes.creer("a")
        self.assertEqual(self.demander("modifier_note", note=n["id"], mots="x")["etat"], "refusée")
        self.assertEqual(notes.lister()[0], [n])

    def test_une_note_changee_sur_l_autre_pc_garde_les_deux_textes(self):
        n = notes.creer("un", page=ASSURANCES)
        self.v.ouvrir(n["id"])
        self.petite().texte.insert("end", " de V")
        f = config.DOSSIER_NOTES / f"{n['id']}.json"
        f.write_text(json.dumps({**n, "texte": "autre PC", "le": "2026-12-30T10:00:00+01:00"}), encoding="utf-8")
        self.petite().enregistrer()
        self.message.showwarning.assert_called_once()
        self.assertEqual((self.petite().valeurs()["texte"], notes.lire(n["id"])["texte"]), ("un de V", "autre PC"))
        self.message.askyesno.return_value = True
        self.petite().effacer()
        self.assertEqual(notes.lire(n["id"])["texte"], "autre PC")
        self.petite().destroy()
        self.demander("montrer", page=ASSURANCES, annee=2026)
        self.assertIn("autre PC", self.bande())

    def test_les_bandes_ont_partout_le_meme_ordre_et_les_onglets_la_meme_hauteur(self):
        notes.creer("a", PAUL, ASSURANCES, 2026)
        for suite in ({"page": ASSURANCES}, {"page": "employes", "employe": "Rossi Paul"}):
            self.demander("montrer", annee=2026, **suite)
            self.f.tk.update()
            self.assertLess(self.p.bande.winfo_y(), self.v.bande.winfo_y())
            self.assertLess(self.v.bande.winfo_y(), self.f.onglets.winfo_y())
        hauteurs = {b.winfo_height() for b in self.f.barre_onglets.winfo_children()}
        self.assertLessEqual(max(hauteurs) - min(hauteurs), 1)

    def test_une_chose_a_faire_se_coche_et_se_decoche(self):
        r = self.demander("noter", texte="Taux à corriger", etat="a_faire", page=ASSURANCES, annee=2026, mots="à corriger")
        self.assertIn("☐", self.bande())
        self.v.ouvrir_liste()
        self.v.cocher(notes.lire(r["note"]))
        self.f.tk.update()
        self.assertEqual((notes.lire(r["note"])["etat"], self.bande(), self.v.btn_liste.cget("text")), ("fait", [], "Notes"))
        self.assertEqual(len(self.v.liste.lignes.winfo_children()), 1)
        self.demander("modifier_note", note=r["note"], etat="a_faire", mots="pas encore")
        self.assertIn("☐", self.bande())
        self.assertEqual(self.demander("noter", texte="a", etat="peut-être", mots="x")["etat"], "refusée")

    def test_plusieurs_notes_laissent_la_place_a_la_page(self):
        for i in range(5):
            notes.creer(f"{i} " + "long " * 60, page=ASSURANCES)
        self.demander("montrer", page=ASSURANCES, annee=2026)
        self.assertEqual(len(self.v.bande.winfo_children()), vue_notes.MONTREES + 1)
        self.assertEqual(self.bande()[-1], "et 2 autres")

    def test_claude_attend_que_la_note_de_v_soit_fermee_mais_pas_la_liste(self):
        self.v.ouvrir_liste()
        self.assertEqual(self.demander("noter", texte="a", mots="note")["etat"], "faite")
        self.assertEqual(len(self.v.liste.lignes.winfo_children()), 1)
        self.v.btn_plus.invoke()
        self.f.tk.update()
        self.assertEqual(self.demander("noter", texte="b", mots="note")["etat"], "en attente")
        self.petite().destroy()


if __name__ == "__main__":
    unittest.main()
