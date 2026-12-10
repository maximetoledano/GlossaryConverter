"""Tests du mode abrégé (non-permissif) : génération d'identifiants.

Vérifie notamment : élimination du non-reconnu, séparateurs autorisés (-p),
séparateur de jointure (-j), expressions composites, conflits d'ordre de
déclaration et reproduction de l'exemple documenté du PDF p.11 avec le
vrai glossaire du projet (config/glossaire.npgan).
"""
import pytest

from gan.api import GanService
from gan.convertisseur import Convertisseur
from gan.parameters import GanParameters


@pytest.fixture
def convertisseur(params_abrege) -> Convertisseur:
    """Fixture : moteur construit sur les paramètres du mode abrégé (conftest)."""
    return Convertisseur.depuis_fichiers(params_abrege)


def test_codes_joints_par_le_separateur_defaut(convertisseur):
    """Mode abrégé : les codes courts sont joints par le séparateur '-' par défaut."""
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_elements_non_reconnus_supprimes(convertisseur):
    """Mode abrégé : les éléments non reconnus sont éliminés du libellé et remontés en mots non-traités."""
    ligne = convertisseur.convertir_ligne("XYZ inconnu activites")
    assert ligne.libelle_brut_sortie == "ACTV"
    assert "XYZ" in ligne.mots_non_traites
    assert "inconnu" in ligne.mots_non_traites


def test_non_reconnu_entre_deux_mots_reconnus(convertisseur):
    """Un élément non reconnu intercalé entre deux termes reconnus ne décale pas la jointure des codes."""
    ligne = convertisseur.convertir_ligne("Activites XYZ menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"
    assert "XYZ" in ligne.mots_non_traites


def test_separateur_structurel_conserve_en_place(convertisseur):
    """Les séparateurs autorisés (-p "/.") sont préservés en place dans le libellé."""
    # separateurs_autorises = "/." dans params_abrege.
    ligne = convertisseur.convertir_ligne("Activites . Menages")
    assert ligne.libelle_brut_sortie == "ACTV.MNG"


def test_separateur_structurel_slash(convertisseur):
    """Le caractère '/' déclaré dans -p est conservé comme séparateur structurel."""
    ligne = convertisseur.convertir_ligne("Activites / Menages")
    assert ligne.libelle_brut_sortie == "ACTV/MNG"


def test_separateur_de_jointure_personnalise(params_abrege):
    """L'option -j personnalise la jointure des codes (ici '_')."""
    params = params_abrege.copie(separateur_abrev="_")
    convertisseur = Convertisseur.depuis_fichiers(params)
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV_MNG"


def test_separateur_jointure_point(params_abrege):
    """Un séparateur de jointure ne peut pas figurer dans -p (validation) ; restriction de -p testée."""
    # Le separateur de jointure ne peut pas figurer dans -p (validation) :
    # on restreint les separateurs structurels a "/".
    params = params_abrege.copie(separateurs_autorises="/", separateur_abrev=".")
    convertisseur = Convertisseur.depuis_fichiers(params)
    ligne = convertisseur.convertir_ligne("Activites des menages")
    assert ligne.libelle_brut_sortie == "ACTV.MNG"


def test_expression_composite_multi_mots(params_abrege):
    """Mode abrégé : l'expression composite multi-mots « Taxes sur la valeur ajoutée » devient TVA."""
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Taxes sur la valeur ajoutee")
    assert ligne.libelle_brut_sortie == "TVA"


def test_composite_suivie_de_mot_simple(params_abrege):
    """Une expression composite suivie d'un mot simple produit TVA-MNG."""
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Taxes sur la valeur ajoutee des menages")
    assert ligne.libelle_brut_sortie == "TVA-MNG"


def test_composite_chiffre_affaires(params_abrege):
    """Mode abrégé : « Chiffre d'affaires » -> CA."""
    convertisseur = Convertisseur.depuis_fichiers(params_abrege)
    ligne = convertisseur.convertir_ligne("Chiffre d'affaires")
    assert ligne.libelle_brut_sortie == "CA"


def test_conflit_eau_bureau_en_mode_abrege(convertisseur):
    """Le conflit Eaux/Bureaux est arbitré par l'ordre de déclaration (bloc conflictuel)."""
    assert convertisseur.convertir_ligne("Bureaux").libelle_brut_sortie == "BUR"
    assert convertisseur.convertir_ligne("Eaux").libelle_brut_sortie == "EAU"


def test_conjugaisons_groupe_optionnel(convertisseur):
    """Le groupe optionnel (l(le)?)? couvre personnel/personnes."""
    assert convertisseur.convertir_ligne("personnel").libelle_brut_sortie == "PRS"
    assert convertisseur.convertir_ligne("Personnes").libelle_brut_sortie == "PRS"


def test_mots_grammaticaux_ignores(convertisseur):
    """Les articles/prépositions paramétrés sont ignorés dans les deux modes."""
    ligne = convertisseur.convertir_ligne("Activites pour les menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_aucun_element_non_reconu_ne_subsiste(convertisseur):
    """Propriété documentée : aucun élément non reconnu ne subsiste en sortie abrégée."""
    ligne = convertisseur.convertir_ligne("Activites (speciales) [2024] menages")
    assert ligne.libelle_brut_sortie == "ACTV-MNG"


def test_resultat_mode_et_seuil(params_abrege):
    """Le résultat porte le mode 'abrege' et le séparateur de jointure actif."""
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
