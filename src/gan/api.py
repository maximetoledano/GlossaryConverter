# -*- coding: utf-8 -*-
"""API programme (façade) de la solution GAN.

Point d'entrée unique pour consommer la solution hors ligne de commande :

    from gan import GanService, GanParameters

    service = GanService.depuis_configuration(repertoire_base=".")
    resultat = service.convertir_textes(["Activites administratives"])
    for ligne in resultat.lignes:
        print(ligne.libelle_brut_sortie)

L'API respecte la même stratification de configuration que la CLI :
défauts < ``config/gan.json`` < arguments explicites.

La façade encapsule le chargement paresseux du glossaire et des exceptions,
la conversion (deux modes), l'export Excel et la mise à jour de la
configuration (revalidation systématique).
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

from .convertisseur import Convertisseur, LigneConversion, ResultatConversion
from .glossaire import Glossaire
from .logging_setup import configurer_journalisation
from .parameters import GanParameters


class ErreurConfiguration(Exception):
    """Erreur de configuration ou de paramétrage de la solution GAN.

    Enveloppe de première intention exposée aux appelants de l'API (erreurs
    de glossaire, d'exceptions, de validation ou de fichiers).
    """


class GanService:
    """Façade orientée usage : conversion, configuration, diagnostics.

    Attributes:
        params: paramètres courants (:class:`~gan.parameters.GanParameters`),
            remplacés à chaque mise à jour validée.
    """

    def __init__(self, params: GanParameters):
        """Construit le service et configure la journalisation.

        Args:
            params: paramètres déjà validés (cf.
                :meth:`GanParameters.valider`).
        """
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
        """Configuration courante, sérialisée (JSON-compatible), incluant la
        clé dérivée ``mode``."""
        return self.params.vers_dictionnaire()

    def mettre_a_jour_config(self, **nouveaux) -> dict:
        """Écrasement ponctuel de paramètres, suivi d'une revalidation.

        Le moteur est alors reconstruit au prochain accès (paresseux).

        Exemple: ``service.mettre_a_jour_config(mode_abrege=True,
        separateurs_autorises="/.")``

        Raises:
            ErreurConfiguration: paramètre inconnu ou validation échouée.
        """
        try:
            self.params = self.params.copie(**nouveaux)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ErreurConfiguration(str(exc)) from exc
        self._convertisseur = None  # force la reconstruction
        self._journal.info("Configuration mise a jour : %s", ", ".join(sorted(nouveaux)))
        return self.config

    def recharger(self) -> None:
        """Force le rechargement du glossaire et des exceptions au prochain
        accès (utile après un changement de fichier GAN à chaud)."""
        self._convertisseur = None
        self._glossaire = None

    # ------------------------------------------------------------------
    # Conversion
    # ------------------------------------------------------------------
    @property
    def convertisseur(self) -> Convertisseur:
        """Moteur de conversion, construit paresseusement à partir des
        paramètres courants (glossaire + exceptions)."""
        if self._convertisseur is None:
            self._convertisseur = Convertisseur.depuis_fichiers(self.params)
            self._glossaire = self._convertisseur.glossaire
        return self._convertisseur

    @property
    def glossaire(self) -> Glossaire:
        """Glossaire chargé et validé (déclenche le chargement paresseux)."""
        _ = self.convertisseur
        return self._glossaire

    def mots_candidats(self) -> dict:
        """Convergence code court -> mots candidats (onglet Excel « Mots
        candidats », endpoint REST ``/mots-candidats``)."""
        return self.glossaire.mots_candidats()

    def convertir_textes(self, lignes: Iterable[str]) -> ResultatConversion:
        """Convertit une liste de lignes en langage naturel (aucune entrée
        n'est lue sur disque ; la sortie Excel n'est pas produite)."""
        lignes = list(lignes)
        self._journal.info(
            "Conversion de %d ligne(s) en mode %s", len(lignes), self.params.mode
        )
        return self.convertisseur.convertir(lignes)

    def convertir_fichier(self, entree: Optional[str] = None, sortie_excel: Optional[str] = None) -> ResultatConversion:
        """Convertit le fichier d'entrée et génère le classeur Excel de synthèse.

        Args:
            entree: chemin du dictionnaire à traiter (défaut : ``-i`` / JSON).
            sortie_excel: chemin du classeur de sortie (défaut : ``-o`` / JSON).

        Raises:
            ErreurConfiguration: fichier d'entrée introuvable.
        """
        chemin_entree = self.params.chemin(entree) if entree else self.params.chemin_entree
        chemin_sortie = self.params.chemin(sortie_excel) if sortie_excel else self.params.chemin_sortie
        if not chemin_entree.exists():
            raise ErreurConfiguration(f"Fichier d'entree introuvable : {chemin_entree}")
        contenu = chemin_entree.read_text(encoding="utf-8-sig")
        lignes = [ligne for ligne in contenu.splitlines() if ligne.strip()]
        resultat = self.convertisseur.convertir(lignes)
        from .excel_export import ExporteurExcel
        exporteur = ExporteurExcel(glossaire=self.glossaire)
        exporteur.generer(resultat, chemin_sortie)
        self._journal.info("Excel de synthese genere : %s", chemin_sortie)
        return resultat

def convertir_textes(lignes: Iterable[str], **parametres) -> ResultatConversion:
    """Raccourci fonctionnel : conversion immédiate avec paramètres ponctuels.

    Les mots-clés sont ceux de :meth:`GanService.depuis_configuration`.
    Les erreurs de glossaire ou d'exceptions sont enveloppées dans une
    :class:`ErreurConfiguration` pour présenter une API d'erreur unique.
    """
    from .exceptions import ErreurExceptions
    from .glossaire import ErreurGlossaire

    service = GanService.depuis_configuration(**parametres)
    try:
        return service.convertir_textes(lignes)
    except (ErreurGlossaire, ErreurExceptions) as exc:
        raise ErreurConfiguration(str(exc)) from exc
