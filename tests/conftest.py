# -*- coding: utf-8 -*-
"""Fixures pytest partagees : mini-glossaires GAN et parametres de test.

Les mini-glossaires respectent la structuration documentee (ordre alphabetique
inverse, expressions composites d'abord, blocs conflictuels).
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
    chemin = tmp_path / "mini.pgan"
    chemin.write_text(GAN_PERMISSIF_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def chemin_gan_abrege(tmp_path) -> Path:
    chemin = tmp_path / "mini.npgan"
    chemin.write_text(GAN_ABREGE_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def chemin_exceptions(tmp_path) -> Path:
    chemin = tmp_path / "exceptions.txt"
    chemin.write_text(EXCEPTIONS_MINI, encoding="utf-8")
    return chemin


@pytest.fixture
def params_permissif(chemin_gan_permissif, chemin_exceptions) -> GanParameters:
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
