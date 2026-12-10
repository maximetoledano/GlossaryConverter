# -*- coding: utf-8 -*-
"""Fixtures pytest partagées : mini-glossaires GAN et paramètres de test.

Ce module fournit à toute la suite les mêmes briques de test :

- deux mini-glossaires écrits dans ``tmp_path`` (un permissif, un non-
  permissif), respectant la structuration documentée (ordre alphabétique
  inversé, expressions composites d'abord, blocs conflictuels) ;
- un fichier ``exceptions.txt`` vide (les valeurs par défaut du code
  s'appliquent alors) ;
- deux jeux de paramètres validés : ``params_permissif`` (seuil 32) et
  ``params_abrege`` (seuil 0, séparateurs structurels "/.").

La résolution des imports s'effectue via ``sys.path`` (racine du projet /
``src``), de sorte que la suite fonctionne sans installation préalable.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

RACINE_PROJET = Path(__file__).resolve().parents[1]
if str(RACINE_PROJET / "src") not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET / "src"))

from gan.parameters import GanParameters  # noqa: E402

GAN_PERMISSIF_MINI = r"""# Mini GAN permissif pour tests
Usage=Usg.
Taxes?\s*(Sur\s*(La)?)?\s*Valeur\s*Ajoutee=TVA
Personnes?\s*Physiques?=Pers.Phys.
Personnes?\s*Morales?=Pers.Mora.
Societes?=Ste.
Services?=Srv.
Personne(l(le)?)?s?=Pers.
Menages?=Mng.
Chiffres?\s*D?\s*Affaires?=CA
Bureautique=Bur.
Bureaux?=Bur.
Activites?=Actv.

Eaux?=Eau
"""

GAN_ABREGE_MINI = r"""# Mini GAN non-permissif pour tests
Usage=USG
Taxes?\s*(Sur\s*(La)?)?\s*Valeur\s*Ajoutee=TVA
Personnes?\s*Physiques?=PP
Personnes?\s*Morales?=PM
Societes?=STE
Services?=SRV
Personne(l(le)?)?s?=PRS
Menages?=MNG
Chiffres?\s*D?\s*Affaires?=CA
Bureautique=BUR
Bureaux?=BUR
Activites?=ACTV

Eaux?=EAU
"""

EXCEPTIONS_MINI = ""


@pytest.fixture
def chemin_gan_permissif(tmp_path) -> Path:
    """Fixture : écrit un mini-glossaire permissif (pgan) dans tmp_path et renvoie son chemin."""
    chemin = tmp_path / "mini.pgan"
    chemin.write_text(GAN_PERMISSIF_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def chemin_gan_abrege(tmp_path) -> Path:
    """Fixture : écrit un mini-glossaire non-permissif (npgan) dans tmp_path et renvoie son chemin."""
    chemin = tmp_path / "mini.npgan"
    chemin.write_text(GAN_ABREGE_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def chemin_exceptions(tmp_path) -> Path:
    """Fixture : écrit un fichier exceptions.txt vide (valeurs par défaut du code) et renvoie son chemin."""
    chemin = tmp_path / "exceptions.txt"
    chemin.write_text(EXCEPTIONS_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def params_permissif(chemin_gan_permissif, chemin_exceptions) -> GanParameters:
    """Fixture : paramètres en mode permissif (mini-glossaire, seuil 32, séparateur de jointure '-')."""
    params = GanParameters(
        fichier_gan=str(chemin_gan_permissif),
        fichier_exceptions=str(chemin_exceptions),
        fichier_entree="entree.txt",
        fichier_sortie="sortie.xlsx",
        seuil_doublons=32,
        mode_abrege=False,
        separateurs_autorises="",
        separateur_abrev="-",
        repertoire_base=str(chemin_gan_permissif.parent),
    )
    params.valider()
    return params


@pytest.fixture
def params_abrege(chemin_gan_abrege, chemin_exceptions) -> GanParameters:
    """Fixture : paramètres en mode abrégé (mini-npgan, seuil 0 = comparaison intégrale, séparateurs structurels '/.')."""
    params = GanParameters(
        fichier_gan=str(chemin_gan_abrege),
        fichier_exceptions=str(chemin_exceptions),
        fichier_entree="entree.txt",
        fichier_sortie="sortie.xlsx",
        seuil_doublons=0,
        mode_abrege=True,
        separateurs_autorises="/.",
        separateur_abrev="-",
        repertoire_base=str(chemin_gan_abrege.parent),
    )
    params.valider()
    return params
