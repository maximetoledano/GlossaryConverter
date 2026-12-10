# -*- coding: utf-8 -*-
"""Tests du nettoyeur : accents, articles/prepositions, caracteres speciaux."""
import pytest

from gan.nettoyeur import Nettoyeur
from gan.parameters import NettoyeurParameters


@pytest.fixture
def nettoyeur() -> Nettoyeur:
    return Nettoyeur(NettoyeurParameters())


def test_normaliser_accents_enleves_diactritiques(nettoyeur):
    assert nettoyeur.normaliser_accents("Édition àâä éèê ë îï ôö ùûü ç") == "Edition aaa eee e ii oo uuu c"


def test_preparer_normalise_les_accents(nettoyeur):
    assert nettoyeur.preparer("Ménages") == "Menages"


def test_preparer_sans_normalisation_des_accents():
    params = NettoyeurParameters(normaliser_accents=False)
    assert Nettoyeur(params).preparer("Ménages") == "Ménages"


def test_caracteres_speciaux_non_supprimes_quand_desactive():
    # Le drapeau False doit etre respecte : les caracteres speciaux sont conserves
    # (seule la normalisation des accents s'applique).
    params = NettoyeurParameters(supprimer_caracteres_speciaux=False)
    assert Nettoyeur(params).preparer("Activités (neuf)") == "Activites (neuf)"


def test_separateurs_autorises_proteges_malgre_la_suppression():
    # Avec supprimer_caracteres_speciaux=True, les separateurs_autorises (-p)
    # ne doivent pas etre rasterises.
    params = NettoyeurParameters(supprimer_caracteres_speciaux=True,
                                 separateurs_autorises="/")
    assert Nettoyeur(params).preparer("Activites / Menages") == "Activites / Menages"


def test_caracteres_speciaux_supprimes_si_active():
    params = NettoyeurParameters(supprimer_caracteres_speciaux=True)
    texte = Nettoyeur(params).preparer("Activités (neuf) [test]")
    assert "(" not in texte and ")" not in texte and "[" not in texte


def test_elision_conservee_ou_supprimee_selon_le_drapeau():
    # L'apostrophe d'elision ("d'") est un caractere special : son sort depend
    # du drapeau supprimer_caracteres_speciaux.
    params_desactive = NettoyeurParameters(supprimer_caracteres_speciaux=False)
    assert Nettoyeur(params_desactive).preparer("d'affaires") == "d'affaires"
    params_active = NettoyeurParameters(supprimer_caracteres_speciaux=True)
    assert Nettoyeur(params_active).preparer("d'affaires") == "daffaires"


def test_est_mot_grammatical_articles(nettoyeur):
    for mot in ["des", "le", "la", "les", "aux", "a", "d'", "l'", "que", "pour"]:
        assert nettoyeur.est_mot_grammatical(mot), f"{mot} devrait etre grammatical"


def test_est_mot_grammatical_insensible_a_la_casse(nettoyeur):
    assert nettoyeur.est_mot_grammatical("DES")
    assert nettoyeur.est_mot_grammatical("Des")


def test_protection_des_abreviations_monosyllabiques(nettoyeur):
    # "A." (abréviation) ne doit PAS etre confondu avec l'article "a".
    assert not nettoyeur.est_mot_grammatical("A.")
    assert not nettoyeur.est_mot_grammatical("L.")
    # En revanche un article ponctué long est reconnu.
    assert nettoyeur.est_mot_grammatical("des.")


def test_mots_non_grammaticaux(nettoyeur):
    for mot in ["menages", "activites", "xyz", "Ch."]:
        assert not nettoyeur.est_mot_grammatical(mot)


def test_est_mot_vide(nettoyeur):
    assert nettoyeur.est_mot_vide("")
    assert nettoyeur.est_mot_vide("   ")
    assert nettoyeur.est_mot_vide("des")
    assert not nettoyeur.est_mot_vide("menages")


def test_finaliser_reduit_les_espaces(nettoyeur):
    assert nettoyeur.finaliser("Actv.   des   Mng.  ") == "Actv. des Mng."
