"""Les contrats : pour chaque onglet et sous-onglet, ce qui entre, d'où ça vient, et ce qui sort.

C'est la seule liste des liens du programme. La ligne de cases en bas de chaque page, la chaîne, le badge « Vérifié » et docs/contrats.md partent d'elle, et
outils/contrats.py compare le code à elle. Bibliothèque standard seulement : le contrôle tourne sans rien installer.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache

EXTERIEUR, PAGE = "exterieur", "page"


@dataclass(frozen=True)
class Entree:
    de: str                          # clé du contrat qui donne l'information
    quoi: str                        # une des sorties annoncées par ce contrat
    annees: tuple[int, ...] = (0,)   # années utilisées : 0 = l'année de la page, −1 = la précédente, 1 = la suivante
    obligatoire: bool = False        # vrai : sans contenu, la source bloque quand même la vérification
    comparaison: bool = False        # vrai : montré à côté des chiffres de la page, sans y entrer. La page ne l'attend pas pour être vérifiée
    sans_cadenas: bool = False       # vrai : la page en dépend, sans attendre que la source soit vérifiée. Ce qui bloque est dans chaine.py


@dataclass(frozen=True)
class Contrat:
    cle: str
    titre: str
    sorties: tuple[str, ...]
    entrees: tuple[Entree, ...] = ()
    genre: str = PAGE
    groupe: str = ""                   # la partie du programme qui produit la page (voir MODULES)
    onglet: str = ""                   # l'onglet de la fenêtre qui la montre
    page: str = ""                     # son nom dans l'historique ; {detail} : une page par compte, par assurance ou par employé
    dossiers: tuple[str, ...] = ()     # où sont les fichiers, sous entrees/ ou sorties/


def _ext(cle: str, titre: str, dossiers: tuple[str, ...], *sorties: str) -> Contrat:
    return Contrat(f"ext/{cle}", titre, sorties, genre=EXTERIEUR, dossiers=dossiers)


def _salaires(cle: str, titre: str, sorties: tuple[str, ...], *entrees: Entree) -> Contrat:
    return Contrat(f"salaires/{cle}", f"Salaires {titre}", sorties, entrees, groupe="salaires", onglet="salaires",
                   page=f"salaires/{cle}/{{annee}}", dossiers=("entrees/08_salaires", "sorties/salaires"))


def _document(cle: str, titre: str, *sorties: str) -> Contrat:
    return Contrat(f"documents/{cle}", f"Documents : {titre}", sorties, (Entree("ext/documents", "Pages reconnues et classées"),),
                   groupe="documents", onglet="documents", page=f"documents/{cle}/{{annee}}",
                   dossiers=("entrees/06_societe", "sorties/imports"))


def _societe(cle: str, titre: str, sorties: tuple[str, ...], *entrees: Entree, annuelle: bool = False, dossiers=()) -> Contrat:
    return Contrat(cle, titre, sorties, entrees, groupe="societe", onglet=cle, page=f"{cle}/{{annee}}" if annuelle else cle,
                   dossiers=("entrees/06_societe", *dossiers))


_LISTE = [
    # ------------------------------------------------------------ ce qui vient de l'extérieur
    _ext("paie", "Classeur de paie", ("entrees/08_salaires",), "Employés, bruts, LPP, impôt, taux", "Virements aux employés",
         "Fiches de paie Odoo", "Net définitif et charges", "Notes de frais", "Contrôles du classeur"),
    _ext("fiches_odoo", "Fiches de paie Odoo", ("entrees/14_fiches_odoo",), "Montants de chaque fiche, par employé et par mois"),
    _ext("fiche", "Tes corrections de la fiche de salaires", ("entrees/08_salaires",), "Année et part de salaire d'un virement",
         "Net dû corrigé, bonus, points"),
    _ext("polices", "Polices et notices des assurances", ("entrees/12_assurances",), "Taux, plafonds et montants LPP"),
    _ext("impot", "Tableau de l'impôt à la source", ("entrees/10_impot_source",), "Salaire, bonus, impôt et barème par mois"),
    _ext("contrats", "Contrats de travail et situation de l'employé", ("entrees/13_employes",), "Contrat, impôt à la source, famille et primes",
         "Ton choix du contrat en vigueur pour chaque mois"),
    _ext("releves", "Transactions bancaires", ("entrees/09_banques",), "Transactions et soldes"),
    _ext("dictees", "Tes corrections dictées", ("entrees/09_banques",), "Partenaire, catégorie, employé, mois", "Libellé corrigé"),
    _ext("transactions", "Transactions à réconcilier", ("entrees/02_transactions_a_reconcilier", "entrees/03_infos_bancaires"),
         "Transactions à rapprocher"),
    _ext("factures", "Factures et reçus", ("entrees/01_factures",), "Montant, date et partenaire des pièces"),
    _ext("comptabilisees", "Pièces déjà comptabilisées", ("entrees/04_comptabilite",), "Pièces déjà en comptabilité"),
    _ext("corrections", "Mes corrections", ("entrees/05_mes_corrections",), "Partenaire, pièce, statut et compte corrigés", "Règles annulées"),
    _ext("documents", "Documents comptables", ("entrees/07_documents",), "Pages reconnues et classées"),
    _ext("brevets", "Classeur des brevets", ("entrees/06_societe",), "Familles, dépôts et coûts"),
    _ext("societe", "Classeur de la société", ("entrees/06_societe",), "Liste des projets", "Liste des revenus"),
    _ext("demandes", "Tes demandes de modification", ("entrees/06_societe",), "Compte ajouté, modifié ou retiré",
         "Partenaire ajouté, modifié ou retiré"),
    # ------------------------------------------------------------ salaires
    Contrat("salaires/employes", "Salaires 1. Employés", ("Salaires bruts, allocations et primes par mois",),
            (Entree("employes", "Salaire brut, allocations et primes dus par mois", obligatoire=True),), groupe="salaires", onglet="salaires",
            page="salaires/employes/{detail}/{annee}", dossiers=("entrees/08_salaires", "sorties/salaires")),
    Contrat("salaires/assurances", "Salaires 2. Assurances", ("Taux, plafonds et montants LPP",),
            (Entree("ext/polices", "Taux, plafonds et montants LPP"), Entree("ext/paie", "Employés, bruts, LPP, impôt, taux")),
            groupe="salaires", onglet="salaires", page="assurances/{detail}/{annee}", dossiers=("entrees/12_assurances",)),
    Contrat("impot_source", "Salaires 3. Impôt à la source", ("Impôt par employé et par mois", "Salaire et bonus déclarés au canton par mois"),
            (Entree("ext/impot", "Salaire, bonus, impôt et barème par mois"),   # page source : elle n'attend aucune autre page
             Entree("employes", "Salaire brut, allocations et primes dus par mois", comparaison=True),
             Entree("employes", "Mois soumis à l'impôt à la source", comparaison=True)), groupe="impot_source", onglet="salaires",
            page="impot_source/{annee}", dossiers=("entrees/10_impot_source",)),
    _salaires("paye", "4. Fiches et payé", ("Net Odoo", "Payé par employé"),   # la banque dit ce qui a été payé, la fiche l'explique
              Entree("banques", "Transactions avec partenaire, catégorie, employé et mois"),
              Entree("ext/fiches_odoo", "Montants de chaque fiche, par employé et par mois"),
              Entree("ext/paie", "Fiches de paie Odoo"),   # l'Excel compare, et ne sert que pour un employé sans aucune fiche
              Entree("ext/paie", "Virements aux employés"), Entree("ext/fiche", "Année et part de salaire d'un virement")),
    _salaires("calcul", "5. Calcul", ("Net calculé", "Dû aux assurances et aux impôts"),
              Entree("salaires/assurances", "Taux, plafonds et montants LPP", obligatoire=True),
              Entree("salaires/employes", "Salaires bruts, allocations et primes par mois"), Entree("impot_source", "Impôt par employé et par mois"),
              Entree("controle_canton", "Écarts entre les contrats et le canton", sans_cadenas=True),
              Entree("ext/paie", "Employés, bruts, LPP, impôt, taux"), Entree("ext/paie", "Net définitif et charges")),
    _salaires("reconciliation", "6. Réconciliation", ("À payer ou à récupérer par employé",),
              Entree("salaires/paye", "Net Odoo", obligatoire=True), Entree("salaires/paye", "Payé par employé", (-2, -1, 0, 1), True),
              Entree("salaires/calcul", "Net calculé", obligatoire=True), Entree("salaires/calcul", "Dû aux assurances et aux impôts"),
              Entree("ext/paie", "Notes de frais"), Entree("ext/paie", "Contrôles du classeur"), Entree("ext/fiche", "Net dû corrigé, bonus, points", (-2, -1, 0))),
    _salaires("points", "À vérifier", ("Points à vérifier",), Entree("salaires/paye", "Payé par employé", obligatoire=True),
              Entree("salaires/paye", "Net Odoo", obligatoire=True), Entree("salaires/calcul", "Net calculé", obligatoire=True),
              Entree("ext/paie", "Contrôles du classeur"), Entree("ext/fiche", "Net dû corrigé, bonus, points", (-2, -1, 0))),
    _salaires("historique", "Historique", ("Changements du classeur de paie",), Entree("ext/paie", "Employés, bruts, LPP, impôt, taux")),
    _salaires("fiduciaire", "Excel fiduciaire", ("Excel pour la fiduciaire",),
              Entree("salaires/paye", "Payé par employé", (-2, -1, 0, 1), True), Entree("salaires/calcul", "Net calculé", obligatoire=True),
              Entree("ext/fiche", "Net dû corrigé, bonus, points", (-2, -1, 0)), Entree("ext/paie", "Net définitif et charges")),
    # ------------------------------------------------------------ banque
    Contrat("releve_bancaire", "Banques : Relevé bancaire", ("Transactions et soldes de chaque mois",),
            (Entree("ext/releves", "Transactions et soldes"),),   # page source, une par compte et par mois : elle n'attend aucune autre page
            groupe="banques", onglet="banques", page="releve_bancaire/{detail}/{annee}", dossiers=("entrees/09_banques", "sorties/banques")),
    Contrat("banques", "Banques : Travail", ("Transactions avec partenaire, catégorie, employé et mois", "Libellé corrigé"),
            (Entree("releve_bancaire", "Transactions et soldes de chaque mois", obligatoire=True), Entree("ext/dictees", "Partenaire, catégorie, employé, mois"),
             Entree("ext/dictees", "Libellé corrigé")),
            groupe="banques", onglet="banques", page="banques/{detail}/{annee}", dossiers=("entrees/09_banques", "sorties/banques")),
    Contrat("employes", "Données de l'employé", ("Salaire brut, allocations et primes dus par mois", "Mois soumis à l'impôt à la source",
             "Contrat en vigueur par mois : salaire annuel, taux, vacances, début et fin"),
            (Entree("ext/contrats", "Contrat, impôt à la source, famille et primes"),
             Entree("ext/contrats", "Ton choix du contrat en vigueur pour chaque mois")), groupe="employes", onglet="employes",
            page="employes/{detail}/{annee}", dossiers=("entrees/13_employes",)),
    Contrat("controle_canton", "Contrôle canton", ("Écarts entre les contrats et le canton",),
            (Entree("employes", "Salaire brut, allocations et primes dus par mois", obligatoire=True),
             Entree("employes", "Mois soumis à l'impôt à la source", obligatoire=True),
             Entree("impot_source", "Salaire et bonus déclarés au canton par mois", obligatoire=True)), groupe="controle_canton",
            onglet="controle_canton", page="controle_canton/{annee}"),
    # ------------------------------------------------------------ documents
    _document("ensemble", "vue d'ensemble", "État de chaque document"),
    _document("plan_comptable", "plan comptable", "Comptes du document"),
    _document("bilan", "bilan", "Lignes du bilan"),
    _document("compte_resultat", "compte de résultat", "Lignes du compte de résultat"),
    _document("grand_livre", "grand livre", "Écritures par compte et par partenaire"),
    _document("annexe", "annexe", "Texte de l'annexe"),
    _document("autre", "autres pages", "Pages non comptables"),
    # ------------------------------------------------------------ société
    _societe("brevets", "Brevets", ("Brevets et leurs coûts",), Entree("ext/brevets", "Familles, dépôts et coûts"),
             dossiers=("sorties",)),
    _societe("projets", "Projets", ("Projets et montants activés",), Entree("ext/societe", "Liste des projets")),
    _societe("revenus", "Revenus", ("Sources de revenus",), Entree("ext/societe", "Liste des revenus")),
    _societe("plan", "Plan comptable", ("Comptes de l'année",), Entree("documents/plan_comptable", "Comptes du document"),
             Entree("documents/grand_livre", "Écritures par compte et par partenaire"),
             Entree("ext/demandes", "Compte ajouté, modifié ou retiré"), Entree("plan", "Comptes de l'année", (-1,)), annuelle=True),
    _societe("partenaires", "Partenaires", ("Compte habituel de chaque partenaire",),
             Entree("documents/grand_livre", "Écritures par compte et par partenaire"), Entree("documents/plan_comptable", "Comptes du document"),
             Entree("ext/demandes", "Partenaire ajouté, modifié ou retiré"),
             Entree("partenaires", "Compte habituel de chaque partenaire", (-1,)), annuelle=True),
    _societe("annee", "Année comptable", ("Référentiel de l'année, verrouillé",), Entree("plan", "Comptes de l'année"),
             Entree("partenaires", "Compte habituel de chaque partenaire"), Entree("brevets", "Brevets et leurs coûts"),
             Entree("projets", "Projets et montants activés"), Entree("revenus", "Sources de revenus"), annuelle=True),
    # ------------------------------------------------------------ réconciliation
    Contrat("reconciliation", "Réconciliation", ("Transactions liées à leur pièce, avec leur compte",),
            (Entree("ext/transactions", "Transactions à rapprocher"), Entree("ext/factures", "Montant, date et partenaire des pièces"),
             Entree("ext/comptabilisees", "Pièces déjà en comptabilité"),
             Entree("ext/corrections", "Partenaire, pièce, statut et compte corrigés"), Entree("ext/corrections", "Règles annulées"),
             Entree("plan", "Comptes de l'année"), Entree("partenaires", "Compte habituel de chaque partenaire")),
            groupe="reconciliation", onglet="reconciliation", page="reconciliation", dossiers=("sorties", "sorties/pdf_renommes", "sorties/a_comptabiliser")),
    Contrat("apprentissage", "Apprentissage", ("Règles apprises et alertes",),
            (Entree("reconciliation", "Transactions liées à leur pièce, avec leur compte"),
             Entree("ext/corrections", "Partenaire, pièce, statut et compte corrigés"), Entree("ext/corrections", "Règles annulées"),
             Entree("plan", "Comptes de l'année"), Entree("partenaires", "Compte habituel de chaque partenaire")),
            groupe="apprentissage", onglet="apprentissage", page="apprentissage", dossiers=("sorties", "entrees/05_mes_corrections")),
]
CONTRATS: dict[str, Contrat] = {c.cle: c for c in _LISTE}

# ---------------------------------------------------------------- le code qui remplit ces contrats

SOCLE = "socle"   # ce que toutes les parties utilisent, et la fenêtre qui les assemble
# Début du nom d'un module → partie du programme. Un module absent d'ici est signalé par le contrôle.
MODULES = {
    **dict.fromkeys(("__main__", "affichage", "annee_choisie", "apercu_pdf", "bandeau_verification", "cadenas", "chaine", "changements", "config", "contrats", "copies", "fenetre", "installation", "ligne_chaine",
                     "navigation", "notes", "nuage", "onglet_etapes", "outils", "petit_detail", "pilote", "pilote_actions", "place_fenetre", "presence", "tableaux", "telecommande", "verification", "vue_chaine", "vue_notes"), SOCLE),
    **dict.fromkeys(("chargement", "corrections", "pdf_extraction", "rapprochement", "resultats", "sorties"), "reconciliation"),
    **dict.fromkeys(("apprentissage", "onglet_apprentissage"), "apprentissage"),
    **dict.fromkeys(("banques", "onglet_banques"), "banques"),
    **dict.fromkeys(("importation", "onglet_documents"), "documents"),
    **dict.fromkeys(("employes", "onglet_employes", "saisie_employe"), "employes"),
    **dict.fromkeys(("controle_canton", "onglet_controle"), "controle_canton"),
    **dict.fromkeys(("impot_source", "onglet_impot_source"), "impot_source"),
    **dict.fromkeys(("assurances", "onglet_assurances", "lpp", "onglet_bruts", "onglet_fiches", "onglet_salaires", "saisie_assurance", "salaires", "vue_lpp"), "salaires"),
    **dict.fromkeys(("exercices", "onglets_societe", "societe"), "societe"),
}
# Un module utilisé par une autre partie sans qu'aucun chiffre ne passe : (qui utilise, ce qui est utilisé) → pourquoi.
OUTILS_PARTAGES = {
    ("onglet_salaires", "onglet_impot_source"): "la page est affichée dans Salaires",
    ("banques.export", "salaires.fiche"): "message « fichier ouvert dans Excel »",
    ("onglet_banques", "salaires.fiche"): "message « fichier ouvert dans Excel »",
    ("banques.export", "salaires.reconciliation"): "mise en forme des feuilles Excel",
    ("importation.pages", "pdf_extraction"): "lecture du texte des images",
}
DOSSIERS_COMMUNS = {"entrees/11_verifications", "entrees/15_notes", "sorties/verifications"}


# ---------------------------------------------------------------- questions posées aux contrats

@cache
def avant(cle: str) -> tuple[str, ...]:
    """Les sources directes, sans la page elle-même (une année peut partir de l'année précédente), ni ce qui sert seulement à comparer."""
    return tuple(dict.fromkeys(e.de for e in CONTRATS[cle].entrees if e.de != cle and not e.comparaison))


@cache
def apres(cle: str) -> tuple[str, ...]:
    """Les pages qui utilisent directement celle-ci."""
    return tuple(c for c in CONTRATS if cle in avant(c))


def consequences(cle: str) -> list[str]:
    """Toutes les pages qui changent si celle-ci change, de proche en proche."""
    vues, reste = [], list(apres(cle))
    while reste:
        c = reste.pop(0)
        if c not in vues:
            vues.append(c)
            reste += apres(c)
    return vues


def utilisee_par(cle: str, sortie: str) -> list[str]:
    """Les pages qui reprennent cette sortie. Vide : elle s'arrête ici."""
    return [c.cle for c in CONTRATS.values() if any((e.de, e.quoi) == (cle, sortie) for e in c.entrees)]


@cache
def niveau(cle: str) -> int:
    """Le rang dans la chaîne : 0 pour l'extérieur, sinon un de plus que la source la plus avancée."""
    return max((niveau(s) + 1 for s in avant(cle)), default=0)


def liens(pages_seulement: bool = False) -> list[tuple[str, str]]:
    """[(source, page qui l'utilise)], sans doublon, comparaisons comprises."""
    return [(s, c) for c in CONTRATS for s in dict.fromkeys(e.de for e in CONTRATS[c].entrees if e.de != c) if not pages_seulement or CONTRATS[s].genre == PAGE]


def partie(module: str) -> str | None:
    """La partie du programme d'un module : « salaires.fiche » → « salaires »."""
    return MODULES.get(module) or MODULES.get(module.split(".")[0])


def problemes(contrats: Iterable[Contrat] | None = None) -> list[str]:
    """Ce qui rend la liste incohérente : source inconnue, information que la source n'annonce pas, page sans source, boucle."""
    connus = {c.cle: c for c in (CONTRATS.values() if contrats is None else contrats)}
    trouves = []
    for c in connus.values():
        if not c.sorties:
            trouves.append(f"{c.titre} : aucune sortie annoncée")
        if c.genre == PAGE and not c.entrees:
            trouves.append(f"{c.titre} : aucune entrée annoncée")
        for e in c.entrees:
            if e.de not in connus:
                trouves.append(f"{c.titre} : la source « {e.de} » n'a pas de contrat")
            elif e.quoi not in connus[e.de].sorties:
                trouves.append(f"{c.titre} : « {e.quoi} » n'est pas annoncé par {connus[e.de].titre}")
            if e.de == c.cle and any(a >= 0 for a in e.annees):
                trouves.append(f"{c.titre} : la page dépend d'elle-même la même année")
    if trouves:
        return trouves
    faits: set[str] = set()

    def suivre(cle: str, chemin: tuple[str, ...]) -> None:
        if cle in chemin:
            trouves.append("Boucle : " + " → ".join(connus[x].titre for x in (*chemin[chemin.index(cle):], cle)))
        elif cle not in faits:
            for e in connus[cle].entrees:
                if e.de != cle and not trouves:
                    suivre(e.de, (*chemin, cle))
            faits.add(cle)

    for cle in connus:
        suivre(cle, ())
    return trouves
