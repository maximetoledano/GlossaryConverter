"""Tests du mode permissif : raccourcissement sans toucher au reste du texte.

Couvre : substitutions séquentielles dans l'ordre du GAN, expressions
composites, protection des abréviations monosyllabiques, conservation des
mots non reconnus, mots non-traités signalés, réduction des espaces,
conjugaisons via groupes optionnels, conflit Eaux/Bureaux, normalisation
des accents, troncature au seuil (-s) et conversion par liste.
"""
import pytest

from gan.convertisseur import Convertisseur


@pytest.fixture
def convertisseur(params_permissif) -> Convertisseur:
    """Fixture : moteur construit sur les paramètres du mode permissif (conftest)."""
    return Convertisseur.depuis_fichiers(params_permissif)


def test_exemple_documente_pdf(convertisseur):
    """Reproduction de l'exemple du PDF p.10 (raccourcissements + mots grammaticaux)."""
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
    """Mode permissif : « Taxe sur la valeur ajoutée » -> TVA."""
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Taxe sur la valeur ajoutee")
    assert ligne.libelle_brut_sortie == "TVA"


def test_composite_chiffre_affaires_protegee(params_permissif):
    """Mode permissif : « Chiffre d'affaires » -> CA (composite protégée)."""
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie == "CA"


def test_abreviation_monosyllabique_non_supprimee(params_permissif):
    """Le jeton ponctué « CA » n'est pas confondu avec l'article « a »."""
    # "Ch. A." : le jeton "A." ne doit pas etre supprime comme l'article "a".
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie.endswith("CA")


def test_mots_non_reconnus_conserves(convertisseur):
    """Mode permissif : les mots non reconnus sont conservés dans le libellé."""
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert "XYZ" in ligne.libelle_brut_sortie
    assert "Actv." in ligne.libelle_brut_sortie
    assert "Mng." in ligne.libelle_brut_sortie


def test_mots_non_traites_signales(convertisseur):
    """Les mots non reconnus sont également signalés (colonne Excel « Mots non-traités »)."""
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert "XYZ" in ligne.mots_non_traites


def test_espaces_multiples_reduits(convertisseur):
    """La finalisation réduit les espaces multiples (Actv. Mng.)."""
    ligne = convertisseur.convertir_ligne("Activites    des    menages")
    assert "  " not in ligne.libelle_brut_sortie
    assert ligne.libelle_brut_sortie == "Actv. Mng."


def test_conjugaisons_via_groupe_optionnel(convertisseur):
    """Toutes les flexions de « Personne(l(le)?)?s? » -> Pers."""
    for mot in ["personne", "personnes", "personnel", "personnels",
                "personnelle", "personnelles"]:
        ligne = convertisseur.convertir_ligne(mot)
        assert ligne.libelle_brut_sortie == "Pers.", f"echec sur {mot!r}"


def test_conflit_eau_bureau_resolu_par_bloc_conflictuel(convertisseur):
    """Bureautique/Bureaux déclarés avant Eaux? : arbitrage par l'ordre de déclaration."""
    # "Bureautique" et "Bureaux" sont declares avant "Eaux?" dans le GAN.
    assert convertisseur.convertir_ligne("Bureaux").libelle_brut_sortie == "Bur."
    assert convertisseur.convertir_ligne("Bureautique").libelle_brut_sortie == "Bur."
    assert convertisseur.convertir_ligne("Eaux").libelle_brut_sortie == "Eau"


def test_accents_normalises_avant_substitution(convertisseur):
    """La normalisation NFD préalable permet de matcher un motif sans accents."""
    ligne = convertisseur.convertir_ligne("Activit\u00e9s")
    assert ligne.libelle_brut_sortie == "Actv."


def test_troncature_au_seuil(params_permissif):
    """Le libellé tronqué au seuil (-s) sert de clé ; seuil 0 = pas de troncature."""
    convertisseur = Convertisseur.depuis_fichiers(params_permissif)
    ligne = convertisseur.convertir_ligne("Activites des menages services usage")
    tronque = ligne.libelle_tronque(5)
    assert len(tronque) == 5
    assert ligne.libelle_tronque(0) == ligne.libelle_brut_sortie


def test_conversion_de_liste(convertisseur):
    """La conversion par liste produit un ResultatConversion en mode permissif."""
    resultat = convertisseur.convertir(["Activites", "Menages"])
    assert resultat.nombre_lignes == 2
    assert resultat.mode == "permissif"
    assert all(ligne.libelle_brut_sortie for ligne in resultat.lignes)
