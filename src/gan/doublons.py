# -*- coding: utf-8 -*-
"""Détection des doublons sur les libellés générés.

Reprend le principe documenté (PDF p.14) : deux libellés obtenus après
traitement sont jugés identiques au-delà du seuil de détection (option CLI
``-s`` / paramètre ``seuil_doublons``) ; la clé de groupement est donc le
libellé de sortie tronqué à ce seuil. Une valeur de seuil <= 0 désactive la
troncature : la comparaison porte alors sur le libellé complet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .convertisseur import LigneConversion


@dataclass
class Doublon:
    """Groupe de lignes d'entrée dont le libellé généré est jugé identique.

    Attributes:
        libelle_court_genere: libellé de sortie tronqué au seuil ; sert de clé
            d'identité du groupe.
        lignes_entree: lignes d'origine (telles que lues dans le dictionnaire
            ``-i``) ayant produit ce libellé, dans l'ordre de traitement.
    """

    libelle_court_genere: str
    lignes_entree: List[str] = field(default_factory=list)

    @property
    def nombre(self) -> int:
        """Nombre de lignes d'entrée regroupées sous ce libellé."""
        return len(self.lignes_entree)

    def vers_dictionnaire(self) -> dict:
        """Sérialisation JSON-compatible (API REST, diagnostics)."""
        return {
            "libelle_court_genere": self.libelle_court_genere,
            "lignes_entree": list(self.lignes_entree),
            "nombre": self.nombre,
        }


def detecter_doublons(lignes: List[LigneConversion], seuil: int) -> List[Doublon]:
    """Retourne les groupes de doublons (taille >= 2), du plus fréquent au
    moins fréquent (à nombre égal, ordre alphabétique du libellé).

    Args:
        lignes: lignes de sortie du moteur (indifféremment des deux modes).
        seuil: longueur de troncature de la clé d'identité ; <= 0 : le libellé
            complet sert de clé (comparaison intégrale).

    Returns:
        Liste de :class:`Doublon`, vide si aucun libellé n'est partagé.
    """
    groups: dict = {}
    ordre: list = []
    for ligne in lignes:
        cle = ligne.libelle_tronque(seuil)
        if cle not in groups:
            groups[cle] = []
            ordre.append(cle)
        groups[cle].append(ligne.entree)
    resultat = [
        Doublon(libelle_court_genere=cle, lignes_entree=groups[cle])
        for cle in ordre
        if len(groups[cle]) >= 2
    ]
    resultat.sort(key=lambda d: (d.nombre, d.libelle_court_genere.lower()), reverse=True)
    return resultat
