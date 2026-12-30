"""Ce que la télécommande a changé, dit en phrases que V lit dans la bande et dans « Tout ce que Claude a fait »."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Faits:
    notes: list[dict] = field(default_factory=list)                    # [{quoi, avant, apres}], ce que V lit
    cases: list[tuple[str, str, str]] = field(default_factory=list)    # ce qui change à l'écran, à entourer

    def noter(self, quoi: str, avant: str, apres: str) -> None:
        self.notes.append({"quoi": quoi, "avant": avant, "apres": apres})


def dire(x: dict) -> str:
    """Un changement en une phrase : la valeur d'avant et la nouvelle, sauf pour ce qui est ajouté ou retiré."""
    if not x["avant"] and not x["apres"]:   # un traitement lancé : la phrase dit tout
        return x["quoi"].rstrip(".")
    if not x["avant"] and x["quoi"].endswith(("ajoutée", "ajouté", "écrite par le programme", "classeur de paie")):
        return f"{x['quoi']} : {x['apres']}"
    if not x["apres"] and x["quoi"].endswith(("retirée", "retiré")):
        return f"{x['quoi']} : {x['avant']}"
    return f"{x['quoi']} : {x['avant'] or 'vide'} → {x['apres'] or 'vide'}"
