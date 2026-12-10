# -*- coding: utf-8 -*-
"""Tests de l'interface en ligne de commande (options courtes d'origine).

Modes/options exercés : parsing de toutes les options courtes (-c -i -o -s -a
-p -j -d), exécutions complètes en mode permissif et en mode abrégé
(-a -p "/." -s 0), --version/-h, --config "" (JSON désactivé),
--repertoire-base, -d (debug), codes de sortie POSIX 0 et 2, et résolution du
glossaire npgan par défaut en mode abrégé (sans -c).
"""
import sys
from pathlib import Path

import pytest

from gan.cli import VERSION, construire_analyseur, main

RACINE = Path(__file__).resolve().parents[1]


def test_version():
    """L'option --version affiche la version et termine avec le code 0."""
    with pytest.raises(SystemExit) as exc:
        construire_analyseur().parse_args(["--version"])
    assert exc.value.code == 0


def test_aide():
    """L'option -h affiche l'aide et termine avec le code 0."""
    with pytest.raises(SystemExit) as exc:
        construire_analyseur().parse_args(["-h"])
    assert exc.value.code == 0


def test_options_courtes_d_orige_parsees():
    """Parsing conjoint de toutes les options courtes d'origine : -c -i -o -s -a -p -j -d."""
    analyseur = construire_analyseur()
    args = analyseur.parse_args(["-c", "glossaire.pgan", "-i", "d.txt", "-o", "s.xlsx",
                                 "-s", "250", "-a", "-p", "/.", "-j", "-", "-d"])
    assert args.fichier_gan == "glossaire.pgan"
    assert args.fichier_entree == "d.txt"
    assert args.fichier_sortie == "s.xlsx"
    assert args.seuil_doublons == 250
    assert args.mode_abrege is True
    assert args.separateurs_autorises == "/."
    assert args.separateur_abrev == "-"
    assert args.debug is True


def test_execution_complete_mode_permissif(tmp_path):
    """Exécution CLI complète en mode permissif (JSON désactivé via --config "") : code 0, Excel produit."""
    (tmp_path / "config").mkdir()
    (tmp_path / "work").mkdir()
    (tmp_path / "config" / "mini.pgan").write_text(
        "Activites?=Actv.\nMenages?=Mng.\n", encoding="utf-8")
    (tmp_path / "work" / "donnees.txt").write_text(
        "Activites des menages\n", encoding="utf-8")
    code = main([
        "-c", "config/mini.pgan",
        "-i", "work/donnees.txt",
        "-o", "work/synthese.xlsx",
        "--config", "",
        "--repertoire-base", str(tmp_path),
    ])
    assert code == 0
    assert (tmp_path / "work" / "synthese.xlsx").exists()


def test_execution_complete_mode_abrege(tmp_path):
    """Exécution CLI complète en mode abrégé (-a -p "/." -s 0) : code 0, Excel produit."""
    (tmp_path / "config").mkdir()
    (tmp_path / "work").mkdir()
    (tmp_path / "config" / "mini.npgan").write_text(
        "Activites?=ACTV\nMenages?=MNG\n", encoding="utf-8")
    (tmp_path / "work" / "donnees.txt").write_text(
        "Activites des menages\nActivites . Menages\n", encoding="utf-8")
    code = main([
        "-a", "-p", "/.", "-s", "0",
        "-c", "config/mini.npgan",
        "-i", "work/donnees.txt",
        "-o", "work/synthese.xlsx",
        "--config", "",
        "--repertoire-base", str(tmp_path),
    ])
    assert code == 0
    assert (tmp_path / "work" / "synthese.xlsx").exists()


def test_gan_introuvable_retourne_code_2(tmp_path):
    """Un glossaire (-c) introuvable retourne le code de sortie 2."""
    code = main(["-c", "config/inexistant.pgan", "--config", "",
                 "--repertoire-base", str(tmp_path)])
    assert code == 2


def test_entree_introuvable_retourne_code_2(tmp_path):
    """Un fichier d'entrée (-i) introuvable retourne le code de sortie 2."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mini.pgan").write_text("Activites?=Actv.\n", encoding="utf-8")
    code = main(["-c", "config/mini.pgan", "-i", "work/absent.txt",
                 "--config", "", "--repertoire-base", str(tmp_path)])
    assert code == 2


def test_mode_abrege_sans_c_utilise_npgan_par_defaut():
    """Sans -c, le mode abrégé (-a) utilise config/glossaire.npgan par défaut."""
    if not (RACINE / "config" / "glossaire.npgan").exists():
        pytest.skip("config/glossaire.npgan absent")
    sortie = RACINE / "work" / "test_cli_default_npgan.xlsx"
    code = main(["-a", "-i", "work/donnees.txt", "-o", str(sortie), "--config", ""])
    assert code == 0
    assert sortie.exists()
    sortie.unlink(missing_ok=True)


def test_debug_active(tmp_path, capsys):
    """L'option -d active la journalisation DEBUG ; exécution complète en code 0."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mini.pgan").write_text("Activites?=Actv.\n", encoding="utf-8")
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "donnees.txt").write_text("Activites\n", encoding="utf-8")
    code = main(["-c", "config/mini.pgan", "-i", "work/donnees.txt",
                 "-o", "work/s.xlsx", "-d", "--config", "",
                 "--repertoire-base", str(tmp_path)])
    assert code == 0


def test_version_constante():
    """La constante VERSION suit un format numéroté (au moins un point)."""
    assert VERSION.count(".") >= 1
