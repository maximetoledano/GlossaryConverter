"""Tests de la détection des doublons (seuil = longueur de troncature).

Couvre : absence de doublons, regroupement des libellés identiques (seuil 0 =
comparaison intégrale), troncature au seuil (-s) regroupant les préfixes
communs, tri par nombre de doublons et sérialisation JSON d'un groupe.
"""
from gan.convertisseur import LigneConversion
from gan.doublons import detecter_doublons


def _ligne(entree: str, sortie: str) -> LigneConversion:
    return LigneConversion(entree=entree, libelle_brut_sortie=sortie)


def test_aucun_doublon():
    """Aucun libellé partagé : la détection retourne une liste vide (seuil 0)."""
    lignes = [_ligne("a", "ACTV"), _ligne("b", "MNG")]
    assert detecter_doublons(lignes, seuil=0) == []


def test_doublons_identiques():
    """Deux libellés identiques sont groupés ; la troisième ligne reste seule."""
    lignes = [_ligne("Activites", "ACTV-MNG"), _ligne("Activitees", "ACTV-MNG"), _ligne("x", "USG")]
    resultat = detecter_doublons(lignes, seuil=0)
    assert len(resultat) == 1
    assert resultat[0].libelle_court_genere == "ACTV-MNG"
    assert resultat[0].nombre == 2
    assert resultat[0].lignes_entree == ["Activites", "Activitees"]


def test_seuil_tronque_regroupe_les_prefisses_communs():
    """Le seuil (-s) tronque la clé : des préfixes communs au-delà du seuil sont jugés identiques."""
    long_a = "A" * 40 + "1"
    long_b = "A" * 40 + "2"
    lignes = [_ligne("a", long_a), _ligne("b", long_b)]
    # Avec seuil 32, les deux libelles partagent les 32 premiers caracteres :
    # au-dela du seuil, ils sont juges identiques.
    assert len(detecter_doublons(lignes, seuil=32)) == 1
    # Sans troncature (seuil 0), ils sont distincts.
    assert len(detecter_doublons(lignes, seuil=0)) == 0


def test_tri_par_nombre_de_doubletons():
    """Les groupes sont triés du plus fréquent au moins fréquent."""
    lignes = (
        [_ligne(f"x{i}", "AAA") for i in range(3)]
        + [_ligne(f"y{i}", "BBB") for i in range(2)]
    )
    resultat = detecter_doublons(lignes, seuil=0)
    assert [d.libelle_court_genere for d in resultat] == ["AAA", "BBB"]
    assert [d.nombre for d in resultat] == [3, 2]


def test_serialisation():
    """Doublon.vers_dictionnaire expose les 3 clés contractuelles."""
    resultat = detecter_doublons([_ligne("a", "X"), _ligne("b", "X")], seuil=0)
    data = resultat[0].vers_dictionnaire()
    assert data == {"libelle_court_genere": "X", "lignes_entree": ["a", "b"], "nombre": 2}
