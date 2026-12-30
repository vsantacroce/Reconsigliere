"""La suite de la télécommande : lancer un traitement, ouvrir un fichier à l'écran, le journal de la société, l'année comptable et les règles apprises.

Chaque demande appelle les fonctions des boutons. Un refus va à Claude, sans petite fenêtre chez V.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from . import apprentissage, assurances, config, corrections, employes, exercices, installation, salaires, societe
from .banques import copie, officiel
from .banques.lecteurs import lire_montant
from .contrats import CONTRATS
from .importation import catalogue
from .importation.classement import LIBELLES
from .salaires import fiche, lecture_paie, lectures, reconciliation
from .telecommande import Refus

RECONCILIATION, IMPORT, LECTURE, FIDUCIAIRE, ETAPES, PAYE, REFAIRE, EXPORT_BANQUE, TABLEAU_DE_BORD, CONSTRUIRE = (
    "reconciliation", "import_documents", "lire_documents", "fiche_fiduciaire", "exporter_etapes", "sortir_paye", "refaire_releve",
    "exporter_banque", "tableau_de_bord", "construire_annee")
# Pour chaque traitement : (la page montrée, ce qu'il lui faut, ce qu'il peut avoir).
TRAITEMENTS = {
    RECONCILIATION: ("reconciliation", (), ()),
    IMPORT: ("documents/ensemble", (), ("types",)),
    LECTURE: ("salaires/calcul", ("annee",), ()),
    FIDUCIAIRE: ("salaires/fiduciaire", ("annee",), ()),
    ETAPES: ("salaires/reconciliation", ("annee",), ()),
    PAYE: ("salaires/paye", ("annee",), ()),
    REFAIRE: ("releve_bancaire", ("annee", "compte"), ()),
    EXPORT_BANQUE: ("banques", ("annee", "compte"), ()),
    TABLEAU_DE_BORD: ("brevets", (), ()),
    CONSTRUIRE: ("annee", ("annee",), ("effacer_changements",)),
}
# Pour chaque fichier que l'on peut ouvrir : ce qu'il faut pour le trouver.
FICHIERS = {
    "rapport": (), "rapport_excel": (), "pieces_a_comptabiliser": (), "pieces_renommees": (), "corrections": (), "apprentissage": (), "societe": (),
    "classeur_paie": ("annee",), "fiche_salaires": ("annee",), "fiche_fiduciaire": ("annee",), "listes_annee": ("annee",),
    "contrat": ("annee", "employe", "ligne"), "assurance": ("annee", "assurance"),
    "document_source": ("document",), "document_classeur": ("document",), "document_page": ("document",),
}
# Le nom de chaque fichier dans une phrase, avec son année ou son document.
NOMS = {
    "rapport": "Le rapport de réconciliation", "rapport_excel": "L'Excel de la réconciliation", "pieces_a_comptabiliser": "Le dossier des pièces à comptabiliser",
    "pieces_renommees": "Le dossier des pièces renommées", "corrections": "Le fichier de tes corrections", "apprentissage": "L'Excel de l'apprentissage",
    "societe": "Le classeur de la société", "classeur_paie": "Le classeur de paie {annee}", "fiche_salaires": "La fiche des salaires {annee}",
    "fiche_fiduciaire": "La fiche de la fiduciaire {annee}", "listes_annee": "L'Excel des listes de {annee}", "contrat": "Le PDF du contrat",
    "assurance": "Le PDF de l'assurance", "document_source": "Le document d'origine « {document} »", "document_classeur": "L'Excel de « {document} »",
    "document_page": "La page de « {document} »",
}
_BOUTONS = {"rapport": "html", "rapport_excel": "xlsx", "pieces_a_comptabiliser": "a_compta", "pieces_renommees": "renommes", "corrections": "corrections"}
_FORMES = {"document_source": "chemin_source", "document_classeur": "classeur", "document_page": "html"}
AJOUT, MODIFICATION, RETRAIT = exercices.ACTIONS
SUGGESTION = "suggestion"
_CHANGEMENTS = {AJOUT: {"valeurs"}, MODIFICATION: {"champ", "avant", "apres"}, RETRAIT: set(), SUGGESTION: {"champ"}}
ANNULER, RETABLIR, REPORTER = "annuler", "retablir", "reporter"
_REFUS = (ValueError, exercices.ExerciceVerrouille, exercices.ExerciceAbsent, salaires.ClasseurAbsent, salaires.FormatInconnu, salaires.FichierOuvert,
          officiel.ListeModifiee)


def _texte(v) -> str:
    return "" if v is None else str(v)


def _essayer(faire: Callable):
    """Les refus des fonctions du programme, dits à Claude avec leurs mots."""
    try:
        return faire()
    except PermissionError as e:
        raise Refus(f"« {Path(e.filename).name if e.filename else 'Un fichier'} » est ouvert dans un autre programme, sans doute Excel : il faut le fermer.") from e
    except _REFUS as e:
        raise Refus(str(e)) from e


def _exiger(demande: dict, obligatoires: tuple, possibles: tuple, toujours: set) -> None:
    if manque := [c for c in obligatoires if c not in demande]:
        raise Refus(f"Pour « {demande['quoi']} », il manque : {', '.join(manque)}.")
    if trop := [c for c in demande if c not in {*obligatoires, *possibles, *toujours}]:
        raise Refus(f"« {demande['quoi']} » n'utilise pas : {', '.join(trop)}.")


_TOUJOURS = {"id", "pc", "le", "action", "quoi", "mots"}


class Actions:
    def __init__(self, pilote) -> None:
        self.p, self.f = pilote, pilote.f

    # ------------------------------------------------------------ lancer un traitement

    def lancer(self, demande: dict) -> dict | None:
        """None : le traitement tourne à côté, la réponse vient à la fin."""
        quoi = demande["quoi"]
        if quoi not in TRAITEMENTS:
            raise Refus(f"« {quoi} » ne se lance pas. Possible : {', '.join(TRAITEMENTS)}.")
        page, obligatoires, possibles = TRAITEMENTS[quoi]
        _exiger(demande, obligatoires, possibles, _TOUJOURS)
        depart = self.p.lieu()
        self.p.aller({"page": page, **{c: demande[c] for c in ("annee", "compte") if c in demande}})
        if quoi in (RECONCILIATION, IMPORT):
            self._lancer_a_cote(demande, depart)
            return None
        message, fichier = _essayer(lambda: getattr(self, f"_{quoi}")(demande))
        if quoi != LECTURE:   # déjà relue, avec son bilan
            self._montrer_a_nouveau(page)
        self.p.dire_fait(message, depart)
        if fichier:
            _essayer(lambda: installation.ouvrir(fichier))
        return {"message": message, "changements": [{"quoi": message, "avant": "", "apres": ""}]}

    def _montrer_a_nouveau(self, page: str) -> None:
        self.f.actualisations[CONTRATS[page].onglet]()

    def _lancer_a_cote(self, demande: dict, depart: tuple) -> None:
        """Réconciliation et import durent : la bande le dit, et la réponse part quand c'est fini."""
        a_classer: list[str] = []
        if raison := (self.f.empeche_reconciliation() if demande["quoi"] == RECONCILIATION else self.f.empeche_import()):
            raise Refus(raison)

        def finir(texte: str, erreur: bool) -> None:
            reste = f" Pages à classer : {' ; '.join(a_classer)}" if a_classer else ""
            self.p.finir_traitement(demande, texte + reste, erreur, depart)
        if demande["quoi"] == RECONCILIATION:
            self.f.lancer_reconciliation(finir)
        else:
            self.f.lancer_import(finir, self._types_donnes(demande.get("types", {}), a_classer))
        self.p.montrer_bande(f"Claude, {datetime.now():%H:%M}. {'Réconciliation' if demande['quoi'] == RECONCILIATION else 'Import des documents'} en cours…", [])

    @staticmethod
    def _types_donnes(types: dict, a_classer: list[str]) -> Callable:
        """Le type que V a dicté pour une page pas reconnue : {« bilan.pdf p.3 » : « bilan »}. Sans type, le document n'est pas importé et la page est citée."""
        if inconnus := [t for t in types.values() if t not in LIBELLES]:
            raise Refus(f"Type inconnu : {', '.join(map(str, inconnus))}. Possible : {', '.join(LIBELLES)}.")

        def choisir(page, _contexte):
            nom = f"{page.fichier} p.{page.numero}"
            if nom not in types:
                a_classer.append(f"{nom} (« {' '.join(page.texte.split())[:150]} »)")   # valeur fixe : assez pour reconnaître la page
                raise ValueError(f"page {page.numero} pas reconnue, pas importé")
            return types[nom]
        return choisir

    def _lire_documents(self, demande: dict) -> tuple[str, None]:
        self.f.salaires.lire_annee(demande["annee"])
        return self.f.salaires.lbl_lecture.cget("text"), None

    def _fiche_fiduciaire(self, demande: dict) -> tuple[str, None]:
        chemin, _resume = salaires.generer(demande["annee"])
        return f"{chemin.name} écrit.", None

    def _exporter_etapes(self, demande: dict) -> tuple[str, Path]:
        chemin = salaires.exporter_etapes(demande["annee"])
        return f"{chemin.name} écrit et ouvert.", chemin

    def _sortir_paye(self, demande: dict) -> tuple[str, Path]:
        chemin = salaires.exporter_paye(demande["annee"])
        return f"{chemin.name} écrit et ouvert.", chemin

    def _refaire_releve(self, demande: dict) -> tuple[str, None]:
        officiel.refaire(demande["compte"], demande["annee"])
        return f"Relevé bancaire {demande['compte']} {demande['annee']} refait depuis les fichiers gardés.", None

    def _exporter_banque(self, demande: dict) -> tuple[str, Path]:
        chemin = copie.exporter(demande["compte"], demande["annee"])
        return f"{chemin.name} écrit et ouvert.", chemin

    def _tableau_de_bord(self, _demande: dict) -> tuple[str, Path]:
        _donnees, chemin = societe.actualiser()
        return f"{chemin.name} écrit et ouvert.", chemin

    def _construire_annee(self, demande: dict) -> tuple[str, None]:
        annee = demande["annee"]
        efface = demande.get("effacer_changements", False)
        if annee in exercices.lister() and not efface:
            raise Refus(f"L'année {annee} est déjà construite, avec {len(exercices.lire(annee)['Changements'])} changement(s). La reconstruire les efface : "
                        "il faut « effacer_changements », avec l'accord de V.")
        compteurs = exercices.construire(annee, ecraser_changements=efface)
        return f"Année {annee} construite : {', '.join(f'{exercices.NOMS_LISTES[n]} {v}' for n, v in compteurs.items())}.", None

    # ------------------------------------------------------------ ouvrir un fichier à l'écran

    def ouvrir(self, demande: dict) -> dict:
        quoi = demande["quoi"]
        if quoi not in FICHIERS:
            raise Refus(f"« {quoi} » ne s'ouvre pas. Possible : {', '.join(FICHIERS)}.")
        _exiger(demande, FICHIERS[quoi], (), _TOUJOURS)
        chemin = _essayer(lambda: self._chemin(quoi, demande))
        if chemin is None or not Path(chemin).exists():
            raise Refus(f"{NOMS[quoi].format(**demande)} n'existe pas encore.")
        _essayer(lambda: installation.ouvrir(Path(chemin)))
        self.p.montrer_bande(f"Claude a ouvert {Path(chemin).name} à {datetime.now():%H:%M}.", [])
        return {"fichier": Path(chemin).name}

    def _chemin(self, quoi: str, demande: dict) -> Path | None:
        annee = demande.get("annee")
        if quoi in _BOUTONS:
            return self.f.boutons_resultats[_BOUTONS[quoi]][1](self.f.dossier)
        if quoi in _FORMES:
            imports = catalogue.charger(self.f.dossier)
            trouve = next((i for i in imports if i.source == demande["document"]), None)
            if trouve is None:
                raise Refus(f"« {demande['document']} » n'est pas importé. Documents : {', '.join(i.source for i in imports) or 'aucun'}.")
            return getattr(trouve, _FORMES[quoi])
        if quoi == "contrat":
            return self._contrat(demande)
        if quoi == "assurance":
            if demande["assurance"] not in assurances.ASSURANCES:
                raise Refus(f"« {demande['assurance']} » n'existe pas. Possible : {', '.join(assurances.ASSURANCES)}.")
            self.p.aller({"page": "salaires/assurances", "assurance": demande["assurance"], "annee": annee})
            return self._pdf(assurances.pdf(assurances.contenu(demande["assurance"], annee)))
        if quoi == "classeur_paie":
            lecture = lectures.derniere(annee)
            return config.DOSSIER_SALAIRES / lecture["classeur"] if lecture else lecture_paie.trouver_classeur(annee)
        if quoi == "listes_annee":
            if annee not in exercices.lister():
                raise Refus(f"L'année {annee} n'est pas encore construite.")
            config.DOSSIER_SORTIES.mkdir(parents=True, exist_ok=True)
            return exercices.copier_vers(annee, config.DOSSIER_SORTIES / f"referentiel_{annee}_lecture.xlsx")
        return {"apprentissage": apprentissage.fichier_sortie, "societe": societe.creer_modele_si_absent,
                "fiche_salaires": lambda: fiche.chemin_fiche(annee), "fiche_fiduciaire": lambda: reconciliation.chemin_sortie(annee)}[quoi]()

    @staticmethod
    def _pdf(trouve: tuple[Path | None, str]) -> Path:
        chemin, probleme = trouve
        if chemin is None:
            raise Refus(probleme.split(" Clique")[0])   # la suite parle d'un bouton
        return chemin

    def _contrat(self, demande: dict) -> Path:
        self.p.aller({"page": "employes", "employe": demande["employe"], "annee": demande["annee"]})
        contrats = self.f.employes.saisie["contrats"]
        n = demande["ligne"]
        if not n.isdigit() or not 1 <= int(n) <= len(contrats):
            raise Refus(f"« ligne » est le numéro du contrat, de 1 à {len(contrats)}." if contrats else "Il n'y a pas de contrat cette année-là.")
        return self._pdf(employes.pdf(contrats[int(n) - 1]["document"]))

    # ------------------------------------------------------------ journal de la société

    def ajouter_journal(self, demande: dict) -> dict:
        quand = societe._date(demande["date"])
        if quand is None:
            raise Refus(f"« {demande['date']} » n'est pas une date comme 26.11.2026.")
        categorie = demande.get("categorie", societe.CATEGORIES_JOURNAL[-1])
        if categorie not in societe.CATEGORIES_JOURNAL:
            raise Refus(f"Catégorie inconnue. Possible : {', '.join(societe.CATEGORIES_JOURNAL)}.")
        montant = demande.get("montant", "").strip()
        if montant and (lu := lire_montant(montant)) is None:
            raise Refus(f"« {montant} » n'est pas un montant.")
        depart = self.p.lieu()
        self.p.aller({"page": "brevets"})
        _essayer(lambda: societe.ajouter_au_journal(quand, categorie, demande["evenement"].strip(), demande.get("lien", "").strip(), lu if montant else None))
        self._montrer_a_nouveau("brevets")
        fait = {"quoi": "Journal de la société, ligne ajoutée", "avant": "",
                "apres": " · ".join(x for x in (f"{quand:%d.%m.%Y}", categorie, demande["evenement"].strip(), demande.get("lien", "").strip(), montant) if x)}
        self.p.dire_fait(f"{fait['quoi']} : {fait['apres']}", depart)
        return {"changements": [fait]}

    # ------------------------------------------------------------ année comptable

    def changer_annee(self, demande: dict) -> dict:
        """Les changements d'une année ouverte, tous ou aucun. Le motif est la demande de V."""
        annee, changements = demande["annee"], demande["changements"]
        quand = societe._date(demande["date"]) if "date" in demande else date.today()
        if quand is None:
            raise Refus(f"« {demande['date']} » n'est pas une date comme 15.03.2026.")
        for x in changements:
            self._controler(x)
        if annee not in exercices.lister():
            raise Refus(f"L'année {annee} n'est pas encore construite.")
        depart = self.p.lieu()
        self.p.aller({"page": "annee", "annee": annee})
        with exercices.tout_ou_rien(annee):
            faits = _essayer(lambda: [y for x in changements for y in self._changer(annee, x, demande["mots"], quand)])
        self._montrer_a_nouveau("annee")
        notes = [{"quoi": f"{exercices.NOMS_LISTES[y['liste']]} {annee}, {y['cle']}" + (f", {y['champ']}" if y["champ"] else
                          " ajouté" if y["action"] == AJOUT else " retiré"), "avant": _texte(y["avant"]), "apres": _texte(y["apres"])} for y in faits]
        self.p.dire_changements(notes, depart)
        return {"changements": notes}

    @staticmethod
    def _controler(x) -> None:
        faire = x.get("faire") if isinstance(x, dict) else None
        if not isinstance(faire, str) or faire not in _CHANGEMENTS:
            raise Refus(f"« faire » doit être : {', '.join(_CHANGEMENTS)}.")
        if set(x) != {"faire", "liste", "element", *_CHANGEMENTS[faire]}:
            raise Refus(f"« {faire} » doit contenir seulement : {', '.join(('liste', 'element', *sorted(_CHANGEMENTS[faire])))}.")
        if x["liste"] not in exercices.LISTES:
            raise Refus(f"Liste inconnue. Possible : {', '.join(exercices.LISTES)}.")
        textes = [v for c, v in x.items() if c != "valeurs"]
        valeurs = x.get("valeurs", {})
        if not isinstance(valeurs, dict) or any(type(v) is not str for v in (*textes, *valeurs, *valeurs.values())):
            raise Refus("Les valeurs d'un changement sont du texte.")
        cle, colonnes = exercices.LISTES[x["liste"]]
        champs = [*valeurs, *([x["champ"]] if x.get("champ") or faire == MODIFICATION else [])]
        if inconnus := [c for c in champs if c not in colonnes or c == cle]:
            raise Refus(f"Champ inconnu : {', '.join(inconnus)}. Possible : {', '.join(c for c in colonnes if c != cle)}.")

    @staticmethod
    def _changer(annee: int, x: dict, motif: str, quand: date) -> list[dict]:
        liste, element = x["liste"], x["element"].strip()
        if x["faire"] == SUGGESTION:
            trouvee = next((e for e in exercices.suggestions(annee) if (e.liste, e.cle, e.champ) == (liste, element, x["champ"])), None)
            if trouvee is None:
                raise Refus(f"Les fichiers ne proposent rien pour « {element} » : lis la page pour voir les suggestions.")
            return exercices.appliquer(annee, trouvee, motif, quand)
        if x["faire"] == MODIFICATION:
            cle = exercices.LISTES[liste][0]
            ligne = next((l for l in exercices.lire(annee)[liste] if _texte(l.get(cle)).strip() == element), None)
            if ligne is not None and _texte(ligne.get(x["champ"])) != x["avant"].strip():
                raise Refus(f"{element}, {x['champ']} : la valeur est « {_texte(ligne.get(x['champ'])) or 'vide'} » et non « {x['avant'] or 'vide'} ». Rien n'a été changé.")
            valeurs = {x["champ"]: x["apres"].strip() or None}
        else:
            valeurs = {c: v.strip() for c, v in x.get("valeurs", {}).items() if v.strip()}
        return exercices.demander_changement(annee, x["faire"], liste, element, valeurs, motif, quand)

    @staticmethod
    def lire_annee(annee: int) -> dict:
        """Ce que les boutons « Écarts » et « Suggestions » montreraient."""
        if annee not in exercices.lister():
            return {}

        def lignes(ecarts) -> list[dict]:
            return [{"liste": e.liste, "element": e.cle, "nature": e.nature, "champ": e.champ, "avant": _texte(e.avant), "apres": _texte(e.apres)} for e in ecarts]
        ouverte = not exercices.est_valide(annee)
        return _essayer(lambda: {"ecarts": lignes(exercices.ecarts(annee)), "suggestions": lignes(exercices.suggestions(annee)) if ouverte else []})

    # ------------------------------------------------------------ règles apprises

    def changer_regle(self, demande: dict) -> dict:
        faire, partenaire, compte = demande["faire"], demande["partenaire"].strip(), demande["compte"].strip()
        if faire not in (ANNULER, RETABLIR, REPORTER):
            raise Refus(f"« faire » doit être : {ANNULER}, {RETABLIR}, {REPORTER}.")
        depart = self.p.lieu()
        self.p.aller({"page": "apprentissage"})
        o = self.f.apprentissage
        ident, r = next(((i, r) for i, r in o.regles.items() if (_texte(r["partenaire"]), _texte(r["compte"])) == (partenaire, compte)), (None, None))
        if r is None:
            raise Refus(f"Aucune règle {partenaire} → {compte} dans la liste.")
        if faire == REPORTER:
            annee = _essayer(lambda: o.reporter(r))
            resultat = f"reportée dans l'année {annee}"
        else:
            _essayer(lambda: (corrections.annuler_regle if faire == ANNULER else corrections.retablir_regle)(partenaire, compte))
            resultat = "annulée au prochain lancement" if faire == ANNULER else "rétablie au prochain lancement"
            o._marquer(ident, resultat)
        o.arbre_regles.selection_set(ident)
        o.arbre_regles.see(ident)
        fait = {"quoi": f"Règle {partenaire} → {compte}", "avant": _texte(r.get("etat")), "apres": resultat}
        self.p.dire_changements([fait], depart)
        return {"changements": [fait]}
