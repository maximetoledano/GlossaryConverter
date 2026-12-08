# -*- coding: utf-8 -*-
"""Tests de l'API REST FastAPI (module optionnel)."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from gan.webapi import creer_application  # noqa: E402


@pytest.fixture
def client(params_permissif):
    from gan.api import GanService
    service = GanService(params_permissif)
    application = creer_application(service=service)
    return TestClient(application)


def test_sante(client):
    reponse = client.get("/sante")
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["statut"] == "ok"
    assert data["mode"] == "permissif"


def test_lecture_config(client):
    reponse = client.get("/config")
    assert reponse.status_code == 200
    assert "seuil_doublons" in reponse.json()


def test_conversion_de_lignes(client):
    reponse = client.post("/convertir", json={"lignes": ["Activites", "Taxe sur la valeur ajoutee"]})
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["nombre_lignes"] == 2
    assert data["lignes"][0]["libelle_brut_sortie"] == "Actv."


def test_conversion_avec_options_mode_abrege(client, chemin_gan_abrege):
    reponse = client.post("/convertir", json={
        "lignes": ["Activites . Menages"],
        "separateurs_autorises": "/.",
    })
    assert reponse.status_code == 200
    # En mode permissif (fixture), le separateur n'est pas structurel mais le
    # texte doit rester convertible sans erreur.
    assert reponse.json()["nombre_lignes"] == 1


def test_mise_a_jour_config(client):
    reponse = client.put("/config", json={"seuil_doublons": 40})
    assert reponse.status_code == 200
    assert reponse.json()["seuil_doublons"] == 40


def test_mise_a_jour_config_invalide(client):
    reponse = client.put("/config", json={"separateur_abrev": ""})
    assert reponse.status_code == 400


def test_mots_candidats(client):
    reponse = client.get("/mots-candidats")
    assert reponse.status_code == 200
    assert "Actv." in reponse.json()


def test_erreur_configuration_sur_conversion(client, tmp_path):
    # Glossaire pointe vers un fichier absent : erreur 400.
    client.put("/config", json={"fichier_gan": str(tmp_path / "absent.pgan")})
    reponse = client.post("/convertir", json={"lignes": ["Activites"]})
    assert reponse.status_code == 400
