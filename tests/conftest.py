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

GAN_PERMISSIF_MINI = """# Mini GAN permissif pour tests
Taxe sur la valeur ajoutee=Tva.
Chiffre d'affaires=Ch. A.
Personne morale=Pm.
Usage=Usg.
Societes?=Ste.
Services?=Srv.
Personne(l(le)?)?s?=Pers.
Menages?=Mng.
Bureautique=Bur.
Bureaux?=Bur.
Eaux?=Eaux.
Activites?=Actv.
"""

GAN_ABREGE_MINI = """# Mini GAN non-permissif pour tests
Taxe sur la valeur ajoutee=TVA
Chiffre d'affaires=CAF
Personne morale=PM
Usage=USG
Societes?=STE
Services?=SRV
Personne(l(le)?)?s?=PRF
Menages?=MNG
Bureautique=BUR
Bureaux?=BUR
Eaux?=EAUX
Activites?=ACTV
"""

EXCEPTIONS_MINI = """[articles_prepositions]
des, de, et, les, le, la, aux, au, a, en, pour, par, ou, du, d', l', qu'
"""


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
