# -*- coding: utf-8 -*-
"""Moteur de conversion GAN.

L'algorithme est conserve du programme d'origine (GAN_Convert_Texte_Abrev.py) :

Mode permissif (defaut) :
    Chaque entree du glossaire est appliquee EN SEQUENCE sur le texte courant
    (substitution regex -> abreviation), dans l'ordre de declaration du fichier
    GAN (ordre alphabetique inverse + blocs conflictuels). Le reste du texte
    est conserve ; les articles / prepositions parametres sont retires ; les
    espaces multiples sont reduits.

Mode abrégé (non-permissif, option -a) :
    Le texte est parcouru mot a mot ; chaque mot est confronte aux expressions
    du glossaire dans leur ordre de declaration (le premier motif correspondant
    gagne, ce qui preserve le mecanisme des blocs conflictuels). Les elements
    non reconnus sont supprimes ; les separateurs autorises (-p) sont preserves
    en place pour structurer l'information ; les codes courts sont joints par
    le séparateur paramétré (-j, defaut '-').

Seules les dependances aux globales (objArguments, objTraceur) sont supprimees :
les parametres et le glossaire sont injectes par le constructeur.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Iterable, Optional

from .glossaire import Glossaire
from .nettoyeur import Nettoyeur
from .parameters import GanParameters, MODE_ABREGE, MODE_PERMISSIF

_JOURNAL = logging.getLogger("gan")


@dataclass
class LigneConversion:
    """Resultat de traitement d'une ligne du dictionnaire d'entree."""

    entree: str
    libelle_brut_sortie: str
    mots_non_traites: list = field(default_factory=list)

    @property
    def longueur_entree(self) -> int:
        return len(self.entree)

    @property
    def longueur_sortie(self) -> int:
        return len(self.libelle_brut_sortie)

    def libelle_tronque(self, seuil: int) -> str:
        """Libelle de synthese, tronque au seuil (<= 0 : pas de troncature)."""
        if seuil is None or seuil <= 0:
            return self.libelle_brut_sortie
        return self.libelle_brut_sortie[:seuil]

    def vers_dictionnaire(self, seuil: int) -> dict:
        return {
            "entree": self.entree,
            "longueur_entree": self.longueur_entree,
            "libelle_tronque": self.libelle_tronque(seuil),
            "longueur_sortie": self.longueur_sortie,
            "libelle_brut_sortie": self.libelle_brut_sortie,
            "mots_non_traites": list(self.mots_non_traites),
        }


@dataclass
class ResultatConversion:
    """Resultat complet d'un traitement (toutes lignes, tous modes)."""

    lignes: list
    mode: str
    seuil_doublons: int = 32
    separateur_abrev: str = "-"

    @property
    def nombre_lignes(self) -> int:
        return len(self.lignes)


class Convertisseur:
    """Applique un glossaire GAN a des lignes de texte en langage naturel."""

    def __init__(self, glossaire: Glossaire, params: GanParameters, nettoyeur: Nettoyeur):
        self.glossaire = glossaire
        self.params = params
        self.nettoyeur = nettoyeur

    # ------------------------------------------------------------------
    # Fabriques
    # ------------------------------------------------------------------
    @classmethod
    def depuis_fichiers(cls, params: GanParameters) -> "Convertisseur":
        """Construit le moteur a partir des parametres (glossaire + exceptions)."""
        from .exceptions import charger_exceptions, appliquer_aux_parametres

        glossaire = Glossaire.charger(params.chemin_gan)
        for alerte in glossaire.avertissements():
            _JOURNAL.warning("Glossaire : %s", alerte)
        if params.chemin_exceptions is not None and params.chemin_exceptions.exists():
            contenu = charger_exceptions(params.chemin_exceptions)
            params.nettoyeur.separateurs_autorises = params.separateurs_autorises
            appliquer_aux_parametres(params.nettoyeur, contenu)
        return cls(glossaire, params, Nettoyeur(params.nettoyeur))

    # ------------------------------------------------------------------
    # API publique
    # ------------------------------------------------------------------
    def convertir(self, lignes: Iterable[str]) -> ResultatConversion:
        resultats = [self.convertir_ligne(ligne) for ligne in lignes]
        return ResultatConversion(
            lignes=resultats,
            mode=self.params.mode,
            seuil_doublons=self.params.seuil_doublons,
            separateur_abrev=self.params.separateur_abrev,
        )

    def convertir_ligne(self, texte: str) -> LigneConversion:
        if self.params.mode_abrege:
            return self._convertir_mode_abrege(texte)
        return self._convertir_mode_permissif(texte)

    # ------------------------------------------------------------------
    # Mode permissif : substitutions en séquence (algorithme d'origine)
    # ------------------------------------------------------------------
    def _convertir_mode_permissif(self, texte: str) -> LigneConversion:
        travail = self.nettoyeur.preparer(texte)
        for entree in self.glossaire:
            travail = entree.regex.sub(entree.abreviation, travail)
        travail = self._supprimer_mots_grammaticaux(travail)
        travail = self.nettoyeur.finaliser(travail)
        mots_non_traites = self._detecter_mots_non_traites(texte)
        return LigneConversion(
            entree=texte,
            libelle_brut_sortie=travail,
            mots_non_traites=mots_non_traites,
        )

    def _supprimer_mots_grammaticaux(self, texte: str) -> str:
        """Retire du texte les articles / prepositions parametres (PDF p.10)."""
        morceaux = texte.split(" ")
        conserves = [m for m in morceaux if not self.nettoyeur.est_mot_grammatical(m)]
        return " ".join(conserves)

    def _detecter_mots_non_traites(self, texte: str) -> list:
        """Mots de l'entree aucunement transformes par le glossaire, hors mots
        grammaticaux : alimente l'onglet Synthese (moyen d'iterer sur le GAN).

        Un mot est considere comme traite s'il est recouvert par une portion
        reconnue du texte (y compris au sein d'une expression composite :
        "Taxe", "valeur", "ajoutee" sont couverts par "Taxe sur la valeur
        ajoutee").
        """
        prepare = self.nettoyeur.preparer(texte)
        portions_reconnues: list = []
        for entree in self.glossaire:
            for match in entree.regex.finditer(prepare):
                portion = match.group(0).lower()
                if portion:
                    portions_reconnues.append(portion)

        non_traites: list = []
        for mot in texte.split():
            propre = mot.strip(".,;:!?()[]{}<>'\"")
            if not propre:
                continue
            cible = self.nettoyeur.preparer(propre).lower()
            if self.nettoyeur.est_mot_grammatical(cible):
                continue
            if any(cible in portion for portion in portions_reconnues):
                continue
            if propre not in non_traites:
                non_traites.append(propre)
        return non_traites

    # ------------------------------------------------------------------
    # Mode abrégé (non-permissif) : parcours unique, élimination du non-reconnu
    # ------------------------------------------------------------------
    # Marqueurs internes de balisage des expressions composites deja resolvablees.
    MARQUEUR_DEBUT = "\x01"
    MARQUEUR_FIN = "\x02"

    def _convertir_mode_abrege(self, texte: str) -> LigneConversion:
        params = self.params
        separateurs_autorises = set(params.separateurs_autorises)
        travail = self.nettoyeur.preparer(texte)
        travail = self._resoudre_expressions_composites(travail)

        morceaux: list = []          # ('code', x) | ('sep', car)
        espace_en_attente = False   # un espace rencontre -> separateur_abrev devant le prochain code
        supprimer_espace = False    # un separateur autorise vient d'etre emis
        non_traites: list = []
        mot_courant: list = []

        def traiter_mot(mot: str) -> None:
            nonlocal espace_en_attente
            nonlocal supprimer_espace
            non_traites_locale: list = []
            codes = self._extraire_codes(mot, non_traites_locale)
            for fragment in non_traites_locale:
                if fragment not in non_traites:
                    non_traites.append(fragment)
            if not codes:
                # Mot integralement non reconnu : il ne produit aucun code.
                # S'il n'etait pas grammatical, on l'ajoute aux non-traites.
                if mot.strip() and not self.nettoyeur.est_mot_grammatical(mot):
                    if mot not in non_traites:
                        non_traites.append(mot)
                return
            for code in codes:
                if not code:
                    continue
                if morceaux and espace_en_attente and not supprimer_espace:
                    morceaux.append(("code", params.separateur_abrev))
                morceaux.append(("code", code))
                espace_en_attente = False
                supprimer_espace = False

        def finaliser_mot() -> None:
            if mot_courant:
                mot = "".join(mot_courant)
                mot_courant.clear()
                traiter_mot(mot)

        index = 0
        while index < len(travail):
            caractere = travail[index]
            if caractere == self.MARQUEUR_DEBUT:
                finaliser_mot()
                fin = travail.find(self.MARQUEUR_FIN, index)
                code = travail[index + 1:fin] if fin != -1 else ""
                if code:
                    if morceaux and espace_en_attente and not supprimer_espace:
                        morceaux.append(("code", params.separateur_abrev))
                    morceaux.append(("code", code))
                espace_en_attente = False
                supprimer_espace = False
                index = (fin + 1) if fin != -1 else index + 1
                continue
            if caractere.isspace():
                finaliser_mot()
                if morceaux:
                    espace_en_attente = True
            elif caractere in separateurs_autorises:
                finaliser_mot()
                # Le separateur structurel remplace l'eventuel espace d'attente.
                if morceaux:
                    morceaux.append(("sep", caractere))
                espace_en_attente = False
                supprimer_espace = True
            else:
                mot_courant.append(caractere)
            index += 1
        finaliser_mot()

        libelle = self._joindre_morceaux(morceaux)
        return LigneConversion(
            entree=texte,
            libelle_brut_sortie=libelle,
            mots_non_traites=non_traites,
        )

    def _resoudre_expressions_composites(self, texte: str) -> str:
        """Applique en premier, sur le texte complet, les expressions du
        glossaire contenant des espaces (expressions composites, ex.
        'Taxe sur la valeur ajoutee'). Chaque correspondance est balisee par
        des marqueurs internes, puis resolue comme un code court par le
        parcours principal. L'ordre de declaration du glossaire est preserve."""
        debut, fin = self.MARQUEUR_DEBUT, self.MARQUEUR_FIN
        for entree in self.glossaire:
            if not re.search(r"\\s", entree.motif):
                continue
            remplacement = f"{debut}{entree.abreviation}{fin}"
            texte = entree.regex.sub(remplacement, texte)
        return texte

    def _extraire_codes(self, mot: str, non_traites: list) -> list:
        """Extrait successivement les codes court d'un mot, dans l'ordre du
        glossaire ; les portions non reconnues sont remontees (et supprimees)."""
        if self.nettoyeur.est_mot_vide(mot):
            return []
        codes: list = []
        reste = mot
        garde = 0
        while reste and garde < 100:
            garde += 1
            match_trouve = None
            entree_trouvee = None
            for entree in self.glossaire:
                resultat = entree.regex.search(reste)
                if resultat is not None:
                    match_trouve = resultat
                    entree_trouvee = entree
                    break
            if match_trouve is None:
                fragment = reste.strip()
                if fragment:
                    non_traites.append(fragment)
                break
            if match_trouve.start() > 0:
                prefixe = reste[: match_trouve.start()].strip()
                if prefixe:
                    non_traites.append(prefixe)
            codes.append(entree_trouvee.abreviation)
            reste = reste[match_trouve.end():]
        return [c for c in codes if c]

    def _joindre_morceaux(self, morceaux: list) -> str:
        concatenate = "".join(valeur for _, valeur in morceaux)
        # Nettoyage : separateurs d'abréviation en double, en tête ou en queue.
        separateur = re.escape(self.params.separateur_abrev)
        if separateur:
            concatenate = re.sub(f"(?:{separateur}){{2,}}", self.params.separateur_abrev, concatenate)
            concatenate = concatenate.strip(self.params.separateur_abrev)
        # Separateurs structurels en tête / queue.
        separateurs_autorises = self.params.separateurs_autorises
        if separateurs_autorises:
            concatenate = concatenate.strip("".join(separateurs_autorises))
        return concatenate
