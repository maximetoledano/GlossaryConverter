# -*- coding: utf-8 -*-
"""Point d'entrée du paquet : ``python -m gan [options]``.

Ce module n'expose aucun symbole : il délègue intégralement au point d'entrée
CLI ``gan.cli.main`` (options courtes d'origine -c/-i/-o/-s/-a/-p/-j/-d et
options longues équivalentes). Le code de retour POSIX est conservé :
0 (succès), 2 (erreur de configuration/fichier), 3 (erreur inattendue).
"""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
