# -*- coding: utf-8 -*-
"""Detection des doublons sur libelles generes.

Reprend le principe documente (PDF p.14) : deux libelles obtenus apres
traitement sont juges identiques au-dela du seuil de detection (-s) ; la cle
de groupement est donc le libelle tronque a ce seuil. Une valeur de seuil
<= 0 desactive la troncature : la comparaison porte alors sur le libelle
complet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .convertisseur import LigneConversion


@dataclass
class Doublon:
    """Groupe de lignes dont le libelle genere est juge identique."""

    libelle_court_genere: str
    lignes_entree: List[str] = field(default_factory=list)

    @property
    def nombre(self) -> int:
        return len(self.lignes_entree)

    def vers_dictionnaire(self) -> dict:
        return {
            "libelle_court_genere": self.libelle_court_genere,
            "lignes_entree": list(self.lignes_entree),
            "nombre": self.nombre,
        }


def detecter_doublons(lignes: List[LigneConversion], seuil: int) -> List[Doublon]:
    """Retourne les groupes de doublons (nombre >= 2), tries par libelle."""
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
