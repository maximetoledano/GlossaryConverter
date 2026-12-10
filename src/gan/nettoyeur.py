# -*- coding: utf-8 -*-
"""Nettoyage et normalisation des textes avant / après conversion GAN.

Reprend les prérogatives documentées (PDF p.10) : articles et prépositions,
caractères spéciaux, caractères accentués. Le paramétrage est externalisé
dans ``config/exceptions.txt`` (voir le module :mod:`gan.exceptions`).

Deux points d'entrée utilisés par le moteur (:mod:`gan.convertisseur`) :

- :meth:`Nettoyeur.preparer` : normalisation AVANT application du glossaire
  (accents, puis suppression des caractères spéciaux non protégés) ;
- :meth:`Nettoyeur.finaliser` : normalisation APRÈS application du glossaire
  (réduction des espaces multiples, trim).
"""
from __future__ import annotations

import re
import unicodedata

from .parameters import NettoyeurParameters


class Nettoyeur:
    """Applique les règles de normalisation paramétrées.

    Les listes de mots grammaticaux et de caractères sont précompilées à la
    construction (ensemble de mots en minuscules, table de translation des
    accents) pour un coût nul par ligne traitée.
    """

    def __init__(self, params: NettoyeurParameters):
        """Args:
            params: paramètres de nettoyage (dataclass
                :class:`~gan.parameters.NettoyeurParameters`).
        """
        self.params = params
        self._set_articles = {m.lower() for m in params.articles_prepositions}
        self._table_accents = str.maketrans(
            {c: self._sans_accent(c) for c in params.caracteres_accentues}
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _sans_accent(caractere: str) -> str:
        """Décompose un caractère (NFD) et retire ses composantes diacritiques.

        Exemple : « é » → « e », « ç » → « c ».
        """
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
        """Supprime de ``texte`` les caractères spéciaux paramétrés.

        Les caractères listés dans ``separateurs_autorises`` (option CLI -p)
        sont protégés : ils ne sont jamais supprimés, même lorsque la
        suppression globale est activée (ce sont les séparateurs structurels
        qui matérialisent la composition de l'information en mode abrégé).
        """
        if not self.params.supprimer_caracteres_speciaux:
            return texte
        proteges = set(self.params.separateurs_autorises)
        a_supprimer = [c for c in self.params.caracteres_speciaux
                        if c not in proteges]
        for caractere in a_supprimer:
            texte = texte.replace(caractere, "")
        return texte

    def preparer(self, texte: str) -> str:
        """Normalisation appliquée AVANT l'application du glossaire.

        Ordre : normalisation des accents (si ``normaliser_accents``), puis
        suppression des caractères spéciaux (si ``supprimer_caracteres_
        speciaux``, hors séparateurs autorisés).
        """
        if self.params.normaliser_accents:
            texte = self.normaliser_accents(texte)
        texte = self.supprimer_caracteres_speciaux(texte)
        return texte

    def finaliser(self, texte: str) -> str:
        """Normalisation appliquée APRÈS l'application du glossaire : réduction
        des espaces multiples et suppression des espaces de tête/queue.

        Utilisée en mode permissif (le mode abrégé assemble des codes sans
        espaces intermédiaires).
        """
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
