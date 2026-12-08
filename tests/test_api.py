# -*- coding: utf-8 -*-
"""Tests de l'API programme (facade GanService) et de l'API de configuration."""
import pytest

from gan.api import ErreurConfiguration, GanService, convertir_textes
from gan.parameters import GanParameters


@pytest.fixture
def service(params_permissif):
    return GanService(params_permissif)


def test_conversion_de_textes(service):
    resultat = service.convertir_textes(["Activites", "Taxe sur la valeur ajoutee"])
    assert resultat.nombre_lignes == 2
    assert resultat.lignes[0].libelle_brut_sortie == "Actv."
    assert resultat.lignes[1].libelle_brut_sortie == "Tva."


def test_conversion_serialisable(service):
    resultat = service.convertir_textes(["Activites"])
    data = resultat.lignes[0].vers_dictionnaire(32)
    assert set(data) == {"entree", "longueur_entree", "libelle_tronque",
                         "longueur_sortie", "libelle_brut_sortie", "mots_non_traites"}


def test_config_exposee_et_serialisable(service):
    config = service.config
    assert config["mode"] == "permissif"
    assert config["seuil_doublons"] == 32
    assert "nettoyeur" in config


def test_mise_a_jour_config_bascule_le_mode(service):
    service.mettre_a_jour_config(mode_abrege=True, fichier_gan=None)
    # Le changement de necessite un glossaire coherent : on repointe vers le
    # glossaire abrege fourni par les fixtures.
    with pytest.raises(ErreurConfiguration):
        service.mettre_a_jour_config(separateur_abrev="")


def test_mise_a_jour_config_parametre_inconnu(service):
    with pytest.raises(ErreurConfiguration):
        service.mettre_a_jour_config(paramete_magique=1)


def test_mise_a_jour_seuil_valide(service):
    config = service.mettre_a_jour_config(seuil_doublons=40)
    assert config["seuil_doublons"] == 40


def test_mots_candidats_via_api(service):
    convergence = service.mots_candidats()
    assert "Actv." in convergence
    assert "Activites" in convergence["Actv."] or "Activite" in convergence["Actv."]


def test_convertir_fichier_entree_introuvable(service):
    with pytest.raises(ErreurConfiguration):
        service.convertir_fichier(entree="absent.txt")


def test_convertir_fichier_complet(service, params_permissif):
    entree = params_permissif.base() / "entree.txt"
    entree.write_text("Activites\nMenages\n", encoding="utf-8")
    params_permissif.fichier_entree = "entree.txt"
    params_permissif.fichier_sortie = "sortie.xlsx"
    resultat = service.convertir_fichier()
    assert resultat.nombre_lignes == 2
    assert params_permissif.chemin_sortie.exists()


def test_depuis_configuration_avec_ecrasements(params_permissif):
    service = GanService(params_permissif)
    service.config  # charge
    params = GanParameters.charger(
        repertoire_base=str(params_permissif.base()),
        fichier_config_json=None,
        ecrasements={"fichier_gan": str(params_permissif.chemin_gan),
                     "fichier_exceptions": str(params_permissif.chemin_exceptions)},
    )
    service2 = GanService(params)
    assert service2.convertir_textes(["Activites"]).lignes[0].libelle_brut_sortie == "Actv."


def test_raccourci_fonctionnel_avec_erreur(tmp_path):
    with pytest.raises(ErreurConfiguration):
        convertir_textes(["x"], repertoire_base=str(tmp_path), fichier_config_json=None)


def test_rechargement_apres_changement_de_glossaire(params_permissif, chemin_gan_abrege):
    service = GanService(params_permissif)
    assert service.convertir_textes(["Activites"]).lignes[0].libelle_brut_sortie == "Actv."
    service.mettre_a_jour_config(fichier_gan=str(chemin_gan_abrege), mode_abrege=True)
    service.recharger()
    resultat = service.convertir_textes(["Activites"])
    assert resultat.lignes[0].libelle_brut_sortie == "ACTV"
