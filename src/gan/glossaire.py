# -*- coding: utf-8 -*-
"""Lecture, validation et reconstitution du glossaire d'abréviations normalisées (GAN).

Format d'un fichier GAN (cf. document de référence, PDF) :

    expression_régulière_candidate=abréviation_code_court_de_substitution

- les commentaires sont pris en compte sous la forme « # commentaire jusqu'à
  la fin de la ligne » (y compris en cours de ligne) ;
- le séparateur est le **premier** ``=`` : l'abréviation peut contenir ``=`` ;
- l'ordre des lignes est important : ordre alphabétique inversé, expressions
  composites d'abord, puis mots simples, puis abréviations usuelles, chaque
  famille pouvant être suivie de blocs conflictuels ;
- convention permissive (``glossaire.pgan``) : abréviations en minuscules,
  majuscule initiale, point final (ex. « Actv. ») ;
- convention non-permissive (``glossaire.npgan``) : codes courts en
  MAJUSCULES (ex. « ACTV »).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


class ErreurGlossaire(Exception):
    """Erreur de lecture ou de validation d'un fichier GAN.

    Attributes:
        message: description lisible de l'anomalie détectée.
        ligne: numéro de ligne fautif (1-based) lorsque connu.
        chemin: fichier GAN concerné, lorsque connu.
    """

    def __init__(self, message: str, ligne: Optional[int] = None, chemin: Optional[str] = None):
        self.message = message
        self.ligne = ligne
        self.chemin = chemin
        localisation = f" (ligne {ligne})" if ligne is not None else ""
        fichier = f" dans {chemin}" if chemin else ""
        super().__init__(f"{message}{localisation}{fichier}")


@dataclass(frozen=True)
class EntreeGlossaire:
    """Une déclaration du fichier GAN : expression régulière candidate -> code court.

    Attributes:
        numero_ligne: numéro de ligne dans le fichier source (1-based), pour
            les messages d'erreur et les avertissements.
        motif: expression régulière telle que déclarée (compilée avec
            :data:`re.IGNORECASE`).
        abreviation: chaîne de substitution ; vide ⇒ suppression de la portion
            reconnue (voir :attr:`est_vide`).
        regex: motif précompilé (insensible à la casse).
    """

    numero_ligne: int
    motif: str
    abreviation: str
    regex: "re.Pattern[str]"

    @property
    def est_vide(self) -> bool:
        """True si l'abréviation déclarée est vide : la portion correspondante
        du texte est alors supprimée (utile en mode permissif pour les
        ponctuateurs et les termes à effacer)."""
        return self.abreviation.strip() == ""


class Glossaire:
    """Collection ordonnée d'entrées GAN, compilées et validées.

    L'ordre de déclaration est préservé : c'est lui qui arbitre les conflits
    entre expressions (mécanisme documenté des « blocs conflictuels »).
    """

    def __init__(self, entrees: Iterable[EntreeGlossaire], chemin: Optional[str] = None):
        """Args:
            entrees: entrées dans leur ordre de déclaration (préservez-le).
            chemin: fichier source d'où provient le glossaire (traçabilité des
                avertissements et erreurs).
        """
        self._entrees = list(entrees)
        self.chemin = chemin

    # ------------------------------------------------------------------
    # Proprietes
    # ------------------------------------------------------------------
    @property
    def entrees(self) -> list:
        """Copie defensive de la liste ordonnée des entrées déclarées."""
        return list(self._entrees)

    def __len__(self) -> int:
        """Nombre de déclarations valides du glossaire."""
        return len(self._entrees)

    def __iter__(self):
        """Parcours des entrées dans l'ordre de déclaration (ordre d'arbitrage
        des conflits entre expressions)."""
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
        """Construit un glossaire à partir d'un texte brut (pas de disque).

        Args:
            contenu: contenu d'un fichier GAN (lignes ``motif=abréviation``,
                commentaires « # », lignes vides ignorées).
            chemin: nom du fichier source, utilisé dans les messages d'erreur.

        Raises:
            ErreurGlossaire: séparateur absent, motif vide, regex invalide ou
                motif pouvant correspondre à la chaîne vide (avec n° de ligne).
        """
        entrees: list = []
        for numero, ligne_brute in enumerate(contenu.splitlines(), start=1):
            entree = cls._analyser_ligne(ligne_brute, numero, chemin)
            if entree is not None:
                entrees.append(entree)
        glossaire = cls(entrees, chemin=chemin)
        return glossaire

    @classmethod
    def _analyser_ligne(cls, ligne_brute: str, numero: int, chemin: Optional[str]):
        """Analyse une ligne brute du fichier GAN.

        Returns:
            :class:`EntreeGlossaire` si la ligne porte une déclaration valide,
            ``None`` si la ligne est vide ou entièrement commentée.

        Raises:
            ErreurGlossaire: déclaration invalide (séparateur ``=`` absent,
                motif vide, regex invalide ou correspondant à la chaîne vide).
        """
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
        """Détecte les déclarations suspectes (motifs dupliqués, susceptibles
        de masquer une déclaration antérieure).

        Returns:
            Liste de messages d'avertissement (journalisés en WARNING au
            chargement par :meth:`gan.convertisseur.Convertisseur.depuis_fichiers`).
        """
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
        """Retourne, pour chaque abréviation, l'ensemble des mots ou expressions
        candidats reconnus, reconstruits à partir des expressions régulières
        (développement des optionnalités « ? » et des groupes).

        C'est la fonctionnalité dite « reverse » du programme d'origine ; elle
        alimente l'onglet Excel « Mots candidats » et le endpoint REST
        ``/mots-candidats``.

        Returns:
            Dictionnaire ``{abréviation: [mots candidats]}``, trié par clé
            (insensible à la casse) ; l'abréviation vide est regroupée sous la
            clé « (suppression) ».
        """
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
