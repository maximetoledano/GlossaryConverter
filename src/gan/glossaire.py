# -*- coding: utf-8 -*-
"""Lecture, validation et reconstitution du glossaire d'abreviations normalisees.

Format d'un fichier GAN (cf. documentation PDF) :

    expression_reguliere_candidate=abreviation_code_court_de_substitution

- Les commentaires sont pris en compte sous la forme "# commentaire jusqu'a la
  fin de la ligne".
- L'ordre des lignes est important : ordre alphabetique inverse, expressions
  composites d'abord, puis mots simples, puis abreviations usuelles, chaque
  famille pouvant etre suivie de blocs conflictuels.
- Convention permissive : abreviations en minuscules, majuscule initiale,
  point final (ex. "Actv.").
- Convention non-permissive : codes courts en majuscules (ex. "ACTV").
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


class ErreurGlossaire(Exception):
    """Erreur de lecture ou de validation d'un fichier GAN."""

    def __init__(self, message: str, ligne: Optional[int] = None, chemin: Optional[str] = None):
        self.message = message
        self.ligne = ligne
        self.chemin = chemin
        localisation = f" (ligne {ligne})" if ligne is not None else ""
        fichier = f" dans {chemin}" if chemin else ""
        super().__init__(f"{message}{localisation}{fichier}")


@dataclass(frozen=True)
class EntreeGlossaire:
    """Une declaration du fichier GAN : regex candidate -> code court."""

    numero_ligne: int
    motif: str
    abreviation: str
    regex: "re.Pattern[str]"

    @property
    def est_vide(self) -> bool:
        """Declaration dont l'abreviation est vide : la portion correspondante
        du texte est supprimee (utile en mode permissif pour les ponctuateurs)."""
        return self.abreviation.strip() == ""


class Glossaire:
    """Collection ordonnee d'entrees GAN, compilees et validees.

    L'ordre de declaration est preserve : c'est lui qui arbitre les conflits
    entre expressions (mecanisme documente des "blocs conflictuels").
    """

    def __init__(self, entrees: Iterable[EntreeGlossaire], chemin: Optional[str] = None):
        self._entrees = list(entrees)
        self.chemin = chemin

    # ------------------------------------------------------------------
    # Proprietes
    # ------------------------------------------------------------------
    @property
    def entrees(self) -> list:
        return list(self._entrees)

    def __len__(self) -> int:
        return len(self._entrees)

    def __iter__(self):
        return iter(self._entrees)

    # ------------------------------------------------------------------
    # Chargement
    # ------------------------------------------------------------------
    @classmethod
    def charger(cls, chemin, encoding: str = "utf-8-sig") -> "Glossaire":
        """Lit et valide un fichier GAN.

        L'encodage par defaut est utf-8-sig pour tolerer un eventuel BOM
        (fichiers edites sous Windows). Portabilite Windows / Linux assuree.
        """
        chemin = Path(chemin)
        if not chemin.exists():
            raise ErreurGlossaire(f"Fichier GAN introuvable : {chemin}", chemin=str(chemin))
        try:
            contenu = chemin.read_text(encoding=encoding)
        except UnicodeDecodeError as exc:
            raise ErreurGlossaire(
                f"Fichier GAN illisible (encodage {encoding} ?) : {exc}", chemin=str(chemin)
            ) from exc
        return cls.depuis_texte(contenu, chemin=str(chemin))

    @classmethod
    def depuis_texte(cls, contenu: str, chemin: Optional[str] = None) -> "Glossaire":
        entrees: list = []
        for numero, ligne_brute in enumerate(contenu.splitlines(), start=1):
            entree = cls._analyser_ligne(ligne_brute, numero, chemin)
            if entree is not None:
                entrees.append(entree)
        glossaire = cls(entrees, chemin=chemin)
        return glossaire

    @classmethod
    def _analyser_ligne(cls, ligne_brute: str, numero: int, chemin: Optional[str]):
        ligne = ligne_brute.strip()
        # Commentaire : "#" jusqu'a la fin de la ligne (y compris en cours de
        # ligne). Limite documentee : un "#" literal dans une regex doit etre
        # evite ou la ligne reorganisee.
        if "#" in ligne:
            ligne = ligne.split("#", 1)[0].strip()
        if not ligne:
            return None
        if "=" not in ligne:
            raise ErreurGlossaire(
                "Declaration GAN invalide : le separateur '=' est absent", ligne=numero, chemin=chemin
            )
        motif, _, abreviation = ligne.partition("=")
        motif = motif.strip()
        abreviation = abreviation.strip()
        if not motif:
            raise ErreurGlossaire("Declaration GAN invalide : expression reguliere vide", ligne=numero, chemin=chemin)
        try:
            regex = re.compile(motif, re.IGNORECASE)
        except re.error as exc:
            raise ErreurGlossaire(
                f"Expression reguliere invalide : {exc}", ligne=numero, chemin=chemin
            ) from exc
        if regex.match("") is not None:
            raise ErreurGlossaire(
                "Expression reguliere pouvant correspondre a la chaine vide : "
                "elle provoque des substitutions en cascade",
                ligne=numero,
                chemin=chemin,
            )
        return EntreeGlossaire(numero_ligne=numero, motif=motif, abreviation=abreviation, regex=regex)

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------
    def avertissements(self) -> list:
        """Detecte les declarations suspectes (doublons de motifs, motifs
        potentiellement ombreés par une declaration anterieure)."""
        alertes: list = []
        motifs_vus: dict = {}
        for entree in self._entrees:
            motif_normalise = entree.motif.lower()
            if motif_normalise in motifs_vus:
                alertes.append(
                    f"Motif duplique (lignes {motifs_vus[motif_normalise]} et {entree.numero_ligne}) : {entree.motif!r}"
                )
            else:
                motifs_vus[motif_normalise] = entree.numero_ligne
        return alertes

    # ------------------------------------------------------------------
    # Reconstitution (onglet "Mots candidats")
    # ------------------------------------------------------------------
    def mots_candidats(self) -> dict:
        """Retourne, pour chaque abreviation, l'ensemble des mots ou expressions
        candidats reconnus, reconstruits a partir des expressions regulieres
        (developpement des optionnalites '?' et des groupes)."""
        from .mots_candidats import analyser_pattern

        convergence: dict = {}
        for entree in self._entrees:
            candidats = analyser_pattern(entree.motif)
            cle = entree.abreviation if entree.abreviation else "(suppression)"
            existants = convergence.setdefault(cle, [])
            for candidat in candidats:
                if candidat not in existants:
                    existants.append(candidat)
        for cle in convergence:
            convergence[cle] = sorted(convergence[cle], key=lambda m: (m.lower(), m))
        return dict(sorted(convergence.items(), key=lambda item: item[0].lower()))
