"""La télécommande dans la fenêtre : fait devant V ce que V a demandé à Claude dans la discussion, par les mêmes fonctions que les boutons.

Une demande à la fois. Une saisie de V pas enregistrée fait attendre la demande. Un cadenas ne bouge que si V clique dans la bande.
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from tkinter import ttk

from .affichage import px, taille
from . import (annee_choisie, assurances, bandeau_verification, config, employes, exercices, impot_source, lpp, navigation, notes, onglet_etapes, presence, tableaux,
               telecommande, verification, vue_chaine, vue_notes)
from .banques import copie, depot, etiquettes, officiel, par_employe, releve, travail
from .changements import dire
from .contrats import CONTRATS
from .onglet_banques import EMPLOYES
from .onglet_impot_source import DETAIL
from .pilote_actions import Actions
from .telecommande import ABANDONNEE, ATTENTE, COMMENCEE, FAITE, REFUSEE, Refus

BLEU, FOND_BLEU, ORANGE, FOND_ORANGE = "#1d4ed8", "#eaf1ff", "#b35900", "#fff4e5"
# Ce qu'on peut ouvrir dans une page, en plus de son année.
ETIQUETTES = "etiquettes"   # se corrige comme un champ de Banques, et s'écrit dans la note de la ligne
DETAILS = {"employes": "employe", "controle_canton": "employe", "impot_source": "employe", "banques": "compte", "releve_bancaire": "compte",
           "salaires/assurances": "assurance", **{f"salaires/{p}": "employe" for p in ("employes", "paye", "calcul", "reconciliation")}}
LIGNES_LUES = 400   # valeur fixe : longueur d'une réponse à « lire »
ERREURS = (Refus, employes.SaisieInvalide, employes.FormatInconnu, verification.PageVerrouillee, OSError,
           assurances.SaisieInvalide, assurances.FormatInconnu, depot.PasAjoute, travail.CorrectionRefusee, travail.AnnulationImpossible, notes.NoteInvalide)


@dataclass
class Cadenas:
    """Le bouton du cadenas de ce qui est affiché : celui de la page, ou celui d'un mois du relevé bancaire."""
    titre: str
    alertes: list[str]
    verifiee: Callable[[], bool]
    empeche: Callable[[], str]   # pourquoi le bouton est gris ; vide : V peut cliquer
    agir: Callable[[], None]
    bilan: str = ""   # ce que V doit savoir du verrou


class Pilote:
    def __init__(self, parent, fenetre, avant) -> None:
        """`avant` : la bande se place juste au-dessus."""
        self.f, self.place = fenetre, avant
        self.pc = presence.nom_pc()
        self.attente: tuple[dict, datetime] | None = None    # la demande qui attend la saisie de V
        self.question: dict | None = None                    # le cadenas que V doit valider
        self.a_ecrire: list[Callable[[], None]] = []         # réponses et traces que OneDrive a refusées, à réécrire
        self.occupe = False
        self.lieu_bande: tuple | None = None                 # la bande disparaît quand V va ailleurs
        self.liste: Liste | None = None
        self.actions = Actions(self)
        self.bande = tk.Frame(parent, highlightthickness=1)
        self.lbl = tk.Label(self.bande, font=("Segoe UI", 12, "bold"), justify="left", anchor="w")
        self.cadre_boutons = tk.Frame(self.bande)
        self.cadre_boutons.pack(side="right", padx=px(6), pady=px(2))
        self.lbl.pack(side="left", fill="x", expand=True, padx=(px(12), 0), pady=px(3))
        self.lbl.bind("<Configure>", lambda e: self.lbl.configure(wraplength=max(200, e.width - 10)))   # valeur fixe : le texte va à la ligne
        self.boutons: list[tk.Button] = []

    # ------------------------------------------------------------ les demandes

    def ouvrir(self) -> None:
        """Le dossier de travail est choisi : ce qui était en cours à la dernière fermeture n'est pas refait."""
        self.attente = self.question = None
        try:
            telecommande.preparer()
            telecommande.fermer_les_interrompues(self.pc)
        except OSError:
            pass   # OneDrive occupé : la télécommande reprend au prochain regard

    def surveiller(self) -> None:
        self.f.tk.after(config.TELECOMMANDE_LECTURE * 1000, self.surveiller)  # valeur fixe : secondes en millisecondes
        try:
            self.regarder()
        except OSError:
            pass

    def regarder(self, maintenant: datetime | None = None) -> None:
        """Appelé chaque seconde : commence la demande suivante, si V n'est pas en train d'écrire."""
        if self.f.dossier is None or self.occupe:
            return
        self.occupe = True
        try:
            self._reecrire()
            self._suivre(maintenant or datetime.now().astimezone())
        finally:
            self.occupe = False

    def _suivre(self, maintenant: datetime) -> None:
        if self.question and not self.question["cadenas"].verifiee():   # V a répondu avec le bouton de la page
            q, self.question = self.question, None
            self.cacher()
            self._dire_ouvert(q, "Déverrouillé par V avec le bouton de la page.")
        if self.lieu_bande is not None and navigation.lieu(self.f) != self.lieu_bande and not self.attente:
            if self.question:
                self._abandonner_question("V est allé sur une autre page.")
            self.cacher()
        if self.question and self._lieu_exact() != self.question["lieu"]:   # un autre mois du même relevé
            self._abandonner_question("V a choisi autre chose dans la page.")
        if self.question and (maintenant - self.question["depuis"]).total_seconds() > config.TELECOMMANDE_ATTENTE:
            self._abandonner_question("V n'a pas répondu à la question.")
        if self.attente:
            demande, depuis = self.attente
            if not (raison := self.empeche()):
                self.attente = None
                self.cacher()
                self.executer(demande)
            elif (maintenant - depuis).total_seconds() > config.TELECOMMANDE_ATTENTE:
                self.attente = None
                self.cacher()
                self._finir(demande, ABANDONNEE, f"Toujours impossible après l'attente : {raison}.")
            return
        demande = next(iter(telecommande.a_faire(self.pc, maintenant)), None)
        if demande is None:
            return
        if self.question:
            self._abandonner_question("Une autre demande est arrivée avant la réponse de V.")
        if raison := self.empeche():
            self.attente = demande, maintenant
            self._repondre(demande, ATTENTE, f"Claude attend : {raison}.")
            boutons = [("Enregistrer", self._enregistrer_la_saisie)] if self._en_saisie() else []
            self.montrer_bande(f"Claude attend : {raison}.", [*boutons, ("Plus tard", self.cacher)], ORANGE, FOND_ORANGE)
        else:
            self.executer(demande)

    def _en_saisie(self):
        """La page qui a des cases pas enregistrées, affichée ou non."""
        a = self.f.salaires.assurances
        return self.f.employes if self.f.employes.saisie_en_attente() else a if a.saisie_en_attente() else None

    def empeche(self) -> str:
        """Pourquoi Claude ne doit toucher à rien maintenant. Vide : la place est libre."""
        if self._en_saisie():
            return "ta saisie n'est pas enregistrée"
        if self.f.en_cours:
            return "un traitement est en cours"
        listes = [x.fenetre for x in (self.liste, self.f.notes.liste) if x]   # elles montrent, V n'y écrit pas
        if self.f.tk.tk.call("grab", "current") or self._bloquee_par_windows() or any(
                isinstance(w, tk.Toplevel) and w not in listes and w.winfo_viewable() for w in self.f.tk.winfo_children()):
            return "une petite fenêtre est ouverte"
        return ""

    def _bloquee_par_windows(self) -> bool:
        """Une question ou un choix de fichier de Windows désactive la fenêtre, sans que Tk le sache."""
        return sys.platform.startswith("win") and not ctypes.windll.user32.IsWindowEnabled(ctypes.c_void_p(int(self.f.tk.wm_frame(), 16)))

    def _enregistrer_la_saisie(self) -> None:
        if page := self._en_saisie():
            page._enregistrer()

    def executer(self, demande: dict) -> None:
        """Fait une demande, et répond ce qui a vraiment été fait."""
        action = demande["action"]
        faire = {telecommande.MONTRER: self._montrer, telecommande.LIRE: self._lire, telecommande.MODIFIER: self._modifier,
                 telecommande.NOUVEAU: self._nouvel_employe, telecommande.RETIRER: self._retirer_employe, telecommande.ANNULER: self._annuler,
                 telecommande.CORRIGER: self._corriger_banque, telecommande.RELEVE: self._ajouter_releve, telecommande.ASSURANCE: self._modifier_assurance,
                 telecommande.LANCER: self.actions.lancer, telecommande.OUVRIR: self.actions.ouvrir, telecommande.JOURNAL: self.actions.ajouter_journal,
                 telecommande.ANNEE: self.actions.changer_annee, telecommande.REGLE: self.actions.changer_regle,
                 telecommande.NOTER: self._ecrire_note, telecommande.MODIFIER_NOTE: self._ecrire_note, telecommande.EFFACER_NOTE: self._ecrire_note,
                 telecommande.VERROUILLER: self._verrouiller, telecommande.DEVERROUILLER: self._demander_ouverture}[action]
        try:
            if action not in telecommande.SANS_TRACE:
                telecommande.repondre(demande["id"], self.pc, COMMENCEE)   # si cette ligne échoue, rien n'est commencé
            with verification.refus_ailleurs():
                suite = faire(demande)
        except ERREURS as e:
            self._finir(demande, REFUSEE, str(e))
        except Exception as e:  # noqa: BLE001 - une demande ne doit jamais arrêter le programme de V
            self._finir(demande, REFUSEE, f"Erreur inattendue ({type(e).__name__} : {e}). Lis la page avant de recommencer.")
        else:
            if suite is not None:   # None : la question est posée à V, ou un traitement tourne encore
                self._finir(demande, FAITE, **suite)

    # ------------------------------------------------------------ répondre

    def _reecrire(self) -> None:
        reste, self.a_ecrire = self.a_ecrire, []
        for ecrire in reste:
            self._essayer(ecrire)

    def _essayer(self, ecrire: Callable[[], None]) -> None:
        try:
            ecrire()
        except OSError:
            self.a_ecrire.append(ecrire)

    def _repondre(self, demande: dict, etat: str, message: str = "", **suite) -> None:
        montre = self.montre()
        self._essayer(lambda: telecommande.repondre(demande["id"], self.pc, etat, message, montre=montre, **suite))

    def _finir(self, demande: dict, etat: str, message: str = "", changements: list[dict] = (), donnees: dict | None = None, annule: str = "", **suite) -> None:
        if demande["action"] not in telecommande.SANS_TRACE:   # la trace d'abord : la réponse retire la demande
            self._essayer(lambda: telecommande.noter(demande, self.pc, etat, message, changements, donnees, annule))
        self._repondre(demande, etat, message, **({"changements": list(changements)} if changements else {}), **suite)

    def montre(self) -> dict:
        """Ce que la fenêtre affiche, lu sur elle."""
        onglet = navigation.lieu(self.f)[1]
        if onglet == navigation.CHAINE:
            return {"page": onglet}
        page, annee = vue_chaine.page_affichee(self.f, onglet)
        _nom, porteur = self.f.page_montree()
        bandeau = self._bandeau(page)
        trouve = {"page": page, "titre": CONTRATS[page].titre, "annee": annee, "annee_du_haut": self.f.choix_annee.valeur,
                  "employe": porteur.employe_montre() if hasattr(porteur, "employe_montre") else "",
                  "compte": self.f.banques._compte() if onglet == "banques" else "",
                  "assurance": self.f.salaires.assurances.cle if page == "salaires/assurances" else "",
                  "verifiee": bandeau.etat.verifiee if bandeau else None, "saisie_en_attente": self._en_saisie() is not None}
        if page == "releve_bancaire" and self.f.banques.mois:
            trouve |= {"mois": self.f.banques.mois_choisi, "mois_verrouilles": [m["mois"] for m in self.f.banques.mois if m["verrouille"]]}
        if page == "impot_source" and self.f.impot_source.fermes:
            trouve["mois_verrouilles"] = list(self.f.impot_source.fermes)
        if onglet == "banques" and trouve["compte"]:
            trouve["lignes"] = self.f.banques.lignes_choisies() or ""
            if self.f.banques.lieu()[2] == EMPLOYES:
                trouve |= {"vue": EMPLOYES, "versements": self.f.banques.versements_montres()}
        return {k: v for k, v in trouve.items() if v not in ("", None)}

    # ------------------------------------------------------------ montrer et lire

    @staticmethod
    def _employe(nom: str) -> str:
        cle = employes.cle(nom)
        if cle not in employes.liste():
            raise Refus(f"« {nom} » n'est pas dans la liste des employés : {', '.join(employes.liste()) or 'elle est vide'}.")
        return cle

    def _controler_endroit(self, page: str, annee: int, demande: dict) -> str:
        """Ce qu'il faut ouvrir dans la page, contrôlé avant que rien ne bouge."""
        if not annee_choisie.PREMIERE <= annee <= annee_choisie.DERNIERE:
            raise Refus(f"L'année {annee} n'est pas possible.")
        genre = DETAILS.get(page, "")
        if "vue" in demande or (page == "banques" and "employe" in demande):
            return self._controler_par_employe(page, annee, demande)
        lpp_employe = page == "salaires/assurances" and demande.get("assurance") == "lpp" and "employe" in demande
        if autre := next((c for c in ("employe", "compte", "assurance") if c in demande and c != genre and not (lpp_employe and c == "employe")), None):
            raise Refus(f"La page « {CONTRATS[page].titre} » n'ouvre pas de « {autre} ».")
        verrou_impot = page == "impot_source" and "employe" not in demande and demande.get("action") in (telecommande.VERROUILLER, telecommande.DEVERROUILLER)
        if "mois" in demande and not ((lpp_employe or verrou_impot or (page in ("releve_bancaire", "impot_source") and genre in demande))
                                      and 1 <= demande["mois"] <= len(releve.MOIS)):
            raise Refus("« mois » (1 à 12) sert seulement au relevé bancaire d'un compte, à l'impôt à la source et à un employé de la LPP.")
        voulu = demande.get(genre, "")
        if not voulu:
            return ""
        if genre == "employe":
            return self._employe(voulu)
        connus = list(self.f.banques._relire_choix()) if genre == "compte" else list(assurances.ASSURANCES)
        if voulu not in connus:
            raise Refus(f"« {voulu} » n'existe pas. Possible : {', '.join(connus)}.")
        return voulu

    def _controler_par_employe(self, page: str, annee: int, demande: dict) -> str:
        """« Par employé » réunit tous les comptes, mais s'affiche dans la page de l'un d'eux. Rend ce compte."""
        if page != "banques" or demande.get("vue", EMPLOYES) != EMPLOYES or any(c in demande for c in ("ligne", "date", "mois", "assurance")):
            raise Refus(f"« vue » vaut seulement « {EMPLOYES} », pour la page « banques », avec « employe » si tu en veux un.")
        self._versements(annee, demande)
        connus = [c for c, annees in self.f.banques._relire_choix().items() if annee in annees]
        compte = demande.get("compte") or (self.f.banques._compte() if self.f.banques._compte() in connus else connus[0])
        if compte not in connus:
            raise Refus(f"« {compte} » n'a pas de relevé en {annee}. Possible : {', '.join(connus)}.")
        return compte

    @staticmethod
    def _versements(annee: int, demande: dict) -> str:
        """Le nom de l'employé demandé, comme la liste l'écrit : l'ordre du nom et du prénom ne compte pas."""
        noms = [g["nom"] for g in par_employe.grouper(copie.du_jour(annee)[0])]
        if not noms:
            raise Refus(f"Il n'y a aucun versement à un employé en {annee}.")
        if "employe" not in demande:
            return ""
        voulu = sorted(employes.cle(demande["employe"]).split("-"))
        nom = next((n for n in noms if sorted(employes.cle(n).split("-")) == voulu), None)
        if nom is None:
            raise Refus(f"« {demande['employe']} » n'a reçu aucun versement en {annee}. Dans la liste : {', '.join(noms)}.")
        return nom

    def aller(self, demande: dict) -> None:
        """La page demandée, son année et ce qu'elle ouvre, par les mêmes chemins qu'un clic. V peut revenir en arrière."""
        f, page, annee = self.f, demande["page"], demande.get("annee", self.f.choix_annee.valeur)
        voulu = self._controler_endroit(page, annee, demande)
        lignes = self._lignes_voulues(page, annee, demande)
        f.navigation.noter()
        f.choix_annee.remettre(annee)
        vue_chaine.montrer_page(f, page, annee)
        ouvert = voulu
        if page == "employes":
            f.employes.aller((annee, voulu))
            ouvert = f.employes.employe
        elif page == "salaires/assurances":
            f.salaires.assurances.aller((voulu, annee) if voulu else ())
            if "employe" in demande:
                self._ouvrir_lpp(demande["employe"], annee)
        elif page == "banques" and ("vue" in demande or "employe" in demande):
            f.banques.aller((voulu, annee, EMPLOYES))
            if nom := self._versements(annee, demande):
                f.banques.choisir_employe(nom)
        elif voulu and page in ("banques", "releve_bancaire"):
            f.banques.aller((voulu, annee, f.banques.v_page.get()))
            if "mois" in demande and not f.banques.choisir_mois(demande["mois"]):
                raise Refus(f"« {voulu} » n'a pas de relevé en {annee}.")
            if lignes:
                if page == "releve_bancaire":
                    f.banques.choisir_mois(int(lignes[0]["date"][5:7]))
                if not f.banques.montrer_lignes([l["numero"] for l in lignes]):
                    raise Refus("La page est ouverte, mais cette ligne n'y est pas.")
        elif voulu and "mois" in demande:   # le petit détail d'un chiffre, ouvert après la bande
            if (voulu, demande["mois"]) not in f.salaires.impot_source.montants:
                raise Refus(f"Il n'y a pas de chiffre pour « {demande['employe']} » ce mois-là.")
        elif voulu:
            ouvert = self._ouvrir_employe(page, annee, voulu)
        f.choix_annee.montrer_bande()
        f.navigation.noter()
        self._devant()
        if ouvert != voulu:
            raise Refus(f"La page est ouverte, mais « {demande[DETAILS[page]]} » n'y est pas en {annee}.")

    def _ouvrir_lpp(self, voulu: str, annee: int) -> None:
        """Les douze mois d'un employé de la LPP, prénom et nom dans n'importe quel ordre."""
        a, mots = self.f.salaires.assurances, sorted(employes.cle(voulu).split("-"))
        noms = lpp.noms(a.saisie)
        nom = next((n for n in noms if sorted(employes.cle(n).split("-")) == mots), None)
        if nom is None:
            raise Refus(f"La page est ouverte, mais « {voulu} » n'y est pas en {annee}. Dans la LPP : {', '.join(noms) or 'personne'}.")
        a.lpp.ouvrir(nom)

    @staticmethod
    def _lignes_voulues(page: str, annee: int, demande: dict) -> list[dict]:
        """Les lignes de banque désignées par leur numéro ou leur date. Aucune écriture ce jour-là : celles du jour le plus proche."""
        if "ligne" not in demande and "date" not in demande:
            return []
        if page not in ("banques", "releve_bancaire") or "compte" not in demande or "mois" in demande or ("ligne" in demande and "date" in demande):
            raise Refus("« ligne » ou « date » sert seulement à Travail et au Relevé bancaire d'un compte, sans « mois », et une seule des deux.")
        lignes = [l for l in officiel.lire(demande["compte"], annee)["lignes"] if l["date"]]
        if "ligne" in demande:
            trouvees = [l for l in lignes if l["numero"] == demande["ligne"].strip()]
            if not trouvees:
                raise Refus(f"Il n'y a pas de ligne n° {demande['ligne']} dans « {demande['compte']} » en {annee}.")
            return trouvees
        try:
            jour = datetime.strptime(demande["date"].strip(), "%d.%m.%Y").date()
        except ValueError:
            raise Refus(f"« {demande['date']} » n'est pas une date comme 15.03.2026.") from None
        lignes = [l for l in lignes if not l["parent"]]
        if jour.year != annee or not lignes:
            raise Refus(f"Il n'y a rien au {demande['date']} dans « {demande['compte']} » pour l'année {annee}.")
        proche = min((l["date"] for l in lignes), key=lambda d: abs(date.fromisoformat(d) - jour))
        return [l for l in lignes if l["date"] == proche]

    def _ouvrir_employe(self, page: str, annee: int, cle: str) -> str:
        """Le détail d'un employé dans une page qui en montre plusieurs. Rend sa clé s'il est vraiment ouvert."""
        s = self.f.salaires
        if page == "controle_canton":
            self.f.controle_canton.aller((annee, cle))
            return self.f.controle_canton.employe
        if page == "impot_source":
            s.impot_source.aller((annee, DETAIL, cle))
            return cle if s.impot_source.employe_montre() else ""
        if page == "salaires/employes":
            s.bruts.montrer_employe(cle)
            return cle if s.bruts.employe_montre() else ""
        etape = s.etapes[page.split("/")[1]]
        nom = next((n for n in etape.vue["detail"] if employes.cle(n) == cle), None) if etape.vue else None
        if nom is None:
            return ""
        etape.montrer_detail(nom)
        return cle

    def _devant(self) -> None:
        """Passe la fenêtre devant les autres, sans prendre le clavier."""
        t = self.f.tk
        if t.state() == "iconic":
            t.deiconify()
        t.attributes("-topmost", True)
        t.lift()
        t.after(300, lambda: t.attributes("-topmost", False))  # valeur fixe : le temps de passer devant

    def _montrer(self, demande: dict) -> dict:
        depart = navigation.lieu(self.f)
        self.aller(demande)
        self.montrer_bande(f"Claude a affiché cette page à {datetime.now():%H:%M}.", self._retour(depart))
        if "ligne" in demande or "date" in demande:
            self.f.banques.voir_lignes_choisies()   # après la bande, qui prend de la hauteur
        if demande["page"] == "impot_source" and "mois" in demande:
            self.f.salaires.impot_source.montrer_chiffre(self._employe(demande["employe"]), demande["mois"])
        return {}

    def _retour(self, depart: tuple) -> list:
        return [("◀ Revenir à ma page", self._revenir)] if navigation.lieu(self.f) != depart else []

    def _revenir(self) -> None:
        self.f.navigation.revenir()
        self.cacher()
        self.f.choix_annee.montrer_bande()

    def _lire(self, _demande: dict) -> dict:
        self.f.tk.update_idletasks()
        lignes = [x for x in textes(self.f.tk) if x]
        suite = {"texte": lignes[:LIGNES_LUES], "coupe": len(lignes) > LIGNES_LUES,
                 "notes": [{"note": n["id"], **{c: n[c] for c in (*notes.CHAMPS, "le", "par")}} for n in notes.lister()[0]]}
        montre = self.montre()
        lire = {"employes": self._cases, "salaires/assurances": self._cases_assurance, "annee": lambda: self.actions.lire_annee(montre["annee"])}
        return {**suite, **lire.get(montre["page"], dict)()}

    # ------------------------------------------------------------ Données de l'employé

    def _cases(self) -> dict:
        return {"cases": self.f.employes.saisie} if self.f.employes.employe else {}

    def _modifier(self, demande: dict) -> dict:
        depart, cle, annee = navigation.lieu(self.f), self._employe(demande["employe"]), demande["annee"]
        self.aller({"page": "employes", "employe": demande["employe"], "annee": annee})
        page = self.f.employes
        avant, fiche = employes.lire(cle), employes.brute(cle)
        verification.exiger_modifiable(employes.page(cle, annee), demande["mots"], employes.titre(avant["nom"], annee))
        changements = page.modifier(demande["changements"])
        donnees = {"genre": "employe", "employe": cle, "annee": annee, "avant": fiche, "apres": employes.lire(cle)}
        self._dire(demande["id"], changements, depart)
        page.montrer_entourees()   # après la bande, qui prend de la hauteur
        return {"changements": changements, "donnees": donnees, **self._cases()}

    def lieu(self) -> tuple:
        return navigation.lieu(self.f)

    def dire_fait(self, texte: str, depart: tuple) -> None:
        """Ce qui est fait et ne s'annule pas."""
        self.montrer_bande(f"Claude, {datetime.now():%H:%M}. {texte}", self._liste_et_retour(depart))

    def dire_changements(self, changements: list[dict], depart: tuple) -> None:
        self.dire_fait(self._resumer(changements), depart)

    def finir_traitement(self, demande: dict, texte: str, erreur: bool, depart: tuple) -> None:
        """La réconciliation ou l'import vient de finir."""
        self.dire_fait(texte, depart)
        self._finir(demande, REFUSEE if erreur else FAITE, texte, [] if erreur else [{"quoi": texte, "avant": "", "apres": ""}])

    @staticmethod
    def _resumer(changements: list[dict]) -> str:
        n = len(changements) - 1
        return f"{dire(changements[0])}{f' (et {n} autre{'s' if n > 1 else ''})' if n else ''}."

    def _dire(self, ident: str, changements: list[dict], depart: tuple) -> None:
        self.montrer_bande(f"Claude, {datetime.now():%H:%M}. {self._resumer(changements)}",
                           [("Annuler", lambda: self._annuler_par_v(ident)), *self._liste_et_retour(depart)])

    def _liste_et_retour(self, depart: tuple) -> list:
        return [("Tout ce que Claude a fait", self.ouvrir_liste), *self._retour(depart)]

    # ------------------------------------------------------------ Banques

    def _corriger_banque(self, demande: dict) -> dict:
        depart, compte, annee, changements = navigation.lieu(self.f), demande["compte"], demande["annee"], demande["changements"]
        for x in changements:
            if not isinstance(x, dict) or set(x) != {"numero", "champ", "avant", "apres"} or any(type(v) is not str for v in x.values()):
                raise Refus("Un changement de Banques doit contenir seulement : numero, champ, avant, apres, en texte.")
        self.aller({"page": "banques", "compte": compte, "annee": annee})
        en_notes, etiquetes = self._etiquettes_en_notes(compte, changements)
        lot, faits = travail.corriger(compte, annee, en_notes, demande["mots"], self.f.banques.noms)
        numero = faits[0]["numero"]
        personne = etiquetes.get(numero, {}).get("personne", "")
        self._montrer_correction(compte, annee, numero, personne)
        notes = [self._note_banque(x, etiquetes.get(x["numero"]) if x["champ"] == "note" else None) for x in faits]
        self._dire(demande["id"], notes, depart)
        self.f.banques.voir_lignes_choisies()
        return {"changements": notes, "donnees": {"genre": "banque", "compte": compte, "annee": annee, "lot": lot, "numero": numero,
                                                     "personne": personne}}

    def _etiquettes_en_notes(self, compte: str, changements: list[dict]) -> tuple[list[dict], dict[str, dict]]:
        """Une étiquette de « Par employé » s'écrit dans la note de la ligne. Rend (les changements à déposer, {numéro : le versement et ses étiquettes})."""
        en_notes, etiquetes = [], {}
        for x in changements:
            if x["champ"] != ETIQUETTES:
                en_notes.append(x)
                continue
            numero = x["numero"].strip()
            v = self.f.banques.versement(compte, numero)
            if v is None:
                raise Refus(f"La ligne n° {numero} n'est pas un versement à un employé : elle n'a pas d'étiquettes.")
            if x["avant"].strip() != v["texte"]:
                raise Refus(f"N° {numero}, étiquettes : la valeur affichée est « {v['texte']} » et non « {x['avant']} ». Rien n'a été changé.")
            try:
                note = etiquettes.dans_la_note(v["note"], x["apres"])
            except ValueError as e:
                raise Refus(f"{e} Rien n'a été changé.") from None
            en_notes.append({"numero": numero, "champ": "note", "avant": v["note"], "apres": note})
            etiquetes[numero] = v
        return en_notes, etiquetes

    def _montrer_correction(self, compte: str, annee: int, numero: str, personne: str) -> None:
        """La ligne corrigée, dans Travail ou, pour une étiquette, chez la personne dans « Par employé »."""
        if not personne:
            self.f.banques.montrer_lignes([numero])
            return
        self.aller({"page": "banques", "compte": compte, "annee": annee, "employe": personne})
        self.f.banques.actualiser()
        self.f.banques.choisir_versement(compte, numero)

    def _note_banque(self, x: dict, etiquete: dict | None) -> dict:
        if etiquete:
            apres = self.f.banques.versement(etiquete["banque"], x["numero"])
            return {"quoi": f"N° {x['numero']}, étiquettes", "avant": etiquete["texte"], "apres": apres["texte"] if apres else x["apres"]}
        quoi = f"N° {x['numero']}, {travail.CHAMPS[x['champ']].lower()}"
        if x["avant"] == x["apres"]:   # V accepte une proposition, ou le nom donné par la banque
            return {"quoi": quoi, "avant": f"{x['avant']} ({x['etat_avant'] or 'nom de la banque'})", "apres": f"{x['apres']} ({travail.VALIDE})"}
        return {"quoi": quoi, "avant": x["avant"], "apres": x["apres"]}

    def _ajouter_releve(self, demande: dict) -> dict:
        depart, source = navigation.lieu(self.f), telecommande.fichier(demande["fichier"])
        message, touches = depot.ajouter_un(source, demande.get("compte", ""))
        compte, annee = max(touches, key=lambda x: x[1]) if touches else ("", self.f.choix_annee.valeur)
        self.f.banques.actualiser()
        self.aller({"page": "releve_bancaire", "annee": annee, **({"compte": compte} if compte else {})})
        self.montrer_bande(f"Claude, {datetime.now():%H:%M}. {' '.join(message.split())}", self._liste_et_retour(depart))
        return {"message": message, "changements": [{"quoi": "Relevé ajouté", "avant": "", "apres": source.name}] if touches else []}

    # ------------------------------------------------------------ Notes

    def _ecrire_note(self, demande: dict) -> dict:
        """Écrit, modifie ou efface une note, puis montre l'endroit où elle se voit. Aucune page n'est modifiée, un cadenas ne compte donc pas."""
        depart, action = navigation.lieu(self.f), demande["action"]
        if "annee" in demande and not annee_choisie.PREMIERE <= demande["annee"] <= annee_choisie.DERNIERE:
            raise Refus(f"L'année {demande['annee']} n'est pas possible.")
        voulu = {c: demande[c] for c in notes.CHAMPS if c in demande}
        if "employe" in voulu:
            voulu["employe"] = self._employe(voulu["employe"])
        if action == telecommande.NOTER:
            avant, n = "", notes.creer(**voulu, par=notes.CLAUDE)
        else:
            ancienne = notes.lire(demande["note"])
            avant = self._note_en_mots(ancienne)
            if action == telecommande.MODIFIER_NOTE and not voulu:
                raise Refus("Il manque ce qui change : texte, etat, employe, page ou annee.")
            n = (notes.modifier(ancienne["id"], ancienne["le"], notes.CLAUDE, **voulu) if action == telecommande.MODIFIER_NOTE
                 else notes.effacer(ancienne["id"], ancienne["le"], notes.CLAUDE))
        quoi = {telecommande.NOTER: "Note ajoutée", telecommande.MODIFIER_NOTE: "Note", telecommande.EFFACER_NOTE: "Note retirée"}[action]
        changements = [{"quoi": quoi, "avant": avant, "apres": "" if n["effacee"] else self._note_en_mots(n)}]
        self._aller_a_la_note(n)
        self._dire(demande["id"], [{**changements[0], **{c: self._court(changements[0][c]) for c in ("avant", "apres")}}], depart)
        return {"changements": changements, "note": n["id"], "donnees": {"genre": "note", "note": n["id"], "le": n["le"], "annee": n["annee"]}}

    @staticmethod
    def _note_en_mots(n: dict) -> str:
        """La note et ce à quoi elle est attachée."""
        etat = vue_notes.ETATS[n["etat"]] if n["etat"] != notes.NOTE else ""
        ou = ", ".join(str(x) for x in (etat, vue_notes.nom_employe(n["employe"]), vue_notes.titre_page(n["page"]), n["annee"]) if x)
        return f"{ou} : {n['texte']}" if ou else n["texte"]

    @staticmethod
    def _court(texte: str) -> str:
        """La note entière est affichée juste en dessous de la bande."""
        return texte if len(texte) <= 60 else texte[:60].rstrip() + "…"   # valeur fixe : longueur dans la bande

    def _aller_a_la_note(self, n: dict) -> None:
        """L'endroit où la note se voit : sa page, sinon la fiche de son employé, sinon la liste des notes."""
        page = n["page"] or ("employes" if n["employe"] else "")
        if page:
            endroit = {"page": page, "annee": n["annee"] or self.f.choix_annee.valeur}
            try:
                self.aller({**endroit, "employe": vue_notes.nom_employe(n["employe"])} if n["employe"] and DETAILS.get(page) == "employe" else endroit)
            except Refus:   # la note est écrite ; l'employé n'est pas dans cette page cette année-là
                self.aller(endroit)
        self.f.notes.suivre()
        if not page:
            self.f.notes.ouvrir_liste()

    # ------------------------------------------------------------ Assurances

    def _cases_assurance(self) -> dict:
        a = self.f.salaires.assurances
        if not a.cle:
            return {}
        return {"cases": a.saisie, "libelles": assurances.libelles(a.cle, [{"valeurs": p["textes"]} for p in a.saisie]), "enregistre": not a._modifie(),
                **({"mois_verrouilles": lpp.mois_verrouilles(a.annee)} if a.cle == "lpp" else {})}

    def _modifier_assurance(self, demande: dict) -> dict:
        depart, cle, annee = navigation.lieu(self.f), demande["assurance"], demande["annee"]
        self.aller({"page": "salaires/assurances", "assurance": cle, "annee": annee})
        verification.exiger_modifiable(assurances.page(cle, annee), demande["mots"], assurances.titre(cle, annee))
        page = self.f.salaires.assurances
        changements, donnees = page.modifier(demande["changements"])
        self._dire(demande["id"], changements, depart)
        page.montrer_entourees()
        return {"changements": changements, "donnees": {"genre": "assurance", "assurance": cle, "annee": annee, **donnees}, **self._cases_assurance()}

    # ------------------------------------------------------------ employés, annuler

    def _nouvel_employe(self, demande: dict) -> dict:
        depart, annee = navigation.lieu(self.f), demande["annee"]
        self._controler_endroit("employes", annee, {})
        cle = employes.creer(demande["nom"])
        self.aller({"page": "employes", "employe": cle, "annee": annee})
        self.montrer_bande(f"Claude a ajouté {self.f.employes.employe_montre()} à la liste.", self._liste_et_retour(depart))
        return {"changements": [{"quoi": "Employé ajouté", "avant": "", "apres": self.f.employes.employe_montre()}], **self._cases()}

    def _retirer_employe(self, demande: dict) -> dict:
        depart, cle = navigation.lieu(self.f), self._employe(demande["employe"])
        nom = employes.lire(cle)["nom"]
        self.aller({"page": "employes"})
        employes.retirer(cle)
        self.f.employes.actualiser()
        self.montrer_bande(f"Claude a retiré {nom} de la liste. Son fichier est gardé dans « retires ».", self._liste_et_retour(depart))
        return {"changements": [{"quoi": "Employé retiré", "avant": nom, "apres": ""}]}

    def _annuler(self, demande: dict) -> dict:
        ident, depart = demande["demande"], navigation.lieu(self.f)
        donnees = telecommande.annulable(ident)
        if donnees is None:
            raise Refus(f"La demande « {ident} » ne peut pas être annulée : elle n'a rien changé qui se remet, ou elle est déjà annulée.")
        # Une demande faite avec la 0.33 n'a pas de genre : seul un employé pouvait alors être modifié.
        annee, cases, genre = donnees["annee"], {}, donnees.get("genre", "employe")
        if genre == "note":
            self._aller_a_la_note(notes.annuler(donnees["note"], donnees["le"], notes.CLAUDE))
        elif genre == "banque":
            travail.annuler_lot(donnees["compte"], annee, donnees["lot"], demande["mots"])
            self.aller({"page": "banques", "compte": donnees["compte"], "annee": annee})
            self._montrer_correction(donnees["compte"], annee, donnees["numero"], donnees.get("personne", ""))
        elif genre == "assurance":
            assurances.remettre(annee, donnees["avant"], donnees["apres"])
            self.aller({"page": "salaires/assurances", "assurance": donnees["assurance"], "annee": annee})
            self.f.salaires.assurances._charger()
            cases = self._cases_assurance()
        else:
            employes.remettre(donnees["employe"], donnees["avant"], donnees["apres"])
            self.aller({"page": "employes", "employe": donnees["employe"], "annee": annee})
            cases = self._cases()
        faits = next(x["changements"] for x in telecommande.lire_journal() if x["id"] == ident)
        self.montrer_bande("Annulé : les valeurs d'avant sont remises.", self._liste_et_retour(depart))
        if genre == "banque":
            self.f.banques.voir_lignes_choisies()
        return {"changements": [{"quoi": x["quoi"], "avant": x["apres"], "apres": x["avant"]} for x in faits], "annule": ident, **cases}

    def _annuler_par_v(self, ident: str) -> None:
        """Le bouton « Annuler » de la bande ou de la liste."""
        if raison := self.empeche():
            self.montrer_bande(f"Pas annulé : {raison}.", [("Tout ce que Claude a fait", self.ouvrir_liste)], ORANGE, FOND_ORANGE)
            return
        maintenant = datetime.now().astimezone()
        demande = {"id": f"v-{maintenant:%Y%m%d-%H%M%S-%f}", "pc": self.pc, "le": maintenant.isoformat(), "action": telecommande.ANNULER,
                   "demande": ident, "mots": "Bouton « Annuler »"}
        try:
            suite = self._annuler(demande)
        except ERREURS as e:
            self.montrer_bande(f"Pas annulé : {e}", [("Tout ce que Claude a fait", self.ouvrir_liste)], ORANGE, FOND_ORANGE)
            return
        self._essayer(lambda: telecommande.noter(demande, self.pc, FAITE, "", suite["changements"], None, ident))

    def ouvrir_liste(self) -> None:
        if self.liste:
            self.liste.fenetre.destroy()
        self.liste = Liste(self)

    # ------------------------------------------------------------ le cadenas : V valide

    def _bandeau(self, page: str) -> bandeau_verification.Bandeau | None:
        """Le badge et le bouton de la page affichée, retrouvés par le nom que son contrat donne à la page."""
        f = self.f
        detail = {"employes": f.employes.employe, "salaires/employes": f.salaires.bruts.employe,
                  "salaires/assurances": f.salaires.assurances.cle, "banques": f.banques._compte()}.get(page) or ""
        nom = CONTRATS[page].page.format(annee=vue_chaine.page_affichee(f, CONTRATS[page].onglet)[1], detail=detail)
        return next((b for b in f.bandeaux if b.nom == nom and b.cadre.winfo_manager()), None)

    def _cadenas_demande(self, demande: dict) -> Cadenas:
        """Ouvre la page et trouve son cadenas. Refuse s'il ne peut pas bouger."""
        fermer = demande["action"] == telecommande.VERROUILLER
        if demande["page"] == "releve_bancaire" and not ("compte" in demande and "mois" in demande):
            raise Refus("Le relevé bancaire se verrouille par compte et par mois : il faut « compte » et « mois ».")
        mois_lpp = demande["page"] == "salaires/assurances" and "employe" in demande
        if mois_lpp and "mois" not in demande:   # sinon le cadenas serait celui de tous les employés
            raise Refus("Un employé de la LPP se verrouille par mois : il faut aussi « mois ». Sans « employe », c'est toute l'année.")
        self.aller(demande)
        impot = demande["page"] == "impot_source"
        if impot and "mois" not in demande and not self.f.impot_source.bandeau.etat.verrouillee:
            raise Refus("L'impôt à la source se verrouille par mois, pour tous les employés : il faut « mois ».")
        c = (self._cadenas_lpp(demande["mois"]) if mois_lpp else self._cadenas_du_mois(fermer) if demande["page"] == "releve_bancaire"
             else self._cadenas_de_l_annee() if demande["page"] == "annee" else self._cadenas_de_l_impot(demande["mois"], fermer) if impot and "mois" in demande
             else self._cadenas_de_la_page(demande["page"]))
        if c is None:
            raise Refus("Il n'y a rien à verrouiller sur cette page : il manque un employé, un compte, une assurance ou des données.")
        if c.verifiee() == fermer:
            raise Refus(f"{c.titre} est déjà {'verrouillée' if fermer else 'déverrouillée'}.")
        if raison := c.empeche():
            raise Refus(f"Le bouton du cadenas est gris : {raison}")
        return c

    def _verrouiller(self, demande: dict) -> dict:
        """V l'a ordonné dans la discussion : pas de clic à lui demander. L'historique garde sa phrase et sa date."""
        depart, le = navigation.lieu(self.f), telecommande.date_de_l_ordre(demande)
        c = self._cadenas_demande(demande)
        with verification.sur_ordre(demande["mots"], le):
            c.agir()
        if not c.verifiee():
            raise Refus("Le programme a refusé : la raison est affichée à V.")
        points = f"{len(c.alertes)} point(s) à vérifier : {' '.join(c.alertes[:5])}" if c.alertes else ""   # valeur fixe : comme la question du bouton
        message = " ".join(filter(None, [f"{c.titre} : verrouillé par Claude, sur ordre de V.", c.bilan, points]))
        self.dire_fait(message, depart)
        return {"message": message, "changements": [{"quoi": c.titre, "avant": "déverrouillée", "apres": "verrouillée"}]}

    def _demander_ouverture(self, demande: dict) -> None:
        """Pose la question à V. Rien n'est déverrouillé ici."""
        c = self._cadenas_demande(demande)
        self.question = {"demande": demande, "cadenas": c, "lieu": self._lieu_exact(), "depuis": datetime.now().astimezone()}
        self.montrer_bande(f"Déverrouiller {c.titre} ?", [("Déverrouiller", self._valider), ("Non", self._refuser)])
        self._repondre(demande, ATTENTE, "La question est posée à V dans le programme.")

    def _lieu_exact(self) -> tuple:
        """La page affichée, avec le mois choisi dans le relevé bancaire."""
        return navigation.lieu(self.f), self.f.banques.mois_choisi

    def _cadenas_de_la_page(self, page: str) -> Cadenas | None:
        b = self._bandeau(page)
        if b is None:
            return None
        nom = b.nom
        return Cadenas(b.titre, (b.affiche or {}).get("alertes") or [], verifiee=lambda: verification.etat(nom).verifiee,
                       empeche=lambda: "la page a changé." if b.nom != nom else (b.lbl_raison.cget("text") or "la page a changé.") if b.btn_action.instate(["disabled"]) else "",
                       agir=lambda: b._agir(deja_demande=True))

    def _cadenas_de_l_impot(self, mois: int, fermer: bool) -> Cadenas | None:
        """Les cadenas des mois de l'impôt : verrouiller prend aussi les mois ouverts d'avant, déverrouiller un seul mois."""
        o = self.f.impot_source
        if o.tableau is None:
            return None
        annee, demandes = o._annee(), range(1, mois + 1) if fermer else [mois]
        titre = f"{CONTRATS['impot_source'].titre}, {'jusqu\'à ' if fermer else ''}{impot_source.MOIS_ENTIERS[mois - 1]} {annee}"
        return Cadenas(titre, (o.tableau.get("alertes") or []), verifiee=lambda: all(verification.etat(impot_source.page_du_mois(annee, m)).verifiee for m in demandes),
                       empeche=lambda: "l'année entière est verrouillée." if o.bandeau.etat.verrouillee else "",
                       agir=(lambda: o._verrouiller(o._ouverts(mois))) if fermer else (lambda: o.basculer(mois)))
    def _cadenas_de_l_annee(self) -> Cadenas:
        """Année comptable a son propre verrou : la verrouiller ouvre l'année suivante."""
        f, annee = self.f, self.f._annee()
        if annee is None:
            raise Refus("Cette année n'est pas encore construite.")
        ouverte = not exercices.est_valide(annee)
        return Cadenas(f"Année comptable {annee}", [], verifiee=lambda: exercices.est_valide(annee),
                       empeche=lambda: "la page a changé." if f._annee() != annee else f.empeche_validation(annee) if ouverte else "",
                       agir=(lambda: f._valider_exercice(deja_demande=True)) if ouverte else f._rouvrir_exercice,
                       bilan=f.bilan_annee(annee) if ouverte else "")

    def _cadenas_du_mois(self, fermer: bool) -> Cadenas | None:
        """Le bouton du relevé bancaire : verrouiller prend aussi les mois ouverts d'avant, déverrouiller un seul mois."""
        o = self.f.banques
        m = o._mois()
        if m is None:
            return None
        compte, annee, n, nom_mois = o._compte(), o._annee(), m["mois"], releve.MOIS[m["mois"] - 1].lower()
        titre = f"{compte} {'jusqu\'à ' if fermer else ''}{nom_mois} {annee}"
        bouton = o.btn_verrouiller if fermer else o.btn_ouvrir_mois
        return Cadenas(titre, [], verifiee=lambda: verification.etat(releve.page(compte, annee, n)).verifiee,
                       empeche=lambda: (o.lbl_empeche.cget("text") or "la page a changé.") if bouton.instate(["disabled"]) else "",
                       agir=o._verrouiller if fermer else o._deverrouiller)

    def _cadenas_lpp(self, mois: int) -> Cadenas:
        """Le cadenas d'un mois sur la page d'un employé de la LPP."""
        a = self.f.salaires.assurances
        nom, annee = a.lpp.employe, a.annee
        nom_page = lpp.page(nom, annee, mois)

        def verifiee() -> bool:
            return verification.etat(nom_page).verifiee

        def empeche() -> str:
            if a.verrouillee:
                return "toute l'année est verrouillée."
            return "" if verifiee() or mois in a.lpp.connus() else "un montant manque ce mois-là."

        return Cadenas(f"LPP, {nom}, {releve.MOIS[mois - 1].lower()} {annee}", [], verifiee=verifiee, empeche=empeche,
                       agir=lambda: a.lpp._deverrouiller(mois) if verifiee() else a.lpp._verrouiller([mois]))

    def _valider(self) -> None:
        """Le clic de V. La page doit être celle de la question, et son bouton doit être permis."""
        q, c = self.question, self.question["cadenas"]
        self.question = None
        self.cacher()
        if self._lieu_exact() != q["lieu"]:
            self._finir(q["demande"], ABANDONNEE, "V est allé sur une autre page.")
            return
        raison = c.empeche() if c.verifiee() else "la page a changé."
        if raison:
            self.montrer_bande(f"Rien n'a changé : {raison}", [], ORANGE, FOND_ORANGE)
            self._finir(q["demande"], REFUSEE, f"Rien n'a changé : {raison}")
            return
        c.agir()
        if c.verifiee():
            self._finir(q["demande"], REFUSEE, "Le programme a refusé : la raison est affichée à V.")
            return
        self._dire_ouvert(q, "V a validé dans le programme.")

    def _dire_ouvert(self, q: dict, message: str) -> None:
        self._finir(q["demande"], FAITE, message, [{"quoi": q["cadenas"].titre, "avant": "verrouillée", "apres": "déverrouillée"}])

    def _refuser(self) -> None:
        q, self.question = self.question, None
        self.cacher()
        self._finir(q["demande"], REFUSEE, "V a répondu non.")

    def _abandonner_question(self, raison: str) -> None:
        q, self.question = self.question, None
        self.cacher()
        self._finir(q["demande"], ABANDONNEE, raison)

    # ------------------------------------------------------------ la bande

    def montrer_bande(self, texte: str, boutons: list, encre: str = BLEU, fond: str = FOND_BLEU) -> None:
        for b in self.boutons:
            b.destroy()
        for w in (self.bande, self.lbl, self.cadre_boutons):
            w.configure(background=fond)
        self.bande.configure(highlightbackground=encre)
        self.lbl.configure(text=texte, foreground=encre)
        self.boutons = [tk.Button(self.cadre_boutons, text=t, command=c, font=("Segoe UI", 10), background="#ffffff", relief="solid", borderwidth=1,
                                  cursor="hand2") for t, c in boutons]
        for b in self.boutons:
            b.pack(side="left", padx=px(4))
        self.bande.pack(fill="x", pady=(0, 2), before=self.place)
        self.f.notes.placer()
        self.lieu_bande = navigation.lieu(self.f)

    def cacher(self) -> None:
        self.bande.pack_forget()
        self.lieu_bande = None


def textes(widget) -> list[str]:
    """Tout ce qui se lit à l'écran, de haut en bas dans l'ordre de construction. Les petites fenêtres ne sont pas lues."""
    trouves = []
    for w in widget.winfo_children():
        if isinstance(w, tk.Toplevel) or not w.winfo_viewable():
            continue
        if isinstance(w, ttk.Treeview):
            trouves.append(" | ".join(w.heading(c, "text") for c in w["columns"]))
            trouves += [" | ".join(str(v) for v in (w.item(i, "text"), *w.item(i, "values")) if v != "") for i in w.get_children()]
        elif isinstance(w, (tk.Entry, ttk.Entry)):   # les menus aussi
            trouves.append(w.get())
        elif isinstance(w, tk.Text):
            trouves += w.get("1.0", "end").splitlines()
        elif isinstance(w, (tk.Label, ttk.Label, tk.Button, ttk.Button, tk.Menubutton)):
            trouves.append(str(w.cget("text")))
        trouves += textes(w)
    return trouves


class Liste:
    """« Tout ce que Claude a fait », la plus récente en haut."""

    def __init__(self, pilote: Pilote) -> None:
        self.p = pilote
        self.fenetre = tk.Toplevel(pilote.f.tk)
        self.fenetre.title("Tout ce que Claude a fait")
        self.fenetre.geometry(taille(self.fenetre, 1100, 520))
        self.fenetre.bind("<Destroy>", lambda e: self._fermee() if e.widget is self.fenetre else None)
        corps = ttk.Frame(self.fenetre, padding=12)
        corps.pack(fill="both", expand=True)
        bas = ttk.Frame(corps)
        bas.pack(side="bottom", fill="x", pady=(8, 0))
        self.btn_annuler = ttk.Button(bas, text="Annuler ce changement", command=self._annuler, state="disabled")
        self.btn_annuler.pack(side="left")
        ttk.Button(bas, text="Fermer", command=self.fenetre.destroy).pack(side="right")
        self.lbl = ttk.Label(corps, text="", wraplength=px(1040), justify="left")
        self.lbl.pack(side="bottom", anchor="w", pady=(8, 0))
        self.arbre = onglet_etapes.tableau(corps, 14)
        onglet_etapes.colonnes(self.arbre, [("Quand", "texte"), ("Ta demande", "texte"), ("Ce qui a changé", "texte"), ("Résultat", "texte")],
                               largeurs={0: 130, 1: 280, 2: 520, 3: 110})
        self.journal = {str(i): x for i, x in enumerate(telecommande.lire_journal())}
        for i, x in self.journal.items():
            self.arbre.insert("", "end", iid=i, values=[f"{datetime.fromisoformat(x['le']):%d.%m.%Y %H:%M}", x["demande"].get("mots", ""),
                                                        " ; ".join(dire(c) for c in x["changements"]), x["etat"]])
        self.arbre.bind("<<TreeviewSelect>>", lambda _e: self._choisir())
        tableaux.regler(self.arbre)

    def _fermee(self) -> None:
        if self.p.liste is self:
            self.p.liste = None

    def _choisi(self) -> dict | None:
        choix = self.arbre.selection()
        return self.journal[choix[0]] if choix else None

    def _choisir(self) -> None:
        x = self._choisi()
        if x:
            self.lbl.configure(text="\n".join([*(dire(c) for c in x["changements"]), *([x["message"]] if x["message"] else [])]))
            self.btn_annuler.state(["!disabled" if telecommande.annulable(x["id"]) else "disabled"])

    def _annuler(self) -> None:
        x = self._choisi()
        self.fenetre.destroy()
        self.p._annuler_par_v(x["id"])
