"""Contrats de Reconsigliere : compare le code aux contrats de src/reconsigliere/contrats.py et dessine docs/contrats.md.

    python outils/contrats.py              régénère docs/contrats.md
    python outils/contrats.py --verifier   échoue si le code et les contrats ne disent pas la même chose
    python outils/contrats.py --hook       la même vérification, après une modification faite par Claude (code 2 si problème)
    python outils/contrats.py --changements   les contrats changés depuis le dernier accord de V : avant, après, pages touchées
    python outils/contrats.py --accord "ses mots"   note l'accord que V vient de donner à ces changements
    python outils/contrats.py --garde      avant une écriture faite par Claude : refuse le dossier des vérifications de V

Ce qui est signalé : une partie du programme qui en lit une autre, ou un dossier, sans que son contrat le dise ; un onglet, une étape
ou un module sans contrat ; une valeur écrite en dur ; un vert écrit ailleurs que par la chaîne ; un contrat changé sans l'accord de V ; un lien sans preuve (tests/test_chaine_preuves.py).
Bibliothèque standard seulement : le contrôle tourne sans installer les dépendances du programme.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs  # noqa: E402

PAGE_DOCS = Path("docs/contrats.md")
ACCORDS = Path("docs/accords_contrats.json")
PREUVES = Path("tests/test_chaine_preuves.py")
JUSTIFICATION = "# valeur fixe :"
SURVEILLES = ("src/reconsigliere/", "tests/test_chaine_preuves.py", "outils/contrats.py", "docs/contrats.md",
              "docs/accords_contrats.json")
_NEUTRES = {0, 1, 2, 12, 100}   # zéro, un, moitié, mois de l'année, pour cent
VERIFICATIONS = "11_verifications"
_CLES_CHEMIN = {"file_path", "notebook_path", "path", "devicePath"}
_ECRITURE = re.compile(rf"(?:>|\b(?:cp|mv|rm|tee|touch|mkdir|rsync|Copy-Item|Move-Item|Remove-Item|Set-Content|Out-File)\b)[^\n;|&]*{VERIFICATIONS}")
_ECRITURE_ACCORDS = re.compile(r"(?:>|\b(?:cp|mv|rm|tee|sed\s+-i|touch|truncate)\b)[^\n;|&]*accords_contrats")
_DOSSIER = re.compile(r"(?:entrees/)?(\d\d_[a-z_]+)(?:/.*)?")


def _charger(racine: Path, nom: str):
    spec = importlib.util.spec_from_file_location(f"controle_{nom}", racine / docs.PAQUET / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- ce que fait le code

def _dossiers_de_config(config) -> dict[str, str]:
    """{« DOSSIER_SALAIRES » : « entrees/08_salaires »}, deux niveaux au plus."""
    trouves = {}
    for nom, valeur in vars(config).items():
        if nom.startswith(("DOSSIER_", "FICHIER_")) and isinstance(valeur, Path) and valeur != config.RACINE:
            trouves[nom] = "/".join(valeur.relative_to(config.RACINE).parts[:2])
    return trouves


def _dossiers_utilises(arbre: ast.AST, connus: dict[str, str]) -> set[str]:
    trouves = set()
    for n in ast.walk(arbre):
        if isinstance(n, ast.Attribute) and n.attr in connus:
            trouves.add(connus[n.attr])
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and (m := _DOSSIER.fullmatch(n.value)):
            trouves.add(f"entrees/{m.group(1)}")
    return trouves


def _nombre(n: ast.AST) -> bool:
    return isinstance(n, ast.Constant) and type(n.value) in (int, float)


def valeurs_en_dur(texte: str) -> list[tuple[int, object]]:
    """[(ligne, valeur)] : nombres à virgule, et nombres qui multiplient ou divisent, sans justification sur la ligne."""
    lignes, trouvees = texte.splitlines(), set()
    for n in ast.walk(ast.parse(texte)):
        candidats = [n] if _nombre(n) and type(n.value) is float else []
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Mult, ast.Div)):
            textes = any(isinstance(x, (ast.List, ast.Tuple, ast.JoinedStr)) or isinstance(x, ast.Constant) and isinstance(x.value, str)
                         for x in (n.left, n.right))   # [None] * 3 répète, ce n'est pas un calcul
            candidats += [] if textes else [x for x in (n.left, n.right) if _nombre(x)]
        trouvees |= {(x.lineno, x.value) for x in candidats if x.value not in _NEUTRES and JUSTIFICATION not in lignes[x.lineno - 1]}
    return sorted(trouvees, key=str)


_COULEUR = re.compile(r"#([0-9A-Fa-f]{6})\b|[\"']([0-9A-Fa-f]{6})[\"']")
_COCHES = re.compile("[✔✓]")
VERT_PERMIS = {"bandeau_verification", "vue_chaine"}   # ils ne le posent que d'après l'état donné par la chaîne
FONDS_ACCEPTES = {("onglet_banques", "#c9efd3")}   # choisi par V le 30.12.2026 : fond des versements aux employés, jamais une couleur de texte (D115)

ECARTS_ACCEPTES = {("onglet_fiches", "#a6e9b8")}   # demandé par V le 30.12.2026 : la case d'un écart de 0 dans Fiches et payé, sans coche (D128)


def _verte(code: str) -> bool:
    r, v, b = (int(code[i:i + 2], 16) for i in (0, 2, 4))
    return v >= r + 12 and v >= b + 12


def verts(texte: str) -> list[tuple[int, str]]:
    """[(ligne, ce qui est vert)] : une couleur verte, une coche, ou VERT du bandeau. Le vert veut dire « vérifié », et rien d'autre."""
    trouves = []
    for n, ligne in enumerate(texte.splitlines(), 1):
        trouves += [(n, m.group()) for m in _COULEUR.finditer(ligne) if _verte(m.group(1) or m.group(2))]
        trouves += [(n, m.group()) for m in _COCHES.finditer(ligne)]
        if re.search(r"bandeau_verification(?: import .*\bVERT\b|\.VERT\b)", ligne) or re.search(r"""["'](?:\w*\s*)green\w*["']""", ligne):
            trouves.append((n, "VERT"))
    return trouves


# ---------------------------------------------------------------- contrôles

def _vert_accepte(f: Path, ligne: int, couleur: str) -> bool:
    """Les seuls verts choisis par V, chacun dans sa page et pour son usage."""
    texte = f.read_text(encoding="utf-8").splitlines()[ligne - 1]
    return ((f.stem, couleur) in FONDS_ACCEPTES and f'background="{couleur}"' in texte
            or (f.stem, couleur) in ECARTS_ACCEPTES and texte.startswith(f'ECART_NUL = "{couleur}"'))


def _controler_verts(racine: Path) -> list[str]:
    """Le vert veut dire « vérifié par V » : seuls les modules qui suivent la chaîne peuvent l'écrire."""
    return [f"{f.relative_to(racine).as_posix()}:{n} : « {quoi} » veut dire « vérifié » ; passe par bandeau_verification.signe ou couleur, "
            "ou prends une autre couleur" for f in sorted((racine / docs.PAQUET).rglob("*")) if f.suffix in (".py", ".html")
            and f.stem not in VERT_PERMIS for n, quoi in verts(f.read_text(encoding="utf-8")) if not _vert_accepte(f, n, quoi)]


def _controler_modules(racine: Path, c, connus: dict[str, str]) -> list[str]:
    problemes = []
    pages = [x for x in c.CONTRATS.values() if x.genre == c.PAGE]
    permis = {(c.CONTRATS[s].groupe, c.CONTRATS[p].groupe) for s, p in c.liens(True)}
    declares = {}   # partie → dossiers de ses pages et de leurs sources
    for p in pages:
        declares.setdefault(p.groupe, set()).update(p.dossiers, *(c.CONTRATS[s].dossiers for s in c.avant(p.cle)))
    tous = set().union(*declares.values(), c.DOSSIERS_COMMUNS)
    for nom, m in docs.modules(racine).items():
        if not m.source.is_relative_to(racine / docs.PAQUET):
            continue
        rel, texte = m.source.relative_to(racine).as_posix(), m.source.read_text(encoding="utf-8")
        partie = c.partie(nom)
        if partie is None:
            problemes.append(f"{rel} : module sans contrat, ajoute-le à MODULES")
            continue
        for autre in sorted(m.imports):
            source = c.partie(autre)
            if source in (None, c.SOCLE, partie) or partie == c.SOCLE or (nom, autre) in c.OUTILS_PARTAGES:
                continue
            if (source, partie) not in permis:
                problemes.append(f"{rel} utilise {autre}, mais aucun contrat de « {partie} » n'a d'entrée venant de « {source} »")
        if nom == "config":   # il nomme les dossiers et les tolérances, sans rien lire
            continue
        for d in sorted(_dossiers_utilises(ast.parse(texte), connus) - (tous if partie == c.SOCLE else declares.get(partie, set())
                                                                        | c.DOSSIERS_COMMUNS)):
            if d != "sorties" or partie != c.SOCLE:
                problemes.append(f"{rel} utilise le dossier {d}, absent des contrats de « {partie} »")
        problemes += [f"{rel}:{ligne} : valeur {v} écrite en dur ; mets-la dans config.py ou dans un onglet, "
                      f"ou justifie-la sur la ligne par « {JUSTIFICATION} raison »" for ligne, v in valeurs_en_dur(texte)]
    return problemes


def _affectation(racine: Path, fichier: str, nom: str):
    f = racine / docs.PAQUET / fichier
    for n in ast.parse(f.read_text(encoding="utf-8")).body if f.exists() else []:
        cible = n.targets[0] if isinstance(n, ast.Assign) else n.target if isinstance(n, ast.AnnAssign) else None
        if isinstance(cible, ast.Name) and cible.id == nom:
            return n.value
    return None


def _controler_onglets(racine: Path, c) -> list[str]:
    """Chaque onglet de la fenêtre et chaque étape de Salaires a son contrat."""
    problemes = []
    onglets = _affectation(racine, "onglets_societe.py", "ONGLETS")
    avec = {x.onglet for x in c.CONTRATS.values()}
    for cle, titre in ast.literal_eval(onglets) if onglets else []:
        if cle not in avec:
            problemes.append(f"L'onglet « {titre} » n'a pas de contrat")
    etapes = _affectation(racine, "salaires/etapes.py", "TITRES")
    for cle in ast.literal_eval(etapes) if etapes else {}:
        if f"salaires/{cle}" not in c.CONTRATS:
            problemes.append(f"L'étape « {cle} » de Salaires n'a pas de contrat")
    return problemes


def preuves(racine: Path) -> set[tuple[str, str]]:
    """Les liens dont une preuve est écrite : @preuve("source", "page")."""
    f = racine / PREUVES
    trouvees = set()
    for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))) if f.exists() else []:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "preuve":
            source, *pages = [a.value for a in n.args if isinstance(a, ast.Constant)]
            trouvees |= {(source, p) for p in pages}
    return trouvees


def _controler_preuves(racine: Path, c) -> list[str]:
    ecrites, liens = preuves(racine), set(c.liens())
    return ([f"Lien sans preuve : {c.CONTRATS[s].titre} → {c.CONTRATS[p].titre} (ajoute @preuve(\"{s}\", \"{p}\") dans {PREUVES.as_posix()})"
             for s, p in sorted(liens - ecrites)]
            + [f"Preuve d'un lien qui n'est dans aucun contrat : {s} → {p}" for s, p in sorted(ecrites - liens)])


# ---------------------------------------------------------------- l'accord de V

def _photo(c) -> dict[str, dict]:
    """Ce à quoi V donne son accord : ce qui entre, ce qui sort, où sont les fichiers, le nom dans l'historique. Pas les titres."""
    return {x.cle: {"titre": x.titre, "sorties": list(x.sorties), "dossiers": list(x.dossiers), "page": getattr(x, "page", ""),
                    "entrees": [{"de": e.de, "quoi": e.quoi, "annees": list(e.annees), "obligatoire": getattr(e, "obligatoire", False),
                                 **{k: True for k in ("comparaison", "sans_cadenas") if getattr(e, k, False)}}
                                for e in x.entrees]} for x in c.CONTRATS.values()}


def _empreinte(photo: dict) -> str:
    return hashlib.sha256(json.dumps(photo, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _accords(racine: Path) -> dict:
    f = racine / ACCORDS
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"accords": [], "contrats": {}}


def _phrases(contrat: dict | None, titres: dict[str, str]) -> list[str]:
    """Un contrat en français simple, une phrase par information."""
    if contrat is None:
        return []
    noms = {-2: "deux ans avant", -1: "l'année précédente", 0: "la même année", 1: "l'année suivante"}
    entrees = []
    for e in contrat["entrees"]:
        annees = "" if e["annees"] == [0] else f" ({', '.join(noms[a] for a in e['annees'])})"
        entrees.append(f"entre : {e['quoi']}, depuis {titres.get(e['de'], e['de'])}{annees}{', obligatoire' if e['obligatoire'] else ''}"
                       f"{', seulement pour comparer' if e.get('comparaison') else ''}"
                       f"{', sans attendre son cadenas' if e.get('sans_cadenas') else ''}")
    return [*entrees, *(f"sort : {s}" for s in contrat["sorties"]), *(f"dossier : {d}" for d in contrat["dossiers"]),
            *([f"nom dans l'historique : {contrat['page']}"] if contrat["page"] else [])]


def changements(racine: Path, c) -> list[dict]:
    """[{titre, avant, apres, touchees}] : chaque contrat différent de celui que V a accepté. Un titre ou un ordre changé n'en est pas un."""
    accepte, actuel, trouves = _accords(racine)["contrats"], _photo(c), []
    for cle in dict.fromkeys([*accepte, *actuel]):
        a, b = accepte.get(cle), actuel.get(cle)
        if {**(a or {}), "titre": ""} == {**(b or {}), "titre": ""}:
            continue
        avant = _phrases(a, {k: x["titre"] for k, x in accepte.items()})
        apres = _phrases(b, {k: x["titre"] for k, x in actuel.items()})
        # Une source seulement renommée ne doit pas passer pour un changement : comparer avec les titres du jour.
        meme = _phrases(a, {**{k: x["titre"] for k, x in accepte.items()}, **{k: x["titre"] for k, x in actuel.items()}})
        trouves.append({"titre": (b or a)["titre"], "avant": [p for p, m in zip(avant, meme) if m not in apres], "apres": [p for p in apres if p not in meme],
                        "nouveau": a is None, "retire": b is None,
                        "touchees": [actuel[x]["titre"] for x in c.consequences(cle)] if b else []})
    return trouves


def _dire(x: dict) -> str:
    lignes = [f"{x['titre']}{' (nouveau contrat)' if x['nouveau'] else ' (contrat retiré)' if x['retire'] else ''}"]
    lignes += [f"  avant, {p}" for p in x["avant"]] + [f"  après, {p}" for p in x["apres"]]
    if not x["avant"] and not x["apres"]:
        lignes.append("  l'ordre des informations a changé")
    return "\n".join([*lignes, f"  pages touchées ensuite : {', '.join(x['touchees']) or 'aucune'}"])


def _controler_accords(racine: Path, c) -> list[str]:
    lu = _accords(racine)
    if not lu["accords"]:
        return [f"{ACCORDS.as_posix()} manque : il garde les contrats acceptés par V"]
    if lu["accords"][-1]["empreinte"] != _empreinte(lu["contrats"]):
        return [f"{ACCORDS.as_posix()} a été modifié sans accord noté"]
    return [f"Contrat changé sans l'accord de V : {x['titre']}. Montre-lui « python outils/contrats.py --changements » et attends sa réponse"
            for x in changements(racine, c)]


def _noter_accord(racine: Path, c, paroles: str) -> int:
    if not paroles.strip():
        print("Refusé : il faut les mots de V.", file=sys.stderr)
        return 2
    lu, photo = _accords(racine), _photo(c)
    details = [_dire(x) for x in changements(racine, c)] if lu["accords"] else ["État de départ"]
    if not details:
        print("Aucun contrat n'a changé : rien à noter.")
        return 0
    lu["accords"].append({"le": date.today().isoformat(), "paroles": paroles.strip(), "changements": details, "empreinte": _empreinte(photo)})
    (racine / ACCORDS).write_text(json.dumps({"accords": lu["accords"], "contrats": photo}, ensure_ascii=False, indent=1) + "\n",
                                  encoding="utf-8", newline="\n")
    print("Accord noté :\n" + "\n".join(details))
    return 0


def verifier(racine: Path) -> list[str]:
    racine = Path(racine)
    c = _charger(racine, "contrats")
    problemes = c.problemes()
    if problemes:   # le reste suppose une liste cohérente
        return problemes
    problemes = _controler_modules(racine, c, _dossiers_de_config(_charger(racine, "config")))
    problemes += _controler_onglets(racine, c) + _controler_preuves(racine, c) + _controler_verts(racine) + _controler_accords(racine, c)
    f = racine / PAGE_DOCS
    if not f.exists() or f.read_text(encoding="utf-8").replace("\r\n", "\n") != page(c):
        problemes.append(f"{PAGE_DOCS.as_posix()} pas à jour (lance python outils/contrats.py)")
    return problemes


# ---------------------------------------------------------------- docs/contrats.md

def _annees(e) -> str:
    noms = {-2: "deux ans avant", -1: "l'année précédente", 0: "la même année", 1: "l'année suivante"}
    return "" if e.annees == (0,) else " (" + ", ".join(noms[a] for a in e.annees) + ")"


def page(c) -> str:
    ids = {cle: f"c{i}" for i, cle in enumerate(c.CONTRATS)}
    lignes = ["# Les contrats et la chaîne", "",
              "_Page générée par `python outils/contrats.py` à partir de `src/reconsigliere/contrats.py` : ne pas la modifier à la main._", "",
              "Pour chaque onglet et sous-onglet : ce qui entre, d'où ça vient, ce qui sort et où ça va. Un clic sur la ligne de cases en bas d'une page montre la même image, avec "
              "les badges.", "", "```mermaid", "flowchart LR"]
    lignes += [f'  {ids[x.cle]}{"([" if x.genre == c.EXTERIEUR else "["}"{x.titre}"{"])" if x.genre == c.EXTERIEUR else "]"}'
               for x in c.CONTRATS.values()]
    lignes += [f"  {ids[s]} --> {ids[p]}" for s, p in c.liens()] + ["```", ""]
    for x in c.CONTRATS.values():
        lignes += [f"## {x.titre}", ""]
        if x.genre == c.EXTERIEUR:
            lignes.append("Vient de l'extérieur : " + ", ".join(f"`{d}`" for d in x.dossiers) + ".")
        else:
            lignes.append("Ce qui entre :")
            lignes += ["", *(f"- {e.quoi} ← {c.CONTRATS[e.de].titre}{_annees(e)}{' (seulement pour comparer)' if getattr(e, 'comparaison', False) else ''}"
                             f"{' (sans attendre son cadenas)' if getattr(e, 'sans_cadenas', False) else ''}" for e in x.entrees)]
        lignes += ["", "Ce qui sort :", ""]
        for s in x.sorties:
            vers = [c.CONTRATS[p].titre for p in c.utilisee_par(x.cle, s)]
            lignes.append(f"- {s} → {', '.join(vers) if vers else 'repris par aucune autre page'}")
        lignes.append("")
    return "\n".join(lignes)


def _hook(racine: Path) -> int:
    """Appelé par Claude Code après chaque modification, et avant de finir. Lit la demande sur l'entrée standard."""
    try:
        demande = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        demande = {}
    if demande.get("stop_hook_active"):   # déjà renvoyé une fois au travail : ne pas tourner sans fin
        return 0
    fichier = str((demande.get("tool_input") or {}).get("file_path") or "").replace("\\", "/")
    if fichier and not any(s in fichier for s in SURVEILLES):
        return 0
    try:
        problemes = verifier(racine)
    except SyntaxError as e:
        problemes = [f"{e.filename or 'Python'} ligne {e.lineno} : {e.msg}"]
    if not problemes:
        return 0
    print("Les contrats ne correspondent plus au code (skill « contrats ») :\n- " + "\n- ".join(problemes), file=sys.stderr)
    return 2


def _chemins(x) -> list[str]:
    """Les chemins où un outil veut écrire, à tous les niveaux de sa demande. Le texte écrit dans un fichier n'en fait pas partie."""
    if isinstance(x, list):
        return [c for v in x for c in _chemins(v)]
    if isinstance(x, dict):
        return [c for k, v in x.items() for c in ([v] if isinstance(v, str) and k in _CLES_CHEMIN else _chemins(v))]
    return []


def _garde() -> int:
    """Appelé par Claude Code avant d'écrire : seule V vérifie ou révoque une page, dans la fenêtre."""
    try:
        demande = json.loads(sys.stdin.read() or "{}").get("tool_input") or {}
    except ValueError:
        return 0
    commande = demande.get("command")
    if any(ACCORDS.name in x for x in _chemins(demande)) or isinstance(commande, str) and _ECRITURE_ACCORDS.search(commande):
        print(f"Refusé : {ACCORDS.as_posix()} garde les accords de V. Il ne s'écrit que par « python outils/contrats.py --accord », avec ses mots.",
              file=sys.stderr)
        return 2
    if any(VERIFICATIONS in c for c in _chemins(demande)) or isinstance(commande, str) and _ECRITURE.search(commande):
        print(f"Refusé : entrees/{VERIFICATIONS} contient les vérifications de V. Seule V vérifie ou révoque une page, dans la fenêtre.",
              file=sys.stderr)
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python outils/contrats.py", description=__doc__.splitlines()[0])
    p.add_argument("--racine", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--verifier", action="store_true", help="vérifie sans rien écrire")
    p.add_argument("--hook", action="store_true", help="vérifie après une modification faite par Claude")
    p.add_argument("--changements", action="store_true", help="les contrats changés depuis le dernier accord de V")
    p.add_argument("--accord", metavar="MOTS_DE_V", help="note l'accord de V aux contrats changés")
    p.add_argument("--garde", action="store_true", help="refuse une écriture dans les vérifications de V")
    args = p.parse_args(argv)
    if args.garde:
        return _garde()
    if args.hook:
        return _hook(args.racine)
    if args.verifier:
        problemes = verifier(args.racine)
        print("\n".join(problemes) or "Le code et les contrats disent la même chose.")
        return 1 if problemes else 0
    c = _charger(args.racine, "contrats")
    if args.changements:
        print("\n\n".join(_dire(x) for x in changements(args.racine, c)) or "Aucun contrat n'a changé depuis le dernier accord de V.")
        return 0
    if args.accord is not None:
        return _noter_accord(args.racine, c, args.accord)
    (args.racine / PAGE_DOCS).write_text(page(c), encoding="utf-8", newline="\n")
    print(f"mis à jour : {PAGE_DOCS.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
