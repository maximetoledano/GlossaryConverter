# -*- coding: utf-8 -*-
"""Glossaire d'Abreviations Normalisees (GAN) - solution optimisee et paramétrable.

API publique :

    from gan import GanService, GanParameters, Glossaire, Convertisseur

    service = GanService.depuis_configuration(repertoire_base=".")
    resultat = service.convertir_textes(["Activites administratives"])

Utilisation en ligne de commande :

    python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese.xlsx
"""
from .api import ErreurConfiguration, GanService, convertir_textes
from .convertisseur import Convertisseur, LigneConversion, ResultatConversion
from .doublons import Doublon, detecter_doublons
from .exceptions import ErreurExceptions, charger_exceptions
from .glossaire import EntreeGlossaire, ErreurGlossaire, Glossaire
from .mots_candidats import analyser_pattern
from .nettoyeur import Nettoyeur
from .parameters import (
    ARTICLES_PREPOSITIONS_DEFAUT,
    MODES_VALIDES,
    GanParameters,
    NettoyeurParameters,
)

__version__ = "2.0.0"

__all__ = [
    "ARTICLES_PREPOSITIONS_DEFAUT",
    "Convertisseur",
    "Doublon",
    "EntreeGlossaire",
    "ErreurConfiguration",
    "ErreurExceptions",
    "ErreurGlossaire",
    "GanParameters",
    "GanService",
    "Glossaire",
    "LigneConversion",
    "MODES_VALIDES",
    "Nettoyeur",
    "NettoyeurParameters",
    "ResultatConversion",
    "analyser_pattern",
    "charger_exceptions",
    "convertir_textes",
    "detecter_doublons",
    "__version__",
]
