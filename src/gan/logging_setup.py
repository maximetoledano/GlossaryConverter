# -*- coding: utf-8 -*-
"""Journalisation structurée de la solution GAN (remplace le singleton « Traceur » d'origine).

La version d'origine redirigeait ``sys.stdout`` / ``sys.stderr`` vers un
fichier ouvert sans encodage explicite ni fermeture. La présente
implémentation utilise le module standard :attr:`logging` :

- gestionnaire console (stdout), format court horodaté ;
- gestionnaire fichier optionnel, en UTF-8, réécrit à chaque exécution ;
- niveau DEBUG activable par l'option CLI ``-d`` / le paramètre ``debug``.

La solution ne lit aucune variable d'environnement : le niveau et la cible
du journal sont pilotés exclusivement par les paramètres (``debug``,
``fichier_log``).
"""
from __future__ import annotations

import logging
import sys
from datetime import date
from pathlib import Path
from typing import Optional

#: Nom hiérarchique du journal principal (``logging.getLogger(NOM_JOURNAL)``).
NOM_JOURNAL = "gan"
#: Format des messages émis sur la console (stdout).
FORMAT_CONSOLE = "%(asctime)s [%(levelname)s] %(message)s"
#: Format des messages écrits dans le fichier journal (avec nom du sous-journal).
FORMAT_FICHIER = "%(asctime)s [%(levelname)s] %(name)s : %(message)s"


def configurer_journalisation(
    debug: bool = False,
    fichier_log: Optional[str] = None,
    repertoire_log: Optional[Path] = None,
) -> logging.Logger:
    """Configure et renvoie le journal principal de la solution GAN.

    Appeelé par :class:`gan.api.GanService` à la construction ; ré-appelable
    dans un même processus (les gestionnaires précédents sont fermés puis
    remplacés, ce qui évite les doublons de sortie).

    Args:
        debug: ``True`` active le niveau DEBUG (sinon INFO).
        fichier_log: nom (ou chemin) du fichier journal ; si ``None``, pas de
            fichier (journalisation console uniquement).
        repertoire_log: répertoire de référence pour un ``fichier_log`` relatif
            (le répertoire parent est créé si besoin).

    Returns:
        Le :class:`logging.Logger` configuré (``propagate=False`` : les
            messages ne remontent pas vers la racine).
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
