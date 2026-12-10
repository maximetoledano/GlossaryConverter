# -*- coding: utf-8 -*-
"""Nettoyage et normalisation des textes avant / apres conversion GAN.

Reprend les prerogatives documentees (PDF p.10) : articles et prepositions,
caracteres speciaux, caracteres accentues. Le paramétrage est externalisé
dans config/exceptions.txt (voir le module exceptions).
"""
from __future__ import annotations

import re
import unicodedata

from .parameters import NettoyeurParameters


class Nettoyeur:
    """Applique les regles de normalisation parametrees."""

    def __init__(self, params: NettoyeurParameters):
        self.params = params
        self._set_articles = {m.lower() for m in params.articles_prepositions}
        self._table_accents = str.maketrans(
            {c: self._sans_accent(c) for c in params.caracteres_accentues}
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _sans_accent(caractere: str) -> str:
        decompose = unicodedata.normalize("NFD", caractere)
        return "".join(
            composant for composant in decompose if not unicodedata.combining(composant)
        )

    def normaliser_accents(self, texte: str) -> str:
        """Remplace les caracteres accentues parametres par leur forme neutre.

        Les autres accentuations eventuelles sont traitees via NFD.
        """
        texte = texte.translate(self._table_accents)
        decompose = unicodedata.normalize("NFD", texte)
        return "".join(
            composant for composant in decompose if not unicodedata.combining(composant)
        )

    def supprimer_caracteres_speciaux(self, texte: str) -> str:
        if not self.params.supprimer_caracteres_speciaux:
            return texte
        proteges = set(self.params.separateurs_autorises)
        a_supprimer = [c for c in self.params.caracteres_speciaux
                        if c not in proteges]
        for caractere in a_supprimer:
            texte = texte.replace(caractere, "")
        return texte

    def preparer(self, texte: str) -> str:
        """Normalisation appliquee AVANT l'application du glossaire."""
        if self.params.normaliser_accents:
            texte = self.normaliser_accents(texte)
        texte = self.supprimer_caracteres_speciaux(texte)
        return texte

    def finaliser(self, texte: str) -> str:
        """Normalisation appliquee APRES l'application du glossaire (mode
        permissif) : reduction des espaces multiples et trim."""
        return re.sub(r"\s+", " ", texte).strip()

    # ------------------------------------------------------------------
    def est_mot_grammatical(self, mot: str) -> bool:
        """True si le mot est un article / preposition pris en compte.

        Les ponctuations de fin sont ignorees, sauf lorsque la forme depouillee
        est un article monosyllabique ("a", "l'", ...) : cela protege les
        abreviations se terminant par un point (ex. "A." ne doit pas etre
        confondu avec l'article "a").
        """
        propre = mot.strip().lower()
        if not propre:
            return False
        if propre in self._set_articles:
            return True
        depouille = propre.strip(".,;:!?()[]{}<>").lower()
        if depouille != propre and depouille in self._set_articles and len(depouille) > 1:
            return True
        return False

    def est_mot_vide(self, mot: str) -> bool:
        """True si le mot ne porte aucune information (vide ou grammatical)."""
        propre = mot.strip()
        if not propre:
            return True
        return self.est_mot_grammatical(propre)
