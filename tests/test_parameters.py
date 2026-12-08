# -*- coding: utf-8 -*-
"""Tests de la stratification et de la validation des parametres."""
import json
from pathlib import Path

import pytest

from gan.parameters import GanParameters, NettoyeurParameters


def test_defauts_sans_fichier_json():
    params = GanParameters.charger(repertoire_base=".", fichier_config_json=None)
    assert params.mode == "permissif"
    assert params.seuil_doublons == 32
    assert params.separateur_abrev == "-"


def test_chargement_json(tmp_path):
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
    chemin = tmp_path / "gan.json"
    chemin.write_text(json.dumps({"seuil_doublons": 250}), encoding="utf-8")
    params = GanParameters.charger(
        repertoire_base=str(tmp_path),
        fichier_config_json=str(chemin),
        ecrasements={"seuil_doublons": 40},
    )
    assert params.seuil_doublons == 40


def test_cle_inconnue_rejetee(tmp_path):
    chemin = tmp_path / "gan.json"
    chemin.write_text(json.dumps({"cle_magique": 1}), encoding="utf-8")
    with pytest.raises(ValueError):
        GanParameters.charger(repertoire_base=str(tmp_path), fichier_config_json=str(chemin))


def test_validation_seuil_negatif():
    params = GanParameters(seuil_doublons=-1)
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateur_vide():
    params = GanParameters(separateur_abrev="")
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateur_abrev_present_dans_autorises():
    params = GanParameters(separateur_abrev="-", separateurs_autorises="/-.")
    with pytest.raises(ValueError):
        params.valider()


def test_validation_separateurs_autorises_doublons():
    params = GanParameters(separateurs_autorises="/.")
    params.valider()  # valide
    params2 = GanParameters(separateurs_autorises="//")
    with pytest.raises(ValueError):
        params2.valider()


def test_resolution_chemins_relatifs_et_absolus(tmp_path):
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
    params = GanParameters(mode_abrege=False)
    params.appliquer_defauts_mode()
    assert "pgan" in params.fichier_sortie
    params2 = GanParameters(mode_abrege=True)
    params2.appliquer_defauts_mode()
    assert "npgan" in params2.fichier_sortie


def test_copie_avec_ecrasement():
    params = GanParameters()
    copie = params.copie(mode_abrege=True, seuil_doublons=10)
    assert copie.mode_abrege is True
    assert copie.seuil_doublons == 10
    assert params.mode_abrege is False  # l'original n'est pas altere
    assert params.seuil_doublons == 32


def test_copie_parametre_inconnu():
    with pytest.raises(ValueError):
        GanParameters().copie(param_inexistant=1)


def test_aller_retour_serialisation():
    params = GanParameters(seuil_doublons=7)
    data = params.vers_dictionnaire()
    assert data["seuil_doublons"] == 7
    assert "nettoyeur" in data
    restaure = GanParameters.depuis_dictionnaire(data)
    assert restaure.seuil_doublons == 7


def test_nettoyeur_parametres_defaut():
    params = NettoyeurParameters()
    assert params.normaliser_accents is True
    assert "des" in params.articles_prepositions
    assert "a" in params.articles_prepositions
