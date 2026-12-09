# -*- coding: utf-8 -*-
"""Tests du mode permissif : raccourcissement sans toucher au reste du texte."""
import pytest

from gan.api import GanService
from gan.convertisseur import Convertisseur


@pytest.fixture
def convertisseur(params_permissif) -> Convertisseur:
    return Convertisseur.depuis_fichiers(params_permissif)


def test_exemple_documente_pdf(convertisseur):
    # Exemple PDF p.10 (adapte au mini-glossaire de test).
    ligne = convertisseur.convertir_ligne(
        "Activites des menages en tant que services pour usage"
    )
    # "en tant que" et "pour" : articles/prepositions non couverts par le
    # mini-glossaire de test -> "en" et "pour" sont grammaticaux ;
    # "tant" et "que" ne le sont pas dans EXCEPTIONS_MINI.
    assert "Actv." in ligne.libelle_brut_sortie
    assert "Mng." in ligne.libelle_brut_sortie
    assert "Srv." in ligne.libelle_brut_sortie
    assert "Usg." in ligne.libelle_brut_sortie


def test_expression_composite_permissive(params_permissif):
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Taxe sur la valeur ajoutee")
    assert ligne.libelle_brut_sortie == "T.V.A."


def test_composite_chiffre_affaires_protegee(params_permissif):
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie == "C.A."


def test_abreviation_monosyllabique_non_supprimee(params_permissif):
    # "Ch. A." : le jeton "A." ne doit pas etre supprime comme l'article "a".
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie.endswith("A.")


def test_mots_non_reconnus_conserves(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert "XYZ" in ligne.libelle_brut_sortie
    assert "Actv." in ligne.libelle_brut_sortie
    assert "Mng." in ligne.libelle_brut_sortie


def test_mots_non_traites_signales(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert "XYZ" in ligne.mots_non_traites


def test_espaces_multiples_reduits(convertisseur):
    ligne = convertisseur.convertir_ligne("Activites    des    menages")
    assert "  " not in ligne.libelle_brut_sortie
    assert ligne.libelle_brut_sortie == "Actv. Mng."


def test_conjugaisons_via_groupe_optionnel(convertisseur):
    for mot in ["personne", "personnes", "personnel", "personnels",
                "personnelle", "personnelles"]:
        ligne = convertisseur.convertir_ligne(mot)
        assert ligne.libelle_brut_sortie == "Pers.", f"echec sur {mot!r}"


def test_conflit_eau_bureau_resolu_par_bloc_conflictuel(convertisseur):
    # "Bureautique" et "Bureaux" sont declares avant "Eaux?" dans le GAN.
    assert convertisseur.convertir_ligne("Bureaux").libelle_brut_sortie == "Bur."
    assert convertisseur.convertir_ligne("Bureautique").libelle_brut_sortie == "Bur."
    assert convertisseur.convertir_ligne("Eaux").libelle_brut_sortie == "Eaux."


def test_accents_normalises_avant_substitution(convertisseur):
    ligne = convertisseur.convertir_ligne("Activit\u00e9s")
    assert ligne.libelle_brut_sortie == "Actv."


def test_troncature_au_seuil(params_permissif):
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Activites des menages services usage")
    tronque = ligne.libelle_tronque(5)
    assert len(tronque) == 5
    assert ligne.libelle_tronque(0) == ligne.libelle_brut_sortie


def test_conversion_de_liste(convertisseur):
    resultat = convertisseur.convertir(["Activites", "Menages"])
    assert resultat.nombre_lignes == 2
    assert resultat.mode == "permissif"
    assert all(l.libelle_brut_sortie for l in resultat.lignes)
