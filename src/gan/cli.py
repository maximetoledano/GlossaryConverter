# -*- coding: utf-8 -*-
"""Interface en ligne de commande de la solution GAN (Windows / Linux).

Compatibilité conservée avec l'origine (cf. PDF p.9 et « Exemple lancement
GAN ») :

    GAN_Convert_Texte_Abrev.py -c glossaire.pgan
    GAN_Convert_Texte_Abrev.py -c glossaire.pgan -i donnees.txt -o synthese_conversions_pgan.xlsx
    GAN_Convert_Texte_Abrev.py -a -p "/.-" -s 0 -c glossaire.npgan
    GAN_Convert_Texte_Abrev.py -a -p "/." -s 250 -c glossaire.npgan -i donnees_codes_abreges.txt -o synthese_conversions_npgan.xlsx

Options longues équivalentes (bonnes pratiques CLI) :

    --gan, --entree, --sortie, --seuil, --abrege, --separateurs,
    --join, --debug, --config, --repertoire-base, --log, --version

Nouvelle interface d'exécution :

    python -m gan [options]        (paquetage src/gan)
    gan [options]                  (entrée de paquet, voir pyproject.toml)

Codes de retour POSIX : 0 (succès), 2 (erreur de configuration ou de
fichier ; également utilisé par argparse pour une option invalide),
3 (erreur inattendue).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .api import ErreurConfiguration, GanService
from .exceptions import ErreurExceptions
from .glossaire import ErreurGlossaire
from .parameters import GanParameters

#: Version de la solution (symétrique de ``gan.__version__`` et de l'API REST).
VERSION = "2.0.0"

#: Répertoire du projet : src/gan/cli.py -> racine ; sert de valeur par défaut
#: à ``--repertoire-base`` (racine de résolution des chemins relatifs).
REPERTOIRE_PROJET_DEFAUT = str(Path(__file__).resolve().parents[2])


def construire_analyseur() -> argparse.ArgumentParser:
    """Construit l'analyseur d'arguments CLI (options courtes d'origine +
    longues). Toutes les options courts ont une valeur ``None`` par défaut,
    afin de distinguer « non fourni » (la couche inférieure s'applique) de
    « fourni explicitement » (couche la plus forte)."""
    analyseur = argparse.ArgumentParser(
        prog="GAN_Convert_Texte_Abrev",
        description=(
            "Glossaire d'Abreviations Normalisees (GAN) : conversion de libelles "
            "en langage naturel vers libelles abrégés (mode permissif) ou codes "
            "courts identifies (mode abrégé / non-permissif)."
        ),
        epilog=(
            "Exemples :\n"
            "  python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese.xlsx\n"
            "  python -m gan -a -p \"/.\" -s 0 -c config/glossaire.npgan -i work/donnees.txt -o work/synthese_npgan.xlsx"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    analyseur.add_argument(
        "-c", "--gan", dest="fichier_gan", default=None,
        help="Nom du fichier de configuration principal (GAN), ex. 'config/glossaire.pgan' ou 'glossaire.npgan'. "
             "Defaut : 'config/glossaire.pgan' (mode permissif) ou 'config/glossaire.npgan' (mode abrégé).",
    )
    analyseur.add_argument(
        "-i", "--entree", dest="fichier_entree", default=None,
        help="Nom du dictionnaire de termes en langage naturel a traiter "
             "(defaut : 'work/donnees.txt').",
    )
    analyseur.add_argument(
        "-o", "--sortie", dest="fichier_sortie", default=None,
        help="Nom du fichier Excel de sortie (defaut : 'work/synthese_conversions_<mode>.xlsx').",
    )
    analyseur.add_argument(
        "-s", "--seuil", dest="seuil_doublons", type=int, default=None,
        help="Seuil de détection des doublons (longueur au-delà de laquelle les libellés "
             "après traitement sont jugés identiques), par défaut 32 ; <= 0 : pas de troncature.",
    )
    analyseur.add_argument(
        "-a", "--abrege", dest="mode_abrege", default=False, action="store_true",
        help="Active le mode 'abrégé' (non-permissif) : obtention d'une combinaison de codes courts.",
    )
    analyseur.add_argument(
        "-p", "--separateurs", dest="separateurs_autorises", default=None,
        help="Liste des séparateurs à préserver en mode abrégé (exp : '.' ou '/.').",
    )
    analyseur.add_argument(
        "-j", "--join", dest="separateur_abrev", default=None,
        help="Séparateur utilisé en mode abrégé pour joindre les codes courts (défaut : '-').",
    )
    analyseur.add_argument(
        "-d", "--debug", dest="debug", default=False, action="store_true",
        help="Mode debug (journalisation détaillée).",
    )
    analyseur.add_argument(
        "--config", dest="config_json", default="config/gan.json",
        help="Fichier JSON de parametres par defaut (defaut : 'config/gan.json' ; "
             "chaîne vide pour desactiver).",
    )
    analyseur.add_argument(
        "--repertoire-base", dest="repertoire_base", default=REPERTOIRE_PROJET_DEFAUT,
        help="Repertoire de reference pour les chemins relatifs (defaut : racine du projet).",
    )
    analyseur.add_argument(
        "--log", dest="fichier_log", default=None,
        help="Fichier de journalisation optionnel (ex. 'work/gan.log').",
    )
    analyseur.add_argument(
        "--version", action="version", version=f"GAN v{VERSION}",
    )
    return analyseur


def construire_parametres(arguments: argparse.Namespace) -> GanParameters:
    """Traduit les arguments CLI en :class:`GanParameters` (couche la plus forte).

    Applique la stratification complète (défauts < JSON < CLI), puis ajuste
    les défauts dépendants du mode : nom du glossaire (``-c`` absent) et nom
    du fichier de sortie (``-o`` absent), avant validation finale.
    """
    ecrasements: dict = {}
    if arguments.fichier_gan is not None:
        ecrasements["fichier_gan"] = normaliser_chemin_gan(arguments.fichier_gan, arguments.repertoire_base)
    if arguments.fichier_entree is not None:
        ecrasements["fichier_entree"] = arguments.fichier_entree
    if arguments.fichier_sortie is not None:
        ecrasements["fichier_sortie"] = arguments.fichier_sortie
    if arguments.seuil_doublons is not None:
        ecrasements["seuil_doublons"] = arguments.seuil_doublons
    if arguments.mode_abrege:
        ecrasements["mode_abrege"] = True
    if arguments.separateurs_autorises is not None:
        ecrasements["separateurs_autorises"] = arguments.separateurs_autorises
    if arguments.separateur_abrev is not None:
        ecrasements["separateur_abrev"] = arguments.separateur_abrev
    if arguments.debug:
        ecrasements["debug"] = True
    if arguments.fichier_log is not None:
        ecrasements["fichier_log"] = arguments.fichier_log

    config_json = arguments.config_json or None
    params = GanParameters.charger(
        repertoire_base=arguments.repertoire_base,
        fichier_config_json=config_json,
        ecrasements=ecrasements or None,
    )
    # Defauts dependants du mode (coherence avec l'origine).
    if arguments.fichier_gan is None:
        suffixe = "npgan" if params.mode_abrege else "pgan"
        params.fichier_gan = f"config/glossaire.{suffixe}"
    if arguments.fichier_sortie is None:
        params.appliquer_defauts_mode()
    params.valider()
    return params


def normaliser_chemin_gan(valeur: str, repertoire_base: str) -> str:
    """Accepte aussi bien « config/glossaire.pgan », « glossaire.pgan » que
    « glossaire.npgan » : un nom nu est résolu vers ``config/`` s'il y
    existe (confort d'usage conservé de l'origine).

    Returns:
        Le chemin normalisé (relatif à ``config/``) ou la valeur d'origine.
    """
    candidat = Path(valeur)
    if candidat.exists() or candidat.is_absolute() or candidat.parent != Path("."):
        return valeur
    alterna = Path(repertoire_base) / "config" / candidat.name
    if alterna.exists():
        return str(Path("config") / candidat.name)
    return valeur


def main(argv: Optional[List[str]] = None) -> int:
    """Point d'entrée CLI : conversion du fichier d'entrée vers le classeur Excel.

    Args:
        argv: arguments de ligne de commande (``None`` : ``sys.argv[1:]``).

    Returns:
        Code de sortie POSIX : 0 (succès), 2 (erreur de configuration ou de
        fichier), 3 (erreur inattendue).
    """
    analyseur = construire_analyseur()
    arguments = analyseur.parse_args(argv)
    try:
        params = construire_parametres(arguments)
        service = GanService(params)
        resultat = service.convertir_fichier()
    except (ErreurConfiguration, ErreurGlossaire, ErreurExceptions, FileNotFoundError) as exc:
        print(f"[GAN] Erreur de configuration ou de fichier : {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # derniere ligne de defense : message lisible
        print(f"[GAN] Erreur inattendue : {exc}", file=sys.stderr)
        return 3

    doublons = 0
    from .doublons import detecter_doublons
    doublons = len(detecter_doublons(resultat.lignes, resultat.seuil_doublons))

    print(f"[GAN] Mode               : {resultat.mode}")
    print(f"[GAN] Glossaire          : {params.chemin_gan}")
    print(f"[GAN] Entree             : {params.chemin_entree}")
    print(f"[GAN] Sortie Excel       : {params.chemin_sortie}")
    print(f"[GAN] Lignes traitees    : {resultat.nombre_lignes}")
    print(f"[GAN] Doubles groupes    : {doublons}")
    if doublons:
        print("[GAN] Consulter l'onglet 'Doublons' du fichier Excel.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
