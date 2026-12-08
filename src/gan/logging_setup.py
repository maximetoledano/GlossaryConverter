# -*- coding: utf-8 -*-
"""Journalisation structuree (remplace le singleton Traceur d'origine).

La version d'origine redirigeait sys.stdout / sys.stderr vers un fichier
ouvert sans encodage explicite ni fermeture. La presente implementation
utilise le module standard logging :

- gestionnaire console (stdout) ;
- gestionnaire fichier optionnel, en UTF-8, ferme proprement ;
- niveau DEBUG activable par l'option -d.
"""
from __future__ import annotations

import logging
import sys
from datetime import date
from pathlib import Path
from typing import Optional

NOM_JOURNAL = "gan"
FORMAT_CONSOLE = "%(asctime)s [%(levelname)s] %(message)s"
FORMAT_FICHIER = "%(asctime)s [%(levelname)s] %(name)s : %(message)s"


def configurer_journalisation(
    debug: bool = False,
    fichier_log: Optional[str] = None,
    repertoire_log: Optional[Path] = None,
) -> logging.Logger:
    """Configure et renvoie le journal principal de la solution GAN.

    Args:
        debug: active le niveau DEBUG.
        fichier_log: nom (ou chemin) du fichier journal ; si None, pas de
            fichier (journalisation console uniquement).
        repertoire_log: repertoire ou creer le fichier par defaut.
    """
    journal = logging.getLogger(NOM_JOURNAL)
    journal.setLevel(logging.DEBUG if debug else logging.INFO)
    journal.propagate = False

    # Nettoyage des gestionnaires precedents (re-appel sur un meme processus).
    for gestionnaire in list(journal.handlers):
        journal.removeHandler(gestionnaire)
        gestionnaire.close()

    gestionnaire_console = logging.StreamHandler(sys.stdout)
    gestionnaire_console.setFormatter(logging.Formatter(FORMAT_CONSOLE))
    journal.addHandler(gestionnaire_console)

    if fichier_log is not None:
        chemin = Path(fichier_log)
        if not chemin.is_absolute() and repertoire_log is not None:
            chemin = repertoire_log / chemin
        chemin.parent.mkdir(parents=True, exist_ok=True)
        gestionnaire_fichier = logging.FileHandler(chemin, mode="w", encoding="utf-8")
        gestionnaire_fichier.setFormatter(logging.Formatter(FORMAT_FICHIER))
        journal.addHandler(gestionnaire_fichier)
        journal.debug("Journalisation fichier activee : %s", chemin)

    return journal
