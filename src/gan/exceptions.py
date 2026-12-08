# -*- coding: utf-8 -*-
"""Chargement du fichier de configuration exceptions.txt.

Format texte simple, encode UTF-8, avec sections entre crochets :

    [articles_prepositions]
    une, un, vers, toutes, ...

    [caracteres_speciaux]
    [, ], (, ), \, :, ., ...

- Les valeurs d'une section forment une liste separee par des virgules,
  sur une ou plusieurs lignes (les lignes vides et les commentaires "#" sont
  ignores).
- Echappements : "\\," designe la virgule elle-meme, "\\\\" designe
  l'antislash.
- Sections connues : articles_prepositions, caracteres_speciaux,
  caracteres_accentues. Une section inconnue provoque une erreur explicite.

Parser maison volontairement simple et tolerant : configparser (INI strict)
imposait des echappements ambigus pour les listes contenant des virgules,
des apostrophes ou des antislashs (cas des caracteres speciaux).
"""
from __future__ import annotations

from pathlib import Path

from .parameters import NettoyeurParameters


class ErreurExceptions(Exception):
    """Erreur de lecture du fichier exceptions.txt."""


SECTION_ARTICLES = "articles_prepositions"
SECTION_SPECIAUX = "caracteres_speciaux"
SECTION_ACCENTUES = "caracteres_accentues"

_SECTIONS_CONNUES = (SECTION_ARTICLES, SECTION_SPECIAUX, SECTION_ACCENTUES)


def charger_exceptions(chemin, fusionner: bool = True) -> dict:
    """Lit exceptions.txt et renvoie {"section": [valeurs]} pour les sections
    presentees dans le fichier (sections absentes : non renvoyees)."""
    chemin = Path(chemin)
    if not chemin.exists():
        raise ErreurExceptions(f"Fichier exceptions introuvable : {chemin}")
    try:
        contenu = chemin.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ErreurExceptions(f"Fichier exceptions illisible (encodage UTF-8 ?) : {exc}") from exc

    resultat: dict = {}
    section_courante = None
    tampon: list = []

    def _finaliser_section():
        nonlocal tampon
        if section_courante is not None:
            valeur = " ".join(tampon)
            resultat[section_courante] = _decouper(valeur)
        tampon = []

    for numero, ligne in enumerate(contenu.splitlines(), start=1):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.startswith("[") and ligne.endswith("]"):
            _finaliser_section()
            section_courante = ligne[1:-1].strip().lower()
            if section_courante not in _SECTIONS_CONNUES:
                raise ErreurExceptions(
                    f"Section inconnue ligne {numero} dans {chemin} : [{section_courante}] "
                    f"(sections attendues : {', '.join(_SECTIONS_CONNUES)})"
                )
            continue
        if section_courante is None:
            raise ErreurExceptions(
                f"Ligne {numero} hors section dans {chemin} : {ligne!r}"
            )
        tampon.append(ligne)
    _finaliser_section()

    for section in _SECTIONS_CONNUES:
        if section in resultat and not resultat[section]:
            raise ErreurExceptions(
                f"Section vide [{section}] dans {chemin} : au moins une valeur attendue."
            )
    return resultat


def _decouper(valeur: str) -> list:
    """Decoupe sur les virgules non echappees, en appliquant les echappements
    '\\,' (virgule litterale) et '\\\\' (antislash litteral)."""
    tokens: list = []
    courant: list = []
    index = 0
    while index < len(valeur):
        caractere = valeur[index]
        if caractere == "\\" and index + 1 < len(valeur):
            suivant = valeur[index + 1]
            if suivant in (",", "\\"):
                courant.append(suivant)
                index += 2
                continue
        if caractere == ",":
            tokens.append("".join(courant))
            courant = []
            index += 1
            continue
        courant.append(caractere)
        index += 1
    tokens.append("".join(courant))
    return [token.strip() for token in tokens if token.strip()]


def appliquer_aux_parametres(
    params_nettoyeur: NettoyeurParameters,
    contenu: dict,
    fusionner: bool = True,
) -> NettoyeurParameters:
    """Applique les listes lues dans exceptions.txt aux parametres du nettoyeur."""
    correspondances = {
        SECTION_ARTICLES: "articles_prepositions",
        SECTION_SPECIAUX: "caracteres_speciaux",
        SECTION_ACCENTUES: "caracteres_accentues",
    }
    for section_cle, attribut in correspondances.items():
        if section_cle not in contenu:
            continue
        valeurs = contenu[section_cle]
        if fusionner:
            existantes = list(getattr(params_nettoyeur, attribut))
            for valeur in valeurs:
                if valeur not in existantes:
                    existantes.append(valeur)
            setattr(params_nettoyeur, attribut, existantes)
        else:
            setattr(params_nettoyeur, attribut, list(valeurs))
    return params_nettoyeur
