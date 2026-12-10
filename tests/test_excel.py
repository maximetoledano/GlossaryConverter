"""Tests de la génération du classeur Excel de synthèse (3 onglets).

Vérifie : présence et en-têtes des onglets « Synthese », « Doublons » et
« Mots candidats », contenu tronqué au seuil (-s), création automatique du
répertoire de sortie et pipeline complet entrée fichier → Excel.
"""
import pytest

openpyxl = pytest.importorskip("openpyxl")
from openpyxl import load_workbook  # noqa: E402

from gan.api import GanService  # noqa: E402
from gan.excel_export import (  # noqa: E402
    ENTETES_DOUBLONS,
    ENTETES_MOTS_CANDIDATS,
    ENTETES_SYNTHESE,
    ExporteurExcel,
)


@pytest.fixture
def service(params_permissif):
    """Fixture : façade GanService sur les paramètres permissifs (conftest)."""
    return GanService(params_permissif)


def test_generation_fichier(service, tmp_path):
    """Le classeur est créé sur disque et non vide."""
    resultat = service.convertir_textes(["Activites", "Taxe sur la valeur ajoutee"])
    chemin = tmp_path / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    assert chemin.exists()
    assert chemin.stat().st_size > 0


def test_trois_onglets_et_entetes(service, tmp_path):
    """Le classeur contient les 3 onglets attendus, avec en-têtes contractuels."""
    resultat = service.convertir_textes(["Activites"])
    chemin = tmp_path / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    classeur = load_workbook(chemin)
    assert classeur.sheetnames == ["Synthese", "Doublons", "Mots candidats"]
    synthese = classeur["Synthese"]
    assert [c.value for c in synthese[1]] == ENTETES_SYNTHESE
    doublons = classeur["Doublons"]
    assert [c.value for c in doublons[1]] == ENTETES_DOUBLONS
    candidats = classeur["Mots candidats"]
    assert [c.value for c in candidats[1]] == ENTETES_MOTS_CANDIDATS


def test_contenu_onglet_synthese(service, tmp_path):
    """L'onglet Synthese expose : texte d'origine, longueurs, libellé tronqué au seuil, mots non-traités."""
    resultat = service.convertir_textes(["Activites XYZ"])
    chemin = tmp_path / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    classeur = load_workbook(chemin)
    ligne = list(classeur["Synthese"].iter_rows(min_row=2, values_only=True))[0]
    assert ligne[0] == "Activites XYZ"
    assert ligne[1] == len("Activites XYZ")
    assert ligne[2] == ligne[4][:32]  # libelle tronque au seuil
    assert "XYZ" in ligne[5]          # mots non traites


def test_onglet_doublons_rempli(service, tmp_path):
    """L'onglet Doublons regroupe les libellés identiques avec leur nombre."""
    resultat = service.convertir_textes(["Activites", "activites", "Menages"])
    chemin = tmp_path / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    classeur = load_workbook(chemin)
    lignes = list(classeur["Doublons"].iter_rows(min_row=2, values_only=True))
    assert len(lignes) == 1
    assert lignes[0][0] == "Actv."
    assert lignes[0][2] == 2


def test_onglet_mots_candidats_trie_et_convergent(service, tmp_path):
    """L'onglet Mots candidats est trié et converge par code court."""
    resultat = service.convertir_textes(["Activites"])
    chemin = tmp_path / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    classeur = load_workbook(chemin)
    donnees = list(classeur["Mots candidats"].iter_rows(min_row=2, values_only=True))
    codes = [ligne[0] for ligne in donnees]
    assert codes == sorted(codes, key=str.lower)
    par_code = {ligne[0]: ligne[1] for ligne in donnees}
    assert "Actv." in par_code
    assert "Activites" in par_code["Actv."]


def test_repertoire_cree_automatiquement(service, tmp_path):
    """Le répertoire de sortie est créé automatiquement."""
    resultat = service.convertir_textes(["Activites"])
    chemin = tmp_path / "sous" / "repertoire" / "synthese.xlsx"
    ExporteurExcel(glossaire=service.glossaire).generer(resultat, chemin)
    assert chemin.exists()


def test_convertir_fichier_genere_excel(params_permissif, tmp_path):
    """Le pipeline complet (entrée fichier -> Excel) produit le classeur attendu."""
    params_permissif.fichier_entree = "entree.txt"
    params_permissif.fichier_sortie = "synthese.xlsx"
    entree = params_permissif.base() / "entree.txt"
    entree.write_text("Activites\nTaxe sur la valeur ajoutee\n", encoding="utf-8")
    service = GanService(params_permissif)
    resultat = service.convertir_fichier()
    assert resultat.nombre_lignes == 2
    assert params_permissif.chemin_sortie.exists()
