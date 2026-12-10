"""Tests du chargement, de la validation et du diagnostic du glossaire GAN.

Couvre : parsing des déclarations motif=abréviation, commentaires, abréviation
vide (suppression), erreurs localisées (n° de ligne + chemin), regex invalide
ou correspondant à la chaîne vide, BOM UTF-8, ordre de déclaration,
avertissements de motifs dupliqués, immuabilité des entrées et convergence
mots candidats.
"""
from dataclasses import FrozenInstanceError

import pytest

from gan.glossaire import EntreeGlossaire, ErreurGlossaire, Glossaire


def test_depuis_texte_compte_les_entrees():
    """Le parsing d'un texte GAN compte et conserve l'ordre des déclarations."""
    g = Glossaire.depuis_texte("# commentaire\nAlpha?=A.\nBeta?=B.\n\nGamma?=C.")
    assert len(g) == 3
    assert [e.motif for e in g] == ["Alpha?", "Beta?", "Gamma?"]


def test_commentaire_en_fin_de_ligne_ignore():
    """Le commentaire « # » en fin de ligne est ignoré."""
    g = Glossaire.depuis_texte("Alpha?=A. # commentaire final")
    assert len(g) == 1
    assert g.entrees[0].abreviation == "A."


def test_abreviation_vide_autorise_suppression():
    """Une abréviation vide (motif=) est autorisée : la portion est supprimée."""
    g = Glossaire.depuis_texte("des=")
    assert len(g) == 1
    assert g.entrees[0].est_vide


def test_separateur_manquant_leve_erreur_avec_ligne():
    """Une ligne sans « = » lève ErreurGlossaire avec le n° de ligne et le chemin."""
    with pytest.raises(ErreurGlossaire) as exc:
        Glossaire.depuis_texte("Alpha?=A.\nligne sans egal\nGamma?=C.", chemin="x.gan")
    assert exc.value.ligne == 2
    assert "x.gan" in str(exc.value)


def test_motif_vide_leve_erreur():
    """Un motif vide lève ErreurGlossaire."""
    with pytest.raises(ErreurGlossaire):
        Glossaire.depuis_texte("=A.")


def test_regex_invalide_leve_erreur_avec_ligne():
    """Une regex invalide est rejetée avec son n° de ligne."""
    with pytest.raises(ErreurGlossaire) as exc:
        Glossaire.depuis_texte("Alpha?=A.\n(+=B.", chemin="y.gan")
    assert exc.value.ligne == 2


def test_motif_correspondant_a_vide_rejete():
    """Un motif correspondant à la chaîne vide (substitutions en cascade) est rejeté."""
    with pytest.raises(ErreurGlossaire):
        Glossaire.depuis_texte("a*=A.")


def test_regex_compensee_insensible_a_la_casse():
    """Les motifs sont compilés avec re.IGNORECASE."""
    g = Glossaire.depuis_texte("Activites?=ACTV")
    assert g.entrees[0].regex.search("LES ACTIVITES SONT LA") is not None


def test_fichier_introuvable():
    """Le chargement d'un fichier absent lève ErreurGlossaire."""
    with pytest.raises(ErreurGlossaire):
        Glossaire.charger("chemin/inexistant.gan")


def test_chargement_fichier_avec_bom(tmp_path):
    """Le chargement tolère un BOM UTF-8 (fichiers édités sous Windows)."""
    chemin = tmp_path / "bom.gan"
    chemin.write_bytes("\ufeffAlpha?=A.".encode("utf-8"))
    g = Glossaire.charger(chemin)
    assert len(g) == 1


def test_ordre_de_declaration_preserve():
    """L'ordre de déclaration (ordre d'arbitrage des conflits) est préservé."""
    g = Glossaire.depuis_texte("Zeta?=Z.\nYpsilon?=Y.\nXi?=X.")
    assert [e.motif for e in g] == ["Zeta?", "Ypsilon?", "Xi?"]


def test_avertissements_motif_duplique():
    """Les motifs dupliqués produisent un avertissement diagnostic."""
    g = Glossaire.depuis_texte("Alpha?=A.\nalpha?=B.\nGamma?=C.")
    alertes = g.avertissements()
    assert len(alertes) == 1
    assert "duplique" in alertes[0].lower()


def test_mots_candidats_groupee_par_abreviation():
    """La convergence mots candidats est regroupée par abréviation."""
    g = Glossaire.depuis_texte("Personne(l(le)?)?s?=Pers.\nPersonnel=Pers.")
    convergence = g.mots_candidats()
    assert "Pers." in convergence
    candidats = {c.lower() for c in convergence["Pers."]}
    assert {"personne", "personnes", "personnel", "personnels"} <= candidats


def test_entree_glossaire_est_imuable():
    """EntreeGlossaire est une dataclass figée (frozen)."""
    e = Glossaire.depuis_texte("Alpha?=A.").entrees[0]
    assert isinstance(e, EntreeGlossaire)
    with pytest.raises(FrozenInstanceError):
        e.motif = "B"
