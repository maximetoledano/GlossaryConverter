# -*- coding: utf-8 -*-
"""Generation du fichier Excel de synthese (trois onglets).

Structure documentee (PDF p.12 a 15) :
    1. "Synthese"       : chaque ligne lue, libelle genere et tronque,
                          libelle brut de sortie, mots non-traites ;
    2. "Doublons"       : libelles juge identiques, lignes concernees, nombre ;
    3. "Mots candidats" : convergence code court <-> mots candidats, rebuild a
                          partir du glossaire (fonction reverse).

Bonne pratique : la mise en forme est delegee a openpyxl (styles, filtres,
volet fige), la construction des donnees etant separee de l'export.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .convertisseur import ResultatConversion
from .doublons import detecter_doublons
from .glossaire import Glossaire

ONGLET_SYNTHESE = "Synthese"
ONGLET_DOUBLONS = "Doublons"
ONGLET_MOTS_CANDIDATS = "Mots candidats"

ENTETES_SYNTHESE = [
    "Texte, en langage naturel, à traiter",
    "Longueur en entrée",
    "Libellé généré et tronqué",
    "Longueur en sortie",
    "Libellé brut en sortie de traitement",
    "Mots non-traités",
]
ENTETES_DOUBLONS = [
    "Libellé court généré",
    "Lignes pour lesquelles un doublon potentiel a été détecté (se fonde sur la taille maximale de la ligne en sortie, pour identifier des lignes identiques)",
    "Nombre de doublons",
]
ENTETES_MOTS_CANDIDATS = ["Code court", "Ensemble des mots ou expressions candidats à transformation en code court"]

_COULEUR_ENTETE = "1F4E79"
_POLICE_ENTETE = Font(bold=True, color="FFFFFF")
_FOND_ENTETE = PatternFill(start_color=_COULEUR_ENTETE, end_color=_COULEUR_ENTETE, fill_type="solid")
_BORDURE = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


class ExporteurExcel:
    """Construit le classeur Excel de synthese a partir d'un resultat."""

    def __init__(self, glossaire: Optional[Glossaire] = None):
        self.glossaire = glossaire

    def generer(self, resultat: ResultatConversion, chemin) -> Path:
        chemin = Path(chemin)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        classeur = Workbook()
        self._ecrire_onglet_synthese(classeur.active, resultat)
        classeur.active.title = ONGLET_SYNTHESE
        self._ecrire_onglet_doublons(classeur.create_sheet(ONGLET_DOUBLONS), resultat)
        self._ecrire_onglet_mots_candidats(classeur.create_sheet(ONGLET_MOTS_CANDIDATS))
        classeur.save(chemin)
        return chemin

    # ------------------------------------------------------------------
    def _ecrire_onglet_synthese(self, worksheet, resultat: ResultatConversion) -> None:
        worksheet.append(ENTETES_SYNTHESE)
        for ligne in resultat.lignes:
            worksheet.append([
                ligne.entree,
                ligne.longueur_entree,
                ligne.libelle_tronque(resultat.seuil_doublons),
                ligne.longueur_sortie,
                ligne.libelle_brut_sortie,
                ", ".join(ligne.mots_non_traites),
            ])
        self._mettre_en_forme(worksheet, largeurs=[60, 12, 40, 12, 40, 40])

    def _ecrire_onglet_doublons(self, worksheet, resultat: ResultatConversion) -> None:
        worksheet.append(ENTETES_DOUBLONS)
        doublons = detecter_doublons(resultat.lignes, resultat.seuil_doublons)
        for doublon in doublons:
            worksheet.append([
                doublon.libelle_court_genere,
                " | ".join(doublon.lignes_entree),
                doublon.nombre,
            ])
        self._mettre_en_forme(worksheet, largeurs=[40, 90, 14])

    def _ecrire_onglet_mots_candidats(self, worksheet) -> None:
        worksheet.append(ENTETES_MOTS_CANDIDATS)
        if self.glossaire is not None:
            convergence = self.glossaire.mots_candidats()
            for code_court, candidats in convergence.items():
                worksheet.append([code_court, ", ".join(candidats)])
        self._mettre_en_forme(worksheet, largeurs=[20, 110])

    # ------------------------------------------------------------------
    def _mettre_en_forme(self, worksheet, largeurs: list) -> None:
        for index, largeur in enumerate(largeurs, start=1):
            worksheet.column_dimensions[get_column_letter(index)].width = largeur
        for cellule in worksheet[1]:
            cellule.font = _POLICE_ENTETE
            cellule.fill = _FOND_ENTETE
            cellule.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
            cellule.border = _BORDURE
        for ligne in worksheet.iter_rows(min_row=2):
            for cellule in ligne:
                cellule.alignment = Alignment(wrap_text=True, vertical="top")
                cellule.border = _BORDURE
        worksheet.freeze_panes = "A2"
        if worksheet.max_row >= 1:
            worksheet.auto_filter.ref = f"A1:{get_column_letter(worksheet.max_column)}{max(worksheet.max_row, 1)}"
