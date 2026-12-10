"""Tests de l'API programme (façade ``GanService``) et de l'API de configuration.

Couvre les deux modes via les fixtures de ``conftest`` : conversion de textes,
sérialisation JSON, écrasement de paramètres (bascule permissif ↔ abrégé),
paramètres inconnus rejetés, pipeline fichier → Excel, raccourci fonctionnel
et rechargement à chaud du glossaire.
"""
import pytest

from gan.api import ErreurConfiguration, GanService, convertir_textes
from gan.parameters import GanParameters


@pytest.fixture
def service(params_permissif):
    """Fixture : façade GanService construite sur les paramètres permissifs de conftest."""
    return GanService(params_permissif)


def test_conversion_de_textes(service):
    """Mode permissif : convertit deux lignes via la façade (Actv. / TVA)."""
    resultat = service.convertir_textes(["Activites", "Taxe sur la valeur ajoutee"])
    assert resultat.nombre_lignes == 2
    assert resultat.lignes[0].libelle_brut_sortie == "Actv."
    assert resultat.lignes[1].libelle_brut_sortie == "TVA"


def test_conversion_serialisable(service):
    """Sérialisation JSON d'une ligne : les 6 clés contractuelles sont exposées."""
    resultat = service.convertir_textes(["Activites"])
    data = resultat.lignes[0].vers_dictionnaire(32)
    assert set(data) == {"entree", "longueur_entree", "libelle_tronque",
                         "longueur_sortie", "libelle_brut_sortie", "mots_non_traites"}


def test_config_exposee_et_serialisable(service):
    """La propriété config expose mode, seuil_doublons et le bloc nettoyeur."""
    config = service.config
    assert config["mode"] == "permissif"
    assert config["seuil_doublons"] == 32
    assert "nettoyeur" in config


def test_mise_a_jour_config_bascule_le_mode(service):
    """Un séparateur de jointure vide est rejeté (ErreurConfiguration) après bascule de mode."""
    service.mettre_a_jour_config(mode_abrege=True, fichier_gan=None)
    # Le changement de necessite un glossaire coherent : on repointe vers le
    # glossaire abrege fourni par les fixtures.
    with pytest.raises(ErreurConfiguration):
        service.mettre_a_jour_config(separateur_abrev="")


def test_mise_a_jour_config_parametre_inconnu(service):
    """Toute clé de paramètre inconnue lève ErreurConfiguration (pas d'ignorance silencieuse)."""
    with pytest.raises(ErreurConfiguration):
        service.mettre_a_jour_config(paramete_magique=1)


def test_mise_a_jour_seuil_valide(service):
    """L'écrasement du seuil de doublons (-s) est validé et sérialisé."""
    config = service.mettre_a_jour_config(seuil_doublons=40)
    assert config["seuil_doublons"] == 40


def test_mots_candidats_via_api(service):
    """La convergence code court -> mots candidats est accessible via la façade."""
    convergence = service.mots_candidats()
    assert "Actv." in convergence
    assert "Activites" in convergence["Actv."] or "Activite" in convergence["Actv."]


def test_convertir_fichier_entree_introuvable(service):
    """Un fichier d'entrée absent lève ErreurConfiguration."""
    with pytest.raises(ErreurConfiguration):
        service.convertir_fichier(entree="absent.txt")


def test_convertir_fichier_complet(service, params_permissif):
    """Pipeline complet : lecture du fichier -i, conversion, écriture du classeur -o."""
    entree = params_permissif.base() / "entree.txt"
    entree.write_text("Activites\nMenages\n", encoding="utf-8")
    params_permissif.fichier_entree = "entree.txt"
    params_permissif.fichier_sortie = "sortie.xlsx"
    resultat = service.convertir_fichier()
    assert resultat.nombre_lignes == 2
    assert params_permissif.chemin_sortie.exists()


def test_depuis_configuration_avec_ecrasements(params_permissif):
    """Les écrasements explicites l'emportent sur les défauts (couche la plus forte)."""
    service = GanService(params_permissif)
    _ = service.config  # force le chargement paresseux du glossaire
    params = GanParameters.charger(
        repertoire_base=str(params_permissif.base()),
        fichier_config_json=None,
        ecrasements={"fichier_gan": str(params_permissif.chemin_gan),
                     "fichier_exceptions": str(params_permissif.chemin_exceptions)},
    )
    service2 = GanService(params)
    assert service2.convertir_textes(["Activites"]).lignes[0].libelle_brut_sortie == "Actv."


def test_raccourci_fonctionnel_avec_erreur(tmp_path):
    """Le raccourci convertir_textes enveloppe les erreurs dans ErreurConfiguration."""
    with pytest.raises(ErreurConfiguration):
        convertir_textes(["x"], repertoire_base=str(tmp_path), fichier_config_json=None)


def test_rechargement_apres_changement_de_glossaire(params_permissif, chemin_gan_abrege):
    """Bascule permissif -> abrégé à chaud : recharger() force la reconstruction du moteur."""
    service = GanService(params_permissif)
    assert service.convertir_textes(["Activites"]).lignes[0].libelle_brut_sortie == "Actv."
    service.mettre_a_jour_config(fichier_gan=str(chemin_gan_abrege), mode_abrege=True)
    service.recharger()
    resultat = service.convertir_textes(["Activites"])
    assert resultat.lignes[0].libelle_brut_sortie == "ACTV"
