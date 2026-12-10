# -*- coding: utf-8 -*-
"""Glossaire d'Abréviations Normalisées (GAN) — solution optimisée et paramétrable.

Le paquet ``gan`` convertit des lignes de texte en langage naturel (nomenclatures,
libellés métiers…) en libellés abrégés (mode **permissif**, défaut) ou en codes
cours identifiants (mode **abrégé** / non-permissif, option CLI ``-a``).

API publique (façade recommandée) :

    from gan import GanService, GanParameters, Glossaire, Convertisseur

    service = GanService.depuis_configuration(repertoire_base=".")
    resultat = service.convertir_textes(["Activites administratives"])

Utilisation en ligne de commande :

    python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese.xlsx

La configuration est stratifiée (défauts < JSON < CLI < API) et validée ; la
solution ne lit aucune variable d'environnement. Documentation détaillée dans
``guides/`` (UTILISATION, CONFIGURATION, CONCEPTION, MAINTENANCE, TESTS).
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

#: Version du paquet (symétrique de ``gan.cli.VERSION`` et de l'API REST).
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
