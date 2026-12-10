"""Tests de la stratification et de la validation des paramètres.

Couvre : défauts sans JSON, chargement JSON, priorité des écrasements
explicites, rejet des clés inconnues, validations (seuil ≥ 0, séparateur de
jointure non vide et absent de -p, doublons dans -p), résolution des chemins,
noms de sortie par défaut selon le mode, copie avec écrasements et
aller-retour de sérialisation.
"""
import json
from pathlib import Path

import pytest

from gan.parameters import GanParameters, NettoyeurParameters


def test_defauts_sans_fichier_json():
    """Sans JSON, les valeurs par défaut du code s'appliquent (mode permissif, seuil 32)."""
    params = GanParameters.charger(repertoire_base=".", fichier_config_json=None)
    assert params.mode == "permissif"
    assert params.seuil_doublons == 32
    assert params.separateur_abrev == "-"


def test_chargement_json(tmp_path):
    """La couche JSON est lue (clés directes et bloc nettoyeur)."""
    chemin = tmp_path / "gan.json"
    chemin.write_text(json.dumps({
        "fichier_gan": "config/multi.pgan",
        "seuil_doublons": 250,
        "nettoyeur": {"normaliser_accents": False},
    }), encoding="utf-8")
    params = GanParameters.charger(repertoire_base=str(tmp_path), fichier_config_json=str(chemin))
    assert params.fichier_gan == "config/multi.pgan"
    assert params.seuil_doublons == 250
    assert params.nettoyeur.normaliser_accents is False


def test_ecrasements_prioritaires_sur_json(tmp_path):
    """Les écrasements explicites l'emportent sur la couche JSON."""
    chemin = tmp_path / "gan.json"
    chemin.write_text(json.dumps({"seuil_doublons": 250}), encoding="utf-8")
    params = GanParameters.charger(
        repertoire_base=str(tmp_path),
        fichier_config_json=str(chemin),
        ecrasements={"seuil_doublons": 40},
    )
    assert params.seuil_doublons == 40


def test_cle_inconnue_rejetee(tmp_path):
    """Toute clé JSON inconnue provoque une ValueError explicite."""
    chemin = tmp_path / "gan.json"
    chemin.write_text(json.dumps({"cle_magique": 1}), encoding="utf-8")
    with pytest.raises(ValueError):
        GanParameters.charger(repertoire_base=str(tmp_path), fichier_config_json=str(chemin))


def test_validation_seuil_negatif():
    """Un seuil de doublons négatif est rejeté par la validation."""
    params = GanParameters(seuil_doublons=-1)
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateur_vide():
    """Un séparateur de jointure vide est rejeté."""
    params = GanParameters(separateur_abrev="")
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateur_abrev_present_dans_autorises():
    """Le séparateur de jointure ne peut pas figurer dans les séparateurs autorisés (-p)."""
    params = GanParameters(separateur_abrev="-", separateurs_autorises="/-.")
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateurs_autorises_doublons():
    """Les doublons de caractères dans -p sont rejetés."""
    params = GanParameters(separateurs_autorises="/.")
    params.valider()  # valide
    params2 = GanParameters(separateurs_autorises="//")
    with pytest.raises(ValueError):
        params2.valider()


def test_resolution_chemins_relatifs_et_absolus(tmp_path):
    """Les chemins relatifs sont résolus depuis --repertoire-base ; les absolus sont conservés."""
    base = tmp_path / "base"
    params = GanParameters(repertoire_base=str(base))
    resolu = params.chemin("work/x.txt")
    assert resolu.name == "x.txt"
    assert resolu.parent.name == "work"
    assert str(resolu).startswith(str(base))
    # Un chemin absolu est conserve tel quel.
    absolu = str(tmp_path / "absolu" / "x.txt")
    assert str(params.chemin(absolu)) == str(Path(absolu))


def test_defauts_mode_sortie():
    """Le nom de sortie par défaut est aligné sur le mode actif (pgan/npgan)."""
    params = GanParameters(mode_abrege=False)
    params.appliquer_defauts_mode()
    assert "pgan" in params.fichier_sortie
    params2 = GanParameters(mode_abrege=True)
    params2.appliquer_defauts_mode()
    assert "npgan" in params2.fichier_sortie


def test_defauts_mode_sortie_normalise_les_deux_suffixes():
    """Régression : le nom de sortie hérité du JSON (suffixe npgan) est
    réaligné sur le mode actif, dans les deux sens ; un nom personnalisé est
    laissé tel quel."""
    params = GanParameters(
        fichier_sortie="work/synthese_conversions_npgan.xlsx", mode_abrege=False
    )
    params.appliquer_defauts_mode()
    # Comparaison sémantique de chemins : le séparateur natif Windows est "\".
    assert Path(params.fichier_sortie) == Path("work/synthese_conversions_pgan.xlsx")
    params2 = GanParameters(
        fichier_sortie="work/synthese_conversions_pgan.xlsx", mode_abrege=True
    )
    params2.appliquer_defauts_mode()
    assert Path(params2.fichier_sortie) == Path("work/synthese_conversions_npgan.xlsx")
    params3 = GanParameters(fichier_sortie="work/mon_classeur.xlsx", mode_abrege=True)
    params3.appliquer_defauts_mode()
    assert params3.fichier_sortie == "work/mon_classeur.xlsx"


def test_copie_avec_ecrasement():
    """copie() produit une copie indépendante avec écrasements validés."""
    params = GanParameters()
    copie = params.copie(mode_abrege=True, seuil_doublons=10)
    assert copie.mode_abrege is True
    assert copie.seuil_doublons == 10
    assert params.mode_abrege is False  # l'original n'est pas altere
    assert params.seuil_doublons == 32


def test_copie_parametre_inconnu():
    """copie() rejette un paramètre inconnu."""
    with pytest.raises(ValueError):
        GanParameters().copie(param_inexistant=1)


def test_aller_retour_serialisation():
    """vers_dictionnaire/depuis_dictionnaire assurent l'aller-retour de sérialisation."""
    params = GanParameters(seuil_doublons=7)
    data = params.vers_dictionnaire()
    assert data["seuil_doublons"] == 7
    assert "nettoyeur" in data
    restaure = GanParameters.depuis_dictionnaire(data)
    assert restaure.seuil_doublons == 7


def test_nettoyeur_parametres_defaut():
    """Les listes du nettoyeur contiennent les valeurs par défaut documentées."""
    params = NettoyeurParameters()
    assert params.normaliser_accents is True
    assert "des" in params.articles_prepositions
    assert "a" in params.articles_prepositions
