"""Classeur de paie fictif à la forme du classeur 2025 (onglets EMPLOYES, ANNEE, PAYé, Bank Transactions AAAA).

Trois employés fictifs, un cas de chaque règle d'imputation :
- Durand Alice : salaire 9'449.85 ; avril viré avec 431.75 de frais (9'881.60) ; frais de 1'838.01 marqués « Régularisation » ;
  solde de l'année précédente 5'000.00 ; prêt 5'000.00 ; remboursement de frais 110.80.
- Meier Bruno : salaire 4'885.50 ; mai viré avec 538.95 de frais (5'424.45).
- Rossi Carla : salaire 9'654.80 ; 391.49 = 286.17 de solde de l'année précédente + 105.32 de frais.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import openpyxl

MOIS = ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"]
EMPLOYES = ["Durand Alice", "Meier Bruno", "Rossi Carla"]

# (employé, code, {mois (1-12): montant}) - lignes de l'onglet PAYé
PAYE = [
    ("Durand Alice", "V1", {1: 9449.85, 2: 9449.85, 3: 9449.85, 4: 9449.85}),
    ("Durand Alice", "PAYE FRAIS", {1: 1838.01, 3: 110.80}),
    ("Durand Alice", "PAYE FRAIS", {4: 431.75}),
    ("Durand Alice", "PAYE HP", {6: 5000.00}),
    ("Meier Bruno", "V1", {4: 4885.50, 5: 4885.50}),
    ("Meier Bruno", "PAYE FRAIS", {4: 538.95}),
    ("Rossi Carla", "V1", {5: 9654.80, 6: 9654.80}),
    ("Rossi Carla", "PAYE FRAIS", {6: 105.32}),
    ("Rossi Carla", "PAYE HP", {6: 286.17}),
]

# (date, employé, type, montant, libellé, écriture)
VIREMENTS = [
    ("2025-01-24", "Durand Alice", "Régularisation 2024", 1838.01, "purchase of software", "BNK/2025/00001"),
    ("2025-02-05", "Durand Alice", "Salaire jan", 9449.85, "salary", "BNK/2025/00002"),
    ("2025-03-06", "Durand Alice", "Salaire fev", 9449.85, "salary", "BNK/2025/00003"),
    ("2025-04-02", "Durand Alice", "Salaire mar", 9449.85, "salary", "BNK/2025/00004"),
    ("2025-04-02", "Durand Alice", "Remboursement de frais mars", 110.80, "reimbursement", "BNK/2025/00005"),
    ("2025-05-02", "Durand Alice", "Salaire Avril", 9881.60, "salary", "BNK/2025/00006"),
    ("2025-06-24", "Durand Alice", "Régularisation 2024", 5000.00, "salary correction", "BNK/2025/00007"),
    ("2025-06-26", "Durand Alice", "Prêt / avance", 5000.00, "loan", "BNK/2025/00008"),
    ("2025-05-02", "Meier Bruno", "Salaire + remboursement", 5424.45, "salary + reimbursement", "BNK/2025/00009"),
    ("2025-05-27", "Meier Bruno", "Salaire", 4885.50, "salary", "BNK/2025/00010"),
    ("2025-05-27", "Rossi Carla", "Salaire", 9654.80, "salary", "BNK/2025/00011"),
    ("2025-06-23", "Rossi Carla", "Salaire", 391.49, "Debit salary", "BNK/2025/00012"),
    ("2025-06-24", "Rossi Carla", "Salaire", 9654.80, "salary", "BNK/2025/00013"),
    ("2025-03-25", "Meier Bruno", "Bonus 2024", 1200.00, "bonus", "BNK/2025/00014"),
]

# Onglet FRAIS : ce qui était dû hors période (lignes HP), par employé et par mois
FRAIS_HP = [("Durand Alice", {6: 5000.00}), ("Rossi Carla", {6: 290.00})]
# Lignes « Nom — Note » : (onglet, employé, mois, texte)
NOTES = [("PAYé", "Rossi Carla", 6, "le montant 286.17 est faux, il manque 3.83"),
         ("FRAIS", "Rossi Carla", 6, "vérifier ce montant")]

NET_DU = {"Durand Alice": 38200.00, "Meier Bruno": 9771.00, "Rossi Carla": 19309.60}


def verse_paye(employe: str) -> float:
    return round(sum(m for e, code, mois in PAYE if e == employe and code == "V1" for m in mois.values()), 2)


def creer_classeur_paie(chemin: Path, annee: int = 2025, verse: dict | None = None, frais: bool = True) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "SCHEMA"
    ws["B1"] = "FLUX DU CLASSEUR DE PAIE"

    emp = wb.create_sheet("EMPLOYES")
    emp["A1"] = "EMPLOYES — liste maîtresse"
    emp.append([])
    for i, titre in enumerate(["ID", "Nom complet", "Sexe", "N° AVS", "Entrée", "Sortie", "Actif", "Notes"], 1):
        emp.cell(6, i, titre)
    for i, nom in enumerate(EMPLOYES, 7):
        emp.cell(i, 1, f"E{i - 6}")
        emp.cell(i, 2, nom)
        emp.cell(i, 7, "Oui")
    emp.cell(10, 1, "E4")  # emplacement libre

    an = wb.create_sheet("ANNEE")
    an["A1"], an["B1"] = "ANNÉE", annee
    for col, titre in [(1, "Employé"), (50, "Net définitif"), (51, "Net selon ODOO"), (52, "Versé selon PAYE"),
                       (53, "Correction (de Fin d'année)"), (54, "Notes")]:
        an.cell(5, col, titre)
    an.cell(7, 1, "TOTAUX")
    verse = verse or {}
    for i, nom in enumerate(EMPLOYES, 8):
        an.cell(i, 1, f"{i - 7:02d} — {nom}")
        an.cell(i, 50, NET_DU[nom])
        an.cell(i, 52, verse.get(nom, verse_paye(nom)))
        an.cell(i, 54, "Année complète")
        an.cell(i, 56, nom)
    an.cell(11, 1, "E4 — emplacement libre")

    pay = wb.create_sheet("PAYé")
    pay["A1"], pay["G1"] = "PAYÉ - Transactions bancaire", annee
    pay.cell(5, 1, "Rubrique")
    for m, nom_mois in enumerate(MOIS, 5):
        pay.cell(5, m, nom_mois)
    r = 7
    for n, nom in enumerate(EMPLOYES, 1):
        pay.cell(r, 1, f"E{n} — {nom}")
        r += 1
        for e, code, mois in PAYE:
            if e != nom:
                continue
            pay.cell(r, 1, f"{nom} · {code}")
            pay.cell(r, 2, code)
            for m, montant in mois.items():
                pay.cell(r, 4 + m, montant)
            r += 1
        pay.cell(r, 1, f"TOTAL VERSÉ {nom}")
        pay.cell(r, 2, "PAYE TOT")
        r += 1
        pay.cell(r, 1, f"{nom} — Note")
        for onglet, e, m, texte in NOTES:
            if onglet == "PAYé" and e == nom:
                pay.cell(r, 4 + m, texte)
        pay.cell(r, 19, 1234.5)  # un total dans la ligne de note, à ignorer
        r += 2

    if frais:
        fr = wb.create_sheet("FRAIS")
        fr["A1"] = "FRAIS A Rembourser — notes de frais et frais/salaire hors période (le dû)"
        r = 5
        for n, nom in enumerate(EMPLOYES, 1):
            fr.cell(r, 1, "Rubrique")
            for m, nom_mois in enumerate(MOIS, 5):
                fr.cell(r, m, nom_mois)
            fr.cell(r + 1, 1, f"E{n} — {nom}")
            fr.cell(r + 2, 1, f"{nom} · Note de frais 1")
            fr.cell(r + 2, 2, "NOTE FRAIS")
            fr.cell(r + 2, 5, 99.0)
            fr.cell(r + 3, 1, f"{nom} · Frais/Salaire hors période 1")
            fr.cell(r + 3, 2, "HP")
            for e, mois in FRAIS_HP:
                if e == nom:
                    for m, montant in mois.items():
                        fr.cell(r + 3, 4 + m, montant)
            fr.cell(r + 3, 19, "=SUM(E1:P1)")
            fr.cell(r + 4, 1, f"TOTAL HORS PÉRIODE {nom}")
            fr.cell(r + 4, 2, "HP TOT")
            fr.cell(r + 4, 10, 99999.0)
            fr.cell(r + 5, 1, f"{nom} — Note")
            for onglet, e, m, texte in NOTES:
                if onglet == "FRAIS" and e == nom:
                    fr.cell(r + 5, 4 + m, texte)
            r += 8

    bk = wb.create_sheet(f"Bank Transactions {annee}")
    bk.append(["Date", "Employé", "Type", "Montant (CHF)", "IBAN (relevé)", "IBAN de référence", "Libellé", "Partenaire",
               "Catégorie", "Sous-catégorie", "Banque", "Écriture comptable", "Ordre passé par", "Rapprochement fiche",
               "InvID"])
    for i, (jour, nom, typ, montant, libelle, piece) in enumerate(VIREMENTS):
        d = jour if i % 2 else datetime.strptime(jour, "%Y-%m-%d")  # dates en texte et en date, comme dans le réel
        bk.append([d, nom, typ, montant, None, None, libelle, f"Société fictive SA, {nom}", "Salaires & RH", None,
                   "BANQUE-CHF", piece, "Société fictive SA", "à vérifier" if i % 3 == 0 else "OK — net de fiche", i])
    bk.append([None, None, "TOTAL", 99999.99])
    chemin.parent.mkdir(parents=True, exist_ok=True)
    wb.save(chemin)
    return chemin


# ------------------------------------------------------------------ étapes : calcul, fiches Odoo, taux (tout est fictif)

# employé : (mois travaillés, brut, retenues du calcul, impôt à la source en plus sur la fiche Odoo)
CALCUL = {
    "Durand Alice": ([1, 2, 3, 4], 11000.00, {"AVS SAL": 583.00, "AC SAL": 121.00, "AANP SAL": 166.00, "LPP SAL": 300.00,
                                              "IS SAL": 273.40, "FCF SAL": 6.60}, 100.15),
    "Meier Bruno": ([4, 5], 5700.00, {"AVS SAL": 302.10, "AC SAL": 62.70, "AANP SAL": 86.00, "LPP SAL": 360.28,
                                      "IS SAL": 0.0, "FCF SAL": 3.42}, 0.0),
    "Rossi Carla": ([5, 6], 11200.00, {"AVS SAL": 593.60, "AC SAL": 123.20, "AANP SAL": 169.00, "LPP SAL": 652.68,
                                       "IS SAL": 0.0, "FCF SAL": 6.72}, 0.0),
}
TAUX = [("AVS — salariée", "AVS SAL", 0.0435), ("AC — salariée", "AC SAL", 0.011), ("AANP — salariée", "AANP SAL", 0.01509)]


def _entete_mois(ws, r: int) -> None:
    ws.cell(r, 1, "Rubrique")
    ws.cell(r, 2, "Code")
    for m, nom_mois in enumerate(MOIS, 5):
        ws.cell(r, m, nom_mois)


def _ligne_mois(ws, r: int, libelle: str, code: str | None, valeurs: dict) -> None:
    ws.cell(r, 1, libelle)
    ws.cell(r, 2, code)
    for m, v in valeurs.items():
        ws.cell(r, 4 + m, v)


def ajouter_etapes(chemin: Path, sans: tuple = (), net: dict | None = None, odoo: dict | None = None,
                   libre_lpp: float = 0.0, ecart_total_lpp: float = 0.0, erreur: bool = False, facteur: float | None = 1.0) -> Path:
    """Ajoute TAUX, BRUT, LPP, IS, ODOO, DEFINITIVE et CONTROLES à un classeur de `creer_classeur_paie`.

    sans : onglets à ne pas créer ; net, odoo : {employé: montant ajouté au net de son premier mois} ; facteur 0 : classeur rempli de
    zéros ; facteur None : formules sans valeur calculée.
    """
    wb = openpyxl.load_workbook(chemin)
    net, odoo = net or {}, odoo or {}

    def val(x):
        return None if facteur is None else round(x * facteur, 2)

    ws = wb["EMPLOYES"]
    ws["D7"], ws["H7"] = "756.0000.0000.00", "Année complète"

    ws = wb.create_sheet("TAUX")
    _entete_mois(ws, 5)
    for r, (libelle, code, taux) in enumerate(TAUX, 7):
        _ligne_mois(ws, r, libelle, code, {m: taux for m in range(1, 13)})

    def blocs(onglet: str, lignes) -> None:
        ws = wb.create_sheet(onglet)
        _entete_mois(ws, 5)
        r = 12
        for n, nom in enumerate(EMPLOYES, 1):
            ws.cell(r, 1, f"E{n} — {nom}")
            for libelle, code, valeurs in lignes(nom):
                r += 1
                _ligne_mois(ws, r, libelle, code, valeurs)
            r += 3
        ws.cell(r, 1, "E4 — emplacement libre")
        if onglet == "LPP":
            _ligne_mois(ws, r + 1, " · employeur", "LPP EMP", {m: libre_lpp for m in range(1, 13)})

    def brut(nom):
        mois, montant, _r, _s = CALCUL[nom]
        return [(f"{nom} · Salaire 1", "SAL1", {m: val(montant) for m in mois}),
                (f"{nom} · Allocations familiales", "AF SAL", {m: 0 for m in mois}),
                (f"TOTAL BRUT {nom}", None, {m: val(montant) for m in mois})]

    def lpp(nom):
        mois, _b, ret, _s = CALCUL[nom]
        return [(f"{nom} · salariée", "LPP SAL", {m: val(ret["LPP SAL"]) for m in mois}),
                (f"{nom} · employeur", "LPP EMP", {m: val(ret["LPP SAL"]) for m in mois})]

    def fiche_odoo(nom):
        mois, montant, ret, plus = CALCUL[nom]
        is_ = ret["IS SAL"] + plus
        nets = {m: val(montant - sum(ret.values()) - plus) for m in mois}
        if facteur:
            nets[mois[0]] = round(nets[mois[0]] + odoo.get(nom, 0), 2)
        return [(f"{nom} · Salaire BRUT", 5000, {m: val(montant) for m in mois}),
                (f"{nom} · Cotisation AVS / AI / APG", 5010, {m: val(-ret["AVS SAL"]) for m in mois}),
                (f"{nom} · Impôt à la source", 5060, {m: val(-is_) for m in mois}),
                (f"{nom} · Salaire NET selon la fiche", "ODOO NET", nets)]

    def definitive(nom):
        mois, montant, ret, _s = CALCUL[nom]
        nets = {m: val(montant - sum(ret.values())) for m in mois}
        if facteur:
            nets[mois[0]] = round(nets[mois[0]] + net.get(nom, 0), 2)
        lignes = [(f"{nom} · Salaire brut", "BRUT", {m: val(montant) for m in mois}),
                  (f"{nom} · Assujetti AVS", "ASSUJ", {m: "Oui" for m in mois})]
        lignes += [(f"{nom} · {code}", code, {m: val(-x) for m in mois}) for code, x in ret.items()]
        lignes.append((f"NET DÉFINITIF {nom}", "NET", nets))
        for code, base in [("AVS TOT", "AVS SAL"), ("AC TOT", "AC SAL"), ("LPP TOT", "LPP SAL"), ("FCF TOT", "FCF SAL")]:
            lignes.append((f"TOTAL {code} {nom}", code, {m: val(2 * ret[base]) for m in mois}))
        lignes.append((f"TOTAL AF {nom}", "AF TOT", {m: val(250.0) for m in mois}))
        lignes.append((f"TOTAL LAA {nom}", "LAA TOT", {m: val(ret["AANP SAL"] + 20) for m in mois}))
        return lignes

    for onglet, lignes in [("BRUT", brut), ("LPP", lpp), ("ODOO", fiche_odoo), ("DEFINITIVE", definitive)]:
        if onglet not in sans:
            blocs(onglet, lignes)
    if "LPP" in wb.sheetnames:
        total = {}
        for mois, _b, ret, _s in CALCUL.values():
            for m in mois:
                total[m] = round(total.get(m, 0) + ret["LPP SAL"] * (facteur or 0), 2)
        _ligne_mois(wb["LPP"], 7, "TOTAL MENSUEL part salariée", "CHARGE LPP SAL",
                    {**total, 1: total.get(1, 0) + ecart_total_lpp})
    if "IS" not in sans:
        ws = wb.create_sheet("IS")
        _entete_mois(ws, 5)
        mois, _b, ret, _s = CALCUL["Durand Alice"]
        _ligne_mois(ws, 10, "Durand Alice", "IS", {m: val(ret["IS SAL"]) for m in mois})
        ws.cell(11, 1, "Durand Alice — Note")
        ws.cell(13, 1, "—")
    if erreur:
        wb["DEFINITIVE"].cell(13, 7, "#REF!")
    ws = wb.create_sheet("CONTROLES")
    for c, t in enumerate(["#", "Domaine", "Contrôle", "Attendu", "Constaté", "Écart", "Statut"], 1):
        ws.cell(6, c, t)
    for r, ligne in enumerate([(1, "ODOO", "Brut + déductions = net", 0, 0, 0, "OK"),
                               (4, "BRUT", "Brut général = salaires", 0, -170.5, -170.5, "ÉCART")], 7):
        for c, v in enumerate(ligne, 1):
            ws.cell(r, c, v)
    wb.save(chemin)
    return chemin
