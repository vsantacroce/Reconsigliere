"""Range les fiches de salaire d'Odoo : un PDF qui en contient plusieurs devient un fichier par employé et par mois.

    python outils/ranger_fiches_odoo.py DOSSIER_DE_TRAVAIL lot.pdf fiche.pdf …            montre ce qui serait rangé
    python outils/ranger_fiches_odoo.py DOSSIER_DE_TRAVAIL lot.pdf … --ecrire              range dans entrees/14_fiches_odoo
    … --mois lot.pdf:3=2026-05                                                             donne le mois d'une page au titre illisible

Rien n'est écrasé : une fiche déjà rangée est passée, une deuxième fiche du même mois reçoit « _2 ». Rien n'est ajouté à une page vérifiée.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pypdf import PdfReader, PdfWriter  # noqa: E402

from reconsigliere import config, employes, nuage, verification  # noqa: E402
from reconsigliere.salaires import copie, fiches_odoo  # noqa: E402


def _page_seule(lecteur: PdfReader, i: int) -> bytes:
    sortie, tampon = PdfWriter(), io.BytesIO()
    sortie.add_page(lecteur.pages[i])
    sortie.write(tampon)
    return tampon.getvalue()


def _employe(nom: str, noms: list[str]) -> str | None:
    """Le nom de l'employé dans Données de l'employé ; None s'il n'y en a pas un seul possible."""
    possibles = [n for n in noms if fiches_odoo._meme_personne(nom, n)]
    return possibles[0] if len(possibles) == 1 else None


def _place(dossier: Path, periode: tuple[int, int], fiche: dict) -> Path | None:
    """Le premier nom libre du mois ; None si la même fiche y est déjà."""
    n = 1
    while (f := dossier / (f"{periode[0]}-{periode[1]:02d}" + (f"_{n}" if n > 1 else "") + ".pdf")).exists():
        if fiches_odoo.lire_texte("\n".join(fiches_odoo.textes(f.read_bytes())))["lignes"] == fiche["lignes"]:
            return None
        n += 1
    return f


def ranger(sources: list[Path], mois: dict[tuple[str, int], tuple[int, int]], ecrire: bool) -> list[dict]:
    """Une ligne par page : {source, page, employe, periode, net, etat, fichier}."""
    noms, bilan = [employes.lire(e)["nom"] for e in employes.liste()], []
    for source in sources:
        contenu = source.read_bytes()
        lecteur = PdfReader(io.BytesIO(contenu))
        for i, texte in enumerate(fiches_odoo.textes(contenu)):
            x = {"source": source.name, "page": i + 1, "employe": "", "periode": None, "net": None, "etat": "", "fichier": ""}
            bilan.append(x)
            try:
                fiche = fiches_odoo.lire_texte(texte)
            except fiches_odoo.FormatInconnu as e:
                x["etat"] = f"pas rangée : {e}"
                continue
            employe, periode = _employe(fiche["nom"], noms), mois.get((source.name, i + 1)) or fiche["periode"]
            x.update(employe=employe or fiche["nom"], periode=periode, net=fiches_odoo._valeur(fiche, fiches_odoo.NET))
            if employe is None:
                x["etat"] = "pas rangée : employé inconnu dans Données de l'employé"
            elif periode is None:
                x["etat"] = "pas rangée : mois illisible, regarde la page puis donne-le avec --mois"
            elif verification.etat(copie.page("paye", periode[0])).verifiee:
                x["etat"] = f"pas rangée : la page Fiches et payé {periode[0]} est vérifiée"
            else:
                f = _place(config.DOSSIER_FICHES_ODOO / str(periode[0]) / employe, periode, fiche)
                x["etat"], x["fichier"] = ("déjà rangée", "") if f is None else ("rangée" if ecrire else "à ranger", f.name)
                if f is not None and ecrire:
                    nuage.ecrire_fichier(f, _page_seule(lecteur, i))
    return bilan


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("racine", type=Path)
    a.add_argument("pdf", type=Path, nargs="+")
    a.add_argument("--mois", action="append", default=[], metavar="FICHIER:PAGE=AAAA-MM")
    a.add_argument("--ecrire", action="store_true")
    o = a.parse_args()
    config.definir_racine(o.racine)
    mois = {}
    for m in o.mois:
        ou, quand = m.rsplit("=", 1)
        fichier, page = ou.rsplit(":", 1)
        mois[(fichier, int(page))] = tuple(int(x) for x in quand.split("-"))
    bilan = ranger(o.pdf, mois, o.ecrire)
    for x in bilan:
        periode = f"{x['periode'][0]}-{x['periode'][1]:02d}" if x["periode"] else "mois ?"
        print(f"{x['source']} p.{x['page']} | {x['employe']} | {periode} | {x['net']} | {x['etat']} {x['fichier']}")
    return 1 if any(x["etat"].startswith("pas rangée") for x in bilan) else 0


if __name__ == "__main__":
    sys.exit(main())
