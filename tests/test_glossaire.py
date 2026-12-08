# -*- coding: utf-8 -*-
"""Tests du chargement, de la validation et du diagnostic du glossaire GAN."""
import pytest

from gan.glossaire import EntreeGlossaire, ErreurGlossaire, Glossaire


def test_depuis_texte_compte_les_entrees():
    g = Glossaire.depuis_texte("# commentaire\nAlpha?=A.\nBeta?=B.\n\nGamma?=C.")
    assert len(g) == 3
    assert [e.motif for e in g] == ["Alpha?", "Beta?", "Gamma?"]


def test_commentaire_en_fin_de_ligne_ignore():
    g = Glossaire.depuis_texte("Alpha?=A. # commentaire final")
    assert len(g) == 1
    assert g.entrees[0].abreviation == "A."


def test_abreviation_vide_autorise_suppression():
    g = Glossaire.depuis_texte("des=")
    assert len(g) == 1
    assert g.entrees[0].est_vide


def test_separateur_manquant_leve_erreur_avec_ligne():
    with pytest.raises(ErreurGlossaire) as exc:
        Glossaire.depuis_texte("Alpha?=A.\nligne sans egal\nGamma?=C.", chemin="x.gan")
    assert exc.value.ligne == 2
    assert "x.gan" in str(exc.value)


def test_motif_vide_leve_erreur():
    with pytest.raises(ErreurGlossaire):
        Glossaire.depuis_texte("=A.")


def test_regex_invalide_leve_erreur_avec_ligne():
    with pytest.raises(ErreurGlossaire) as exc:
        Glossaire.depuis_texte("Alpha?=A.\n(+=B.", chemin="y.gan")
    assert exc.value.ligne == 2


def test_motif_correspondant_a_vide_rejete():
    with pytest.raises(ErreurGlossaire):
        Glossaire.depuis_texte("a*=A.")


def test_regex_compensee_insensible_a_la_casse():
    g = Glossaire.depuis_texte("Activites?=ACTV")
    assert g.entrees[0].regex.search("LES ACTIVITES SONT LA") is not None


def test_fichier_introuvable():
    with pytest.raises(ErreurGlossaire):
        Glossaire.charger("chemin/inexistant.gan")


def test_chargement_fichier_avec_bom(tmp_path):
    chemin = tmp_path / "bom.gan"
    chemin.write_bytes("\ufeffAlpha?=A.".encode("utf-8"))
    g = Glossaire.charger(chemin)
    assert len(g) == 1


def test_ordre_de_declaration_preserve():
    g = Glossaire.depuis_texte("Zeta?=Z.\nYpsilon?=Y.\nXi?=X.")
    assert [e.motif for e in g] == ["Zeta?", "Ypsilon?", "Xi?"]


def test_avertissements_motif_duplique():
    g = Glossaire.depuis_texte("Alpha?=A.\nalpha?=B.\nGamma?=C.")
    alertes = g.avertissements()
    assert len(alertes) == 1
    assert "duplique" in alertes[0].lower()


def test_mots_candidats_groupee_par_abreviation():
    g = Glossaire.depuis_texte("Personne(l(le)?)?s?=Pers.\nPersonnel=Pers.")
    convergence = g.mots_candidats()
    assert "Pers." in convergence
    candidats = {c.lower() for c in convergence["Pers."]}
    assert {"personne", "personnes", "personnel", "personnels"} <= candidats


def test_entree_glossaire_est_imuable():
    e = Glossaire.depuis_texte("Alpha?=A.").entrees[0]
    assert isinstance(e, EntreeGlossaire)
    with pytest.raises(Exception):
        e.motif = "B"
