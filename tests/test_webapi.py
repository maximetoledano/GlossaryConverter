"""Tests de l'API REST FastAPI (module optionnel).

Couvre les endpoints /sante, /config (GET/PUT), /convertir (POST, options
ponctuelles comprises) et /mots-candidats (GET), ainsi que la remontée des
erreurs de configuration en HTTP 400. Les tests sont ignorés si fastapi ou
httpx sont absents (pytest.importorskip).
"""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from gan.webapi import creer_application  # noqa: E402


@pytest.fixture
def client(params_permissif):
    """Fixture : client HTTP de test (FastAPI TestClient) sur un service permissif."""
    from gan.api import GanService
    service = GanService(params_permissif)
    application = creer_application(service=service)
    return TestClient(application)


def test_sante(client):
    """GET /sante renvoie le statut, la version et le mode courant."""
    reponse = client.get("/sante")
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["statut"] == "ok"
    assert data["mode"] == "permissif"


def test_lecture_config(client):
    """GET /config expose la configuration sérialisée."""
    reponse = client.get("/config")
    assert reponse.status_code == 200
    assert "seuil_doublons" in reponse.json()


def test_conversion_de_lignes(client):
    """POST /convertir convertit les lignes JSON envoyées."""
    reponse = client.post("/convertir", json={"lignes": ["Activites", "Taxe sur la valeur ajoutee"]})
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["nombre_lignes"] == 2
    assert data["lignes"][0]["libelle_brut_sortie"] == "Actv."


def test_conversion_avec_options_mode_abrege(client, chemin_gan_abrege):
    """POST /convertir accepte des options ponctuelles (ex. séparateurs) sans erreur."""
    reponse = client.post("/convertir", json={
        "lignes": ["Activites . Menages"],
        "separateurs_autorises": "/.",
    })
    assert reponse.status_code == 200
    # En mode permissif (fixture), le separateur n'est pas structurel mais le
    # texte doit rester convertible sans erreur.
    assert reponse.json()["nombre_lignes"] == 1


def test_mise_a_jour_config(client):
    """PUT /config met à jour un paramètre valide."""
    reponse = client.put("/config", json={"seuil_doublons": 40})
    assert reponse.status_code == 200
    assert reponse.json()["seuil_doublons"] == 40


def test_mise_a_jour_config_invalide(client):
    """PUT /config rejette un paramètre invalide (400)."""
    reponse = client.put("/config", json={"separateur_abrev": ""})
    assert reponse.status_code == 400


def test_mots_candidats(client):
    """GET /mots-candidats renvoie la convergence code court -> mots candidats."""
    reponse = client.get("/mots-candidats")
    assert reponse.status_code == 200
    assert "Actv." in reponse.json()


def test_erreur_configuration_sur_conversion(client, tmp_path):
    """Un glossaire pointing vers un fichier absent fait échouer la conversion en 400."""
    # Glossaire pointe vers un fichier absent : erreur 400.
    client.put("/config", json={"fichier_gan": str(tmp_path / "absent.pgan")})
    reponse = client.post("/convertir", json={"lignes": ["Activites"]})
    assert reponse.status_code == 400
