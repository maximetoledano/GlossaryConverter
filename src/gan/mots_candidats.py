# -*- coding: utf-8 -*-
"""Reconstitution des mots candidats a partir des expressions regulieres GAN.

Fonctionnalite appelee "reverse" dans la version d'origine : pour chaque
abreviation, elle liste les mots ou expressions concrets que l'expression
reguliere est censee couvrir, en developpant les optionnalites (suffixe '?')
et les groupes entre parentheses, y compris imbriques.

Exemple documente (cf. PDF, p.10) :

    "Personne(l(le)?)?s?"  ->  personnelles, personnelle, personnels,
                                personnel, personnes, personne

Implementation : mini-analyseur recursif borne (profondeur maximale) couvrant
les constructions utilisees dans les fichiers GAN : litteraux, optionnalites
'?', groupes '(...)' optionnels ou non, alternances '|', classes de
caracteres et echappements. Les metamaracteres plus avances ('*', '+',
'{n,m}') sont conserves tels quels : la generation reste indicative.
"""
from __future__ import annotations

PROFONDEUR_MAX = 60


def analyser_pattern(motif: str, profondeur: int = 0) -> list:
    """Developpe un motif en liste de chaines candidates concretes."""
    if profondeur > PROFONDEUR_MAX:
        # Garde-fou : evite toute recursion pathologique (limite de la version
        # d'origine, ou la recursion etait non bornee).
        return [_nettoyer(motif)]
    motif = _normaliser_espaces(motif)
    if not motif:
        return []
    resultat: list = []
    for branche in _decouper_alternances(motif):
        resultat.extend(_etendre(branche, profondeur))
    # Dedoublonnage en preservant l'ordre.
    vus: set = set()
    final: list = []
    for item in resultat:
        if item and item not in vus:
            vus.add(item)
            final.append(item)
    return final


# ---------------------------------------------------------------------------
# Decoupe syntaxique
# ---------------------------------------------------------------------------
def _normaliser_espaces(motif: str) -> str:
    """Remplace les espaces multiples par un espace simple (comportement
    d'origine), sans toucher a l'interieur des classes de caracteres."""
    sortie: list = []
    dans_classe = False
    index = 0
    while index < len(motif):
        caractere = motif[index]
        if caractere == "\\" and index + 1 < len(motif):
            sortie.append(motif[index:index + 2])
            index += 2
            continue
        if dans_classe:
            sortie.append(caractere)
            if caractere == "]":
                dans_classe = False
        elif caractere == "[":
            dans_classe = True
            sortie.append(caractere)
        elif caractere.isspace():
            sortie.append(" ")
            while index + 1 < len(motif) and motif[index + 1].isspace():
                index += 1
        else:
            sortie.append(caractere)
        index += 1
    return "".join(sortie)


def _decouper_alternances(motif: str) -> list:
    """Decoupe un motif sur ses alternances de premier niveau '|'.

    Les pipes situes dans un groupe '(...)' ou une classe '[...]' sont ignores.
    """
    morceaux: list = []
    buf: list = []
    prof = 0
    dans_classe = False
    index = 0
    while index < len(motif):
        caractere = motif[index]
        if caractere == "\\" and index + 1 < len(motif):
            buf.append(motif[index:index + 2])
            index += 2
            continue
        if dans_classe:
            buf.append(caractere)
            if caractere == "]":
                dans_classe = False
        elif caractere == "[":
            dans_classe = True
            buf.append(caractere)
        elif caractere == "(":
            prof += 1
            buf.append(caractere)
        elif caractere == ")":
            prof -= 1
            buf.append(caractere)
        elif caractere == "|" and prof == 0:
            morceaux.append("".join(buf))
            buf = []
        else:
            buf.append(caractere)
        index += 1
    morceaux.append("".join(buf))
    return morceaux


def _decouper_elements(motif: str) -> list:
    """Decoupe une branche en elements ('lit', texte), ('opt', contenu),
    ('grp', contenu)."""
    elements: list = []
    buf: list = []
    index = 0
    while index < len(motif):
        caractere = motif[index]
        if caractere == "\\" and index + 1 < len(motif):
            buf.append(motif[index:index + 2])
            index += 2
            continue
        if caractere == "[":
            fin = _fin_classe(motif, index)
            buf.append(motif[index:fin + 1])
            index = fin + 1
            continue
        if caractere == "(":
            if buf:
                elements.append(("lit", "".join(buf)))
                buf = []
            fin = _fin_groupe(motif, index)
            contenu = motif[index + 1:fin]
            optionnel = fin + 1 < len(motif) and motif[fin + 1] == "?"
            elements.append(("opt", contenu) if optionnel else ("grp", contenu))
            index = fin + (2 if optionnel else 1)
            continue
        if caractere == "?" and buf:
            # Optionnalite du caractere precedent ('s?' -> ('opt', 's')).
            # Le litteral accumule avant le caractere optionnel doit etre
            # valide en premier pour preserve l'ordre de lecture.
            dernier = buf.pop()
            if buf:
                elements.append(("lit", "".join(buf)))
                buf = []
            elements.append(("opt", dernier))
            index += 1
            continue
        buf.append(caractere)
        index += 1
    if buf:
        elements.append(("lit", "".join(buf)))
    return elements


def _fin_classe(motif: str, debut: int) -> int:
    """Renvoie l'index du ']' fermant la classe openante a 'debut'."""
    index = debut + 1
    while index < len(motif):
        if motif[index] == "\\":
            index += 2
            continue
        if motif[index] == "]":
            return index
        index += 1
    return len(motif) - 1


def _fin_groupe(motif: str, debut: int) -> int:
    """Renvoie l'index de la parenthese fermante correspondant a 'debut'."""
    prof = 0
    dans_classe = False
    index = debut
    while index < len(motif):
        caractere = motif[index]
        if caractere == "\\":
            index += 2
            continue
        if dans_classe:
            if caractere == "]":
                dans_classe = False
        elif caractere == "[":
            dans_classe = True
        elif caractere == "(":
            prof += 1
        elif caractere == ")":
            prof -= 1
            if prof == 0:
                return index
        index += 1
    return len(motif) - 1


# ---------------------------------------------------------------------------
# Extension
# ---------------------------------------------------------------------------
def _etendre(motif: str, profondeur: int) -> list:
    """Produit le produit cartesien des variantes d'une branche."""
    if profondeur > PROFONDEUR_MAX:
        return [motif]
    elements = _decouper_elements(motif)
    combinaisons: list = [[]]
    for type_element, contenu in elements:
        nouvelles: list = []
        if type_element == "opt":
            variantes = _etendre(contenu, profondeur + 1)
            for combo in combinaisons:
                for variante in variantes:
                    nouvelles.append(combo + [variante])
                nouvelles.append(combo)  # variante "absente"
        elif type_element == "grp":
            variantes = _etendre(contenu, profondeur + 1)
            for combo in combinaisons:
                for variante in variantes:
                    nouvelles.append(combo + [variante])
        else:  # "lit"
            propre = _nettoyer(contenu)
            for combo in combinaisons:
                nouvelles.append(combo + [propre])
        combinaisons = nouvelles
    return ["".join(morceaux) for morceaux in combinaisons]


def _nettoyer(motif: str) -> str:
    """Retire les echappements inutiles d'un litteral ('\\.' -> '.')."""
    if motif.startswith("["):
        return motif  # classe de caracteres : conservee telle quelle
    resultat: list = []
    index = 0
    while index < len(motif):
        caractere = motif[index]
        if caractere == "\\" and index + 1 < len(motif):
            suivant = motif[index + 1]
            if not (suivant.isalnum() or suivant in "wWsSbBdD"):
                resultat.append(suivant)
            else:
                resultat.append(caractere)
                resultat.append(suivant)
            index += 2  # l'echappement complet est consomme
            continue
        resultat.append(caractere)
        index += 1
    return "".join(resultat)
