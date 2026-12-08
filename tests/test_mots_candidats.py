# -*- coding: utf-8 -*-
"""Tests de la reconstitution des mots candidats (fonction reverse)."""
import pytest

from gan.mots_candidats import analyser_pattern


def _minuscules(motifs):
    return sorted((m.lower() for m in motifs))


def test_exemple_documente_personne():
    # Exemple du PDF p.10 : "Personne(l(le)?)?s?=Pers."
    resultat = _minuscules(analyser_pattern("Personne(l(le)?)?s?"))
    attendu = _minuscules(["personne", "personnes", "personnel", "personnels",
                           "personnelle", "personnelles"])
    assert resultat == attendu


def test_exemple_documente_profession():
    # Exemple du PDF p.11 : "Profession(nel(le)?)?s?=PRF"
    resultat = _minuscules(analyser_pattern("Profession(nel(le)?)?s?"))
    attendu = _minuscules(["profession", "professions", "professionnel",
                           "professionnels", "professionnelle", "professionnelles"])
    assert resultat == attendu


def test_optionnalite_de_caractere():
    resultat = analyser_pattern("Activites?")
    assert _minuscules(resultat) == ["activite", "activites"]


def test_alternance_dans_groupe():
    resultat = _minuscules(analyser_pattern("Homme(f|me)?s?"))
    assert {"homme", "hommes"} <= set(resultat)
    # Les variantes composees (f / me) doivent exister sans casser l'alternative.
    variantes = [r for r in resultat if r not in ("homme", "hommes")]
    assert variantes


def test_groupes_imbriques_non_optionnels():
    resultat = _minuscules(analyser_pattern("Ville(l(le)?)?"))
    assert "ville" in resultat


def test_motif_sans_optionnalite():
    assert analyser_pattern("Soutien") == ["Soutien"]


def test_echappements_nettoyes():
    assert analyser_pattern(r"Chiffre d\'affaires") == ["Chiffre d'affaires"]


def test_profondeur_bornee_sans_recursion_infinie():
    motif = "(" * 200 + "A" + ")" * 200
    resultat = analyser_pattern(motif)  # ne doit pas lever RecursionError
    assert isinstance(resultat, list)


def test_doublons_dedoublonnes():
    resultat = analyser_pattern("(a|a)+?")
    # Le dedoublonnage s'applique a la sortie finale.
    assert len(resultat) == len(set(resultat))
