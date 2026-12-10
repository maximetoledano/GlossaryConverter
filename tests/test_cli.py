# -*- coding: utf-8 -*-
"""Tests de l'interface en ligne de commande (options courtes d'origine)."""
import sys
from pathlib import Path

import pytest

from gan.cli import VERSION, construire_analyseur, main

RACINE = Path(__file__).resolve().parents[1]


def test_version():
    with pytest.raises(SystemExit) as exc:
        construire_analyseur().parse_args(["--version"])
    assert exc.value.code == 0


def test_aide():
    with pytest.raises(SystemExit) as exc:
        construire_analyseur().parse_args(["-h"])
    assert exc.value.code == 0


def test_options_courtes_d_orige_parsees():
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
    code = main(["-c", "config/inexistant.pgan", "--config", "",
                 "--repertoire-base", str(tmp_path)])
    assert code == 2


def test_entree_introuvable_retourne_code_2(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mini.pgan").write_text("Activites?=Actv.\n", encoding="utf-8")
    code = main(["-c", "config/mini.pgan", "-i", "work/absent.txt",
                 "--config", "", "--repertoire-base", str(tmp_path)])
    assert code == 2


def test_mode_abrege_sans_c_utilise_npgan_par_defaut():
    if not (RACINE / "config" / "glossaire.npgan").exists():
        pytest.skip("config/glossaire.npgan absent")
    sortie = RACINE / "work" / "test_cli_default_npgan.xlsx"
    code = main(["-a", "-i", "work/donnees.txt", "-o", str(sortie), "--config", ""])
    assert code == 0
    assert sortie.exists()
    sortie.unlink(missing_ok=True)


def test_debug_active(tmp_path, capsys):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mini.pgan").write_text("Activites?=Actv.\n", encoding="utf-8")
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "donnees.txt").write_text("Activites\n", encoding="utf-8")
    code = main(["-c", "config/mini.pgan", "-i", "work/donnees.txt",
                 "-o", "work/s.xlsx", "-d", "--config", "",
                 "--repertoire-base", str(tmp_path)])
    assert code == 0


def test_version_constante():
    assert VERSION.count(".") >= 1
