# -*- coding: utf-8 -*-
"""API programme (façade) de la solution GAN.

Point d'entree unique pour consommer la solution hors ligne de commande :

    from gan import GanService, GanParameters

    service = GanService.depuis_configuration(repertoire_base=".")
    resultat = service.convertir_textes(["Activites administratives"])
    for ligne in resultat.lignes:
        print(ligne.libelle_brut_sortie)

L'API respecte la meme stratification de configuration que la CLI :
defauts < config/gan.json < arguments explicites.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

from .convertisseur import Convertisseur, LigneConversion, ResultatConversion
from .glossaire import Glossaire
from .logging_setup import configurer_journalisation
from .parameters import GanParameters


class ErreurConfiguration(Exception):
    """Erreur de configuration ou de paramétrage de la solution GAN."""


class GanService:
    """Façade orientée usage : conversion, configuration, diagnostics."""

    def __init__(self, params: GanParameters):
        self.params = params
        self._journal = configurer_journalisation(
            debug=params.debug,
            fichier_log=params.fichier_log,
            repertoire_log=params.base(),
        )
        self._convertisseur: Optional[Convertisseur] = None
        self._glossaire: Optional[Glossaire] = None

    # ------------------------------------------------------------------
    # Fabriques
    # ------------------------------------------------------------------
    @classmethod
    def depuis_configuration(
        cls,
        repertoire_base: str = ".",
        fichier_config_json: Optional[str] = "config/gan.json",
        **ecrasements,
    ) -> "GanService":
        """Construit le service avec la stratification de configuration.

        Les mots-cles ecrasements correspondent aux champs de GanParameters
        (ex. mode_abrege=True, fichier_gan="config/glossaire.npgan", seuil_doublons=250).
        """
        try:
            params = GanParameters.charger(
                repertoire_base=repertoire_base,
                fichier_config_json=fichier_config_json,
                ecrasements=ecrasements or None,
            )
        except (ValueError, OSError) as exc:
            raise ErreurConfiguration(str(exc)) from exc
        return cls(params)

    # ------------------------------------------------------------------
    # Configuration (API de paramétrage)
    # ------------------------------------------------------------------
    @property
    def config(self) -> dict:
        """Renvoie la configuration courante, serialisee (JSON-compatible)."""
        return self.params.vers_dictionnaire()

    def mettre_a_jour_config(self, **nouveaux) -> dict:
        """Ecrasement ponctuel de parametres, suivi d'une revalidation.

        Exemple: service.mettre_a_jour_config(mode_abrege=True,
                                              separateurs_autorises="/.")
        """
        try:
            self.params = self.params.copie(**nouveaux)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ErreurConfiguration(str(exc)) from exc
        self._convertisseur = None  # force la reconstruction
        self._journal.info("Configuration mise a jour : %s", ", ".join(sorted(nouveaux)))
        return self.config

    def recharger(self) -> None:
        """Force le rechargement du glossaire et des exceptions."""
        self._convertisseur = None
        self._glossaire = None

    # ------------------------------------------------------------------
    # Conversion
    # ------------------------------------------------------------------
    @property
    def convertisseur(self) -> Convertisseur:
        if self._convertisseur is None:
            self._convertisseur = Convertisseur.depuis_fichiers(self.params)
            self._glossaire = self._convertisseur.glossaire
        return self._convertisseur

    @property
    def glossaire(self) -> Glossaire:
        _ = self.convertisseur  # declenche le chargement
        return self._glossaire

    def mots_candidats(self) -> dict:
        """Convergence code court -> mots candidats (onglet Excel 'Mots candidats')."""
        return self.glossaire.mots_candidats()

    def convertir_textes(self, lignes: Iterable[str]) -> ResultatConversion:
        """Convertit une liste de lignes en langage naturel."""
        lignes = list(lignes)
        self._journal.info(
            "Conversion de %d ligne(s) en mode %s", len(lignes), self.params.mode
        )
        return self.convertisseur.convertir(lignes)

    def convertir_fichier(self, entree: Optional[str] = None, sortie_excel: Optional[str] = None) -> ResultatConversion:
        """Convertit le fichier d'entree et genere le classeur Excel de synthese."""
        chemin_entree = self.params.chemin(entree) if entree else self.params.chemin_entree
        chemin_sortie = self.params.chemin(sortie_excel) if sortie_excel else self.params.chemin_sortie
        if not chemin_entree.exists():
            raise ErreurConfiguration(f"Fichier d'entree introuvable : {chemin_entree}")
        contenu = chemin_entree.read_text(encoding="utf-8-sig")
        lignes = ["".join(ligne.split()) for ligne in contenu.splitlines() if ligne.strip()]
        resultat = self.convertisseur.convertir(lignes)
        from .excel_export import ExporteurExcel
        exporteur = ExporteurExcel(glossaire=self.glossaire)
        exporteur.generer(resultat, chemin_sortie)
        self._journal.info("Excel de synthese genere : %s", chemin_sortie)
        return resultat

def convertir_textes(lignes: Iterable[str], **parametres) -> ResultatConversion:
    """Raccourci fonction : conversion immediate avec parametres ponctuels.

    Les erreurs de glossaire ou d'exceptions sont enveloppees dans une
    ErreurConfiguration pour presenter une API d'erreur unique.
    """
    from .exceptions import ErreurExceptions
    from .glossaire import ErreurGlossaire

    service = GanService.depuis_configuration(**parametres)
    try:
        return service.convertir_textes(lignes)
    except (ErreurGlossaire, ErreurExceptions) as exc:
        raise ErreurConfiguration(str(exc)) from exc
