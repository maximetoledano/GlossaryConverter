# -*- coding: utf-8 -*-
"""Chargement du fichier de configuration ``exceptions.txt`` (règles du nettoyeur).

Format texte simple, encodage UTF-8 (BOM toléré), avec sections entre
crochets — une section par famille de règles :

    [articles_prepositions]
    une, un, vers, toutes, ...

    [caracteres_speciaux]
    [, ], (, ), \\, :, ., ...

    [caracteres_accentues]
    à, â, ä, é, è, ...

Règles de format :

- les valeurs d'une section forment une liste séparée par des virgules, sur
  une ou plusieurs lignes (les lignes vides et les commentaires « # » sont
  ignorés) ;
- échappements : ``\\,`` désigne la virgule littérale, ``\\\\`` désigne
  l'antislash littéral ;
- sections connues : ``articles_prepositions``, ``caracteres_speciaux``,
  ``caracteres_accentues`` ; une section inconnue, une ligne hors section ou
  une section vide provoque une erreur explicite (avec n° de ligne).

Parser maison volontairement simple et tolérant : ``configparser`` (INI
strict) imposait des échappements ambigus pour les listes contenant des
virgules, des apostrophes ou des antislashs (cas des caractères spéciaux).
"""
from __future__ import annotations

from pathlib import Path

from .parameters import NettoyeurParameters


class ErreurExceptions(Exception):
    """Erreur de lecture ou de validation du fichier ``exceptions.txt``."""


#: Nom de la section listant les articles/prépositions ignorés du texte.
SECTION_ARTICLES = "articles_prepositions"
#: Nom de la section listant les caractères spéciaux supprimables.
SECTION_SPECIAUX = "caracteres_speciaux"
#: Nom de la section listant les caractères accentués normalisables.
SECTION_ACCENTUES = "caracteres_accentues"

#: Tuple des sections reconnues ; toute autre section est rejetée explicitement.
_SECTIONS_CONNUES = (SECTION_ARTICLES, SECTION_SPECIAUX, SECTION_ACCENTUES)


def charger_exceptions(chemin, fusionner: bool = True) -> dict:
    """Lit ``exceptions.txt`` et renvoie ``{"section": [valeurs]}`` pour les
    sections présentes dans le fichier (les sections absentes ne sont pas
    renvoyées, ce qui laisse subsister les valeurs par défaut du code).

    Args:
        chemin: fichier texte UTF-8 au format à sections (cf. docstring module).
        fusionner: réservé aux appelants soucieux de la sémantique ; la fusion
            effective avec les défauts est pilotée par
            :func:`appliquer_aux_parametres`.

    Raises:
        ErreurExceptions: fichier introuvable, illisible, section inconnue,
            ligne hors section ou section vide.
    """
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
    """Découpe une valeur de section sur ses virgules non échappées.

    Applique les échappements ``\\,`` (virgule littérale conservée dans un
    jeton) et ``\\\\`` (antislash littéral). Les jetons vides ou purement
    espacés sont éliminés ; chaque jeton est passé par ``strip()``.
    """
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
    """Applique les listes lues dans ``exceptions.txt`` aux paramètres du nettoyeur.

    Args:
        params_nettoyeur: instance de :class:`NettoyeurParameters` mutée en place.
        contenu: dictionnaire ``{section: [valeurs]}`` fourni par
            :func:`charger_exceptions` (seules les sections présentes sont
            appliquées).
        fusionner: ``True`` (défaut) : les valeurs du fichier sont ajoutées aux
            valeurs par défaut du code sans doublon ; ``False`` : les listes du
            fichier remplacent intégralement les listes par défaut.

    Returns:
        Le même objet ``params_nettoyeur``, pour chaînage.
    """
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
