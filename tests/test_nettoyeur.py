"""Tests du nettoyeur : accents, articles/prépositions, caractères spéciaux.

Couvre : normalisation NFD, drapeaux normaliser_accents et
supprimer_caracteres_speciaux, protection des séparateurs autorisés (-p),
élision (« d' »), reconnaissance des mots grammaticaux, protection des
abréviations monosyllabiques (« A. ») et finalisation (réduction des espaces).
"""
import pytest

from gan.nettoyeur import Nettoyeur
from gan.parameters import NettoyeurParameters


@pytest.fixture
def nettoyeur() -> Nettoyeur:
    """Fixture : nettoyeur construit sur les valeurs par défaut du code."""
    return Nettoyeur(NettoyeurParameters())


def test_normaliser_accents_enleves_diactritiques(nettoyeur):
    """La normalisation NFD retire tous les diacritiques paramétrés."""
    assert nettoyeur.normaliser_accents("Édition àâä éèê ë îï ôö ùûü ç") == "Edition aaa eee e ii oo uuu c"


def test_preparer_normalise_les_accents(nettoyeur):
    """preparer() normalise les accents avant application du glossaire."""
    assert nettoyeur.preparer("Ménages") == "Menages"


def test_preparer_sans_normalisation_des_accents():
    """Le drapeau normaliser_accents=False conserve les accents en entrée."""
    params = NettoyeurParameters(normaliser_accents=False)
    assert Nettoyeur(params).preparer("Ménages") == "Ménages"


def test_caracteres_speciaux_non_supprimes_quand_desactive():
    """Le drapeau supprimer_caracteres_speciaux=False conserve les caractères spéciaux."""
    # Le drapeau False doit etre respecte : les caracteres speciaux sont conserves
    # (seule la normalisation des accents s'applique).
    params = NettoyeurParameters(supprimer_caracteres_speciaux=False)
    assert Nettoyeur(params).preparer("Activités (neuf)") == "Activites (neuf)"


def test_separateurs_autorises_proteges_malgre_la_suppression():
    """Les séparateurs autorisés (-p) ne sont jamais rasterisés, même avec la suppression activée."""
    # Avec supprimer_caracteres_speciaux=True, les separateurs_autorises (-p)
    # ne doivent pas etre rasterises.
    params = NettoyeurParameters(supprimer_caracteres_speciaux=True,
                                 separateurs_autorises="/")
    assert Nettoyeur(params).preparer("Activites / Menages") == "Activites / Menages"


def test_caracteres_speciaux_supprimes_si_active():
    """Avec la suppression activée, les caractères listés sont retirés."""
    params = NettoyeurParameters(supprimer_caracteres_speciaux=True)
    texte = Nettoyeur(params).preparer("Activités (neuf) [test]")
    assert "(" not in texte and ")" not in texte and "[" not in texte


def test_elision_conservee_ou_supprimee_selon_le_drapeau():
    """L'apostrophe d'élision (« d' ») suit le drapeau supprimer_caracteres_speciaux."""
    # L'apostrophe d'elision ("d'") est un caractere special : son sort depend
    # du drapeau supprimer_caracteres_speciaux.
    params_desactive = NettoyeurParameters(supprimer_caracteres_speciaux=False)
    assert Nettoyeur(params_desactive).preparer("d'affaires") == "d'affaires"
    params_active = NettoyeurParameters(supprimer_caracteres_speciaux=True)
    assert Nettoyeur(params_active).preparer("d'affaires") == "daffaires"


def test_est_mot_grammatical_articles(nettoyeur):
    """Les articles/prépositions paramétrés sont reconnus comme grammaticaux."""
    for mot in ["des", "le", "la", "les", "aux", "a", "d'", "l'", "que", "pour"]:
        assert nettoyeur.est_mot_grammatical(mot), f"{mot} devrait etre grammatical"


def test_est_mot_grammatical_insensible_a_la_casse(nettoyeur):
    """La reconnaissance des mots grammaticaux est insensible à la casse."""
    assert nettoyeur.est_mot_grammatical("DES")
    assert nettoyeur.est_mot_grammatical("Des")


def test_protection_des_abreviations_monosyllabiques(nettoyeur):
    """« A. »/« L. » ne sont pas confondus avec les articles « a »/« l' »."""
    # "A." (abréviation) ne doit PAS etre confondu avec l'article "a".
    assert not nettoyeur.est_mot_grammatical("A.")
    assert not nettoyeur.est_mot_grammatical("L.")
    # En revanche un article ponctué long est reconnu.
    assert nettoyeur.est_mot_grammatical("des.")


def test_mots_non_grammaticaux(nettoyeur):
    """Les mots porteurs de sens ne sont jamais déclarés grammaticaux."""
    for mot in ["menages", "activites", "xyz", "Ch."]:
        assert not nettoyeur.est_mot_grammatical(mot)


def test_est_mot_vide(nettoyeur):
    """est_mot_vide couvre le vide, les espaces et les mots grammaticaux."""
    assert nettoyeur.est_mot_vide("")
    assert nettoyeur.est_mot_vide("   ")
    assert nettoyeur.est_mot_vide("des")
    assert not nettoyeur.est_mot_vide("menages")


def test_finaliser_reduit_les_espaces(nettoyeur):
    """finaliser() réduit les espaces multiples et trie le bord."""
    assert nettoyeur.finaliser("Actv.   des   Mng.  ") == "Actv. des Mng."
