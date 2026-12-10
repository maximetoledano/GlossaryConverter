# -*- coding: utf-8 -*-
"""Tests du mode abrégé (non-permissif) : generation d'identifiants.

Verifie especially : elimination du non-reconu, separateurs autorises (-p),
separateur de jointure (-j), expressions composites et conflits.
"""
import pytest

from gan.api import GanService
from gan.convertisseur import Convertisseur
from gan.parameters import GanParameters


@pytest.fixture
def convertisseur(params_abrege) -> Convertisseur:
    return Convertisseur.depuis_fichiers(params_abrege)


def test_codes_joints_par_le_separateur_defaut(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_elements_non_reconnus_supprimes(convertisseur):
    ligne = convertisseur.convertir_ligne("XYZ inconnu activites")
    assert ligne.libelle_brut_sortie == "ACTV"
    assert "XYZ" in ligne.mots_non_traites
    assert "inconnu" in ligne.mots_non_traites


def test_non_reconnu_entre_deux_mots_reconnus(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"
    assert "XYZ" in ligne.mots_non_traites


def test_separateur_structurel_conserve_en_place(convertisseur):
    # separateurs_autorises = "/." dans params_abrege.
    ligne = convertisseur.convertir_ligne("Activites . Menages")
    assert ligne.libelle_brut_sortie == "ACTV.MNG"


def test_separateur_structurel_slash(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites / Menages")
    assert ligne.libelle_brut_sortie == "ACTV/MNG"


def test_separateur_de_jointure_personnalise(params_abrege):
    params = params_abrege.copie(separateur_abrev="_")
    convertisseur = Convertisseur.depuis_fichiers(params)
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV_MNG"


def test_separateur_jointure_point(params_abrege):
    # Le separateur de jointure ne peut pas figurer dans -p (validation) :
    # on restreint les separateurs structurels a "/".
    params = params_abrege.copie(separateurs_autorises="/", separateur_abrev=".")
    convertisseur = Convertisseur.depuis_fichiers(params)
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV.MNG"


def test_expression_composite_multi_mots(params_abrege):
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Taxes sur la valeur ajoutee")
    assert ligne.libelle_brut_sortie == "TVA"


def test_composite_suivie_de_mot_simple(params_abrege):
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Taxes sur la valeur ajoutee des menages")
    assert ligne.libelle_brut_sortie == "TVA-MNG"


def test_composite_chiffre_affaires(params_abrege):
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie == "CA"


def test_conflit_eau_bureau_en_mode_abrege(convertisseur):
    assert convertisseur.convertir_ligne("Bureaux").libelle_brut_sortie == "BUR"
    assert convertisseur.convertir_ligne("Eaux").libelle_brut_sortie == "EAU"


def test_conjugaisons_groupe_optionnel(convertisseur):
    assert convertisseur.convertir_ligne("personnel").libelle_brut_sortie == "PRS"
    assert convertisseur.convertir_ligne("Personnes").libelle_brut_sortie == "PRS"


def test_mots_grammaticaux_ignores(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites pour les menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_aucun_element_non_reconu_ne_subsiste(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites (speciales) [2024] menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_resultat_mode_et_seuil(params_abrege):
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    resultat = convertisseur.convertir(["Activites"])
    assert resultat.mode == "abrege"
    assert resultat.separateur_abrev == "-"


def test_exemple_documente_pdf_p11():
    """Reproduction de l'exemple entier du PDF p.11 avec les vrais fichiers GAN
    du projet (config/glossaire.npgan)."""
    from pathlib import Path
    racine = Path(__file__).resolve().parents[1]
    gan_racine = racine / "config" / "glossaire.npgan"
    if not gan_racine.exists():
        pytest.skip("config/glossaire.npgan absent")
    params = GanParameters(
        fichier_gan=str(gan_racine),
        fichier_exceptions=str(racine / "config" / "exceptions.txt"),
        mode_abrege=True,
        separateurs_autorises="/.",
        seuil_doublons=0,
        repertoire_base=str(racine),
    )
    service = GanService(params)
    res = service.convertir_textes([
        "Activites administratives et autres activites de soutien aux entreprises",
        "Activites administratives . Autres activites . Soutien aux entreprises",
    ])
    assert res.lignes[0].libelle_brut_sortie == "ACTV-ADM-OTR-ACTV-STN-STE"
    assert res.lignes[1].libelle_brut_sortie == "ACTV-ADM.OTR-ACTV.STN-STE"
