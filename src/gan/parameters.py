# -*- coding: utf-8 -*-
"""Paramètres d'exécution et de configuration de la solution GAN.

Ce module centralise le paramétrage via une stratification à quatre niveaux,
du plus faible au plus fort (la couche la plus spécifique l'emporte) :

    1. valeurs par défaut (code, cf. constantes de ce module) ;
    2. fichier JSON de configuration (``config/gan.json``) ;
    3. arguments de ligne de commande (``src/gan/cli.py``) ;
    4. arguments explicites passés à l'API (``GanService.depuis_configuration``,
       ``service.mettre_a_jour_config``).

Bonnes pratiques appliquées : dataclasses (états explicites côté moteur),
``pathlib`` pour les chemins, validation centralisée (``GanParameters.valider``),
aucune dépendance externe. La solution ne lit **aucune variable
d'environnement** : toute la configuration provient des quatre couches
ci-dessus (voir ``guides/CONFIGURATION.md``).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

#: Mode « permissif » : le texte d'origine est raccourci par injection
#: d'abréviations prédéfinies, le reste du texte étant conservé (défaut).
MODE_PERMISSIF = "permissif"
#: Mode « abrégé » (non-permissif, option CLI ``-a``) : génération
#: d'identifiants composés de codes courts en majuscules joints par un
#: séparateur (``separateur_abrev``, option ``-j``).
MODE_ABREGE = "abrege"
#: Tuple des modes reconnus par la solution ; exposé dans l'API publique
#: (``gan.MODES_VALIDES``) pour validation côté appelant.
MODES_VALIDES = (MODE_PERMISSIF, MODE_ABREGE)

#: Articles et prepositions usuels pris en compte (cf. documentation PDF, p.10).
ARTICLES_PREPOSITIONS_DEFAUT = [
    "une", "un", "vers", "toutes", "tout", "tous", "tant", "sur", "sous",
    "quelles", "quelle", "quels", "quel", "que", "qu'", "pour", "par", "ou",
    "les", "le", "la", "l'", "et", "entre", "en", "du", "dont", "des", "de",
    "dans", "d'", "chez", "avec", "autour", "aupres", "aux", "au", "a",
]

#: Caracteres accentues pris en charge par le nettoyeur (cf. documentation PDF, p.10).
CARACTERES_ACCENTUES_DEFAUT = list("àâäéèêëîïôöùûüçÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ")

#: Caracteres speciaux pris en charge (cf. documentation PDF, p.10).
CARACTERES_SPECIAUX_DEFAUT = list('[](){}<>()!"#$%&*+-/' + chr(92) + ':.,;=@^_|~' + chr(39) + chr(96))


@dataclass
class NettoyeurParameters:
    """Parametrage du nettoyage / normalisation du texte."""

    normaliser_accents: bool = True
    """Remplace les caracteres accentues par leur equivalente non accentuee
    (NFD + suppression des diacritiques) avant application du glossaire.
    Si positionne a False, les expressions regulieres du fichier GAN doivent
    integrer elles-memes les formes accentuees."""

    supprimer_caracteres_speciaux: bool = True
    """Supprime de l'entree les caracteres speciaux listes dans exceptions.txt.
    Desactive par defaut en mode permissif (les abréviations contiennent des
    caracteres comme '.' ou '-'). En mode abrégé, les caractères non reconnus
    sont de toute façon éliminés par l'algorithme."""

    articles_prepositions: list = field(
        default_factory=lambda: list(ARTICLES_PREPOSITIONS_DEFAUT)
    )
    """Mots ignores / supprimes car purement grammaticaux."""

    caracteres_speciaux: list = field(
        default_factory=lambda: list(CARACTERES_SPECIAUX_DEFAUT)
    )
    """Caractères supprimés de l'entrée lorsque le drapeau
    ``supprimer_caracteres_speciaux`` est activé (liste fusionnée avec
    ``config/exceptions.txt``, section ``[caracteres_speciaux]``)."""

    caracteres_accentues: list = field(
        default_factory=lambda: list(CARACTERES_ACCENTUES_DEFAUT)
    )
    """Caractères accentus normalisés (forme neutre, NFD) avant application
    du glossaire lorsque ``normaliser_accents`` est activé (liste fusionnée
    avec ``config/exceptions.txt``, section ``[caracteres_accentues]``)."""

    separateurs_autorises: str = ""
    """Separateurs structurels (-p) que le nettoyage NE doit pas rasteriser.
    Reporte par le Convertisseur depuis GanParameters.separateurs_autorises."""

    def __post_init__(self) -> None:
        self.articles_prepositions = [str(m).strip().lower() for m in self.articles_prepositions if str(m).strip()]
        self.caracteres_speciaux = [str(c) for c in self.caracteres_speciaux]
        self.caracteres_accentues = [str(c) for c in self.caracteres_accentues]


@dataclass
class GanParameters:
    """Ensemble complet des parametres d'execution de la solution GAN."""

    fichier_gan: str = "config/glossaire.pgan"
    """Chemin du fichier de configuration principal (glossaire GAN)."""

    fichier_entree: str = "work/donnees.txt"
    """Chemin du dictionnaire de lignes en langage naturel a traiter."""

    fichier_sortie: str = "work/synthese_conversions_pgan.xlsx"
    """Chemin du fichier Excel de synthese produit en sortie."""

    seuil_doublons: int = 32
    """Longueur au-dela de laquelle les libelles obtenus apres traitement sont
    juges comme identiques (troncature de la cle de detection des doublons et
    du libelle affiche dans l'onglet Synthese). Une valeur <= 0 desactive la
    troncature (libelles compares et affiches en integral)."""

    mode_abrege: bool = False
    """False : mode permissif (raccourcissement respectueux du texte).
    True  : mode abrege / non-permissif (generation d'identifiants)."""

    separateurs_autorises: str = ""
    """Caracteres preserves tels quels en mode abrégé pour structurer
    l'information (ex. '.' ou '/.'), cf. option '-p'."""

    separateur_abrev: str = "-"
    """Separateur utilisi en mode abrégé pour joindre les codes courts."""

    debug: bool = False
    """Active le mode debug (journalisation au niveau DEBUG)."""

    fichier_config_json: Optional[str] = "config/gan.json"
    """Fichier JSON de parametres par defaut (None pour desactiver)."""

    fichier_exceptions: Optional[str] = "config/exceptions.txt"
    """Fichier INI listant articles/prepositions, caracteres speciaux et
    accentues (None pour desactiver et utiliser les valeurs par defaut)."""

    fichier_log: Optional[str] = None
    """Chemin optionnel du fichier de journalisation."""

    repertoire_base: str = "."
    """Repertoire de reference pour la resolution des chemins relatifs."""

    nettoyeur: NettoyeurParameters = field(default_factory=NettoyeurParameters)

    # ------------------------------------------------------------------
    # Proprietes derives
    # ------------------------------------------------------------------
    @property
    def mode(self) -> str:
        """Mode actif sous forme de chaîne lisible : ``'permissif'`` ou
        ``'abrege'`` (propriété dérivée, lecture seule)."""
        return MODE_ABREGE if self.mode_abrege else MODE_PERMISSIF

    # ------------------------------------------------------------------
    # Resolution des chemins
    # ------------------------------------------------------------------
    def base(self) -> Path:
        """Répertoire de référence (absolu) servant de base à la résolution
        des chemins relatifs."""
        return Path(self.repertoire_base).resolve()

    def chemin(self, valeur: str) -> Path:
        """Resout un chemin relatif par rapport au repertoire de base."""
        p = Path(valeur)
        return p if p.is_absolute() else (self.base() / p)

    @property
    def chemin_gan(self) -> Path:
        """Chemin résolu du fichier de glossaire principal (GAN)."""
        return self.chemin(self.fichier_gan)

    @property
    def chemin_entree(self) -> Path:
        """Chemin résolu du dictionnaire de lignes en langage naturel à traiter."""
        return self.chemin(self.fichier_entree)

    @property
    def chemin_sortie(self) -> Path:
        """Chemin résolu du classeur Excel de synthèse produit en sortie."""
        return self.chemin(self.fichier_sortie)

    @property
    def chemin_config_json(self) -> Optional[Path]:
        """Chemin résolu du fichier JSON de configuration, ou ``None`` si
        le chargement JSON est désactivé (``fichier_config_json = None``)."""
        return None if self.fichier_config_json is None else self.chemin(self.fichier_config_json)

    @property
    def chemin_exceptions(self) -> Optional[Path]:
        """Chemin résolu du fichier ``exceptions.txt``, ou ``None`` si le
        chargement des exceptions est désactivé."""
        return None if self.fichier_exceptions is None else self.chemin(self.fichier_exceptions)

    # ------------------------------------------------------------------
    # Chargement stratifie et validation
    # ------------------------------------------------------------------
    @classmethod
    def charger(
        cls,
        repertoire_base: str = ".",
        fichier_config_json: Optional[str] = "config/gan.json",
        ecrasements: Optional[dict] = None,
    ) -> "GanParameters":
        """Construit les parametres en appliquant la stratification :
        defauts < fichier JSON < ecrasements explicites (CLI / API)."""
        params = cls(repertoire_base=str(repertoire_base), fichier_config_json=fichier_config_json)
        chemin_json = params.chemin_config_json
        if chemin_json is not None and chemin_json.exists():
            data = json.loads(chemin_json.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError(f"Le fichier de configuration {chemin_json} doit contenir un objet JSON.")
            params = cls._appliquer_dict(params, data, source=str(chemin_json))
        if ecrasements:
            params = cls._appliquer_dict(params, ecrasements, source="ecrasements explicites")
        params.valider()
        return params

    @staticmethod
    def _appliquer_dict(params: "GanParameters", data: dict, source: str) -> "GanParameters":
        """Applique en place une couche de configuration (dictionnaire).

        Args:
            params: instance cible, mutée puis renvoyée.
            data: dictionnaire de paramètres ; les clés doivent correspondre
                aux champs de ``GanParameters`` (ou au sous-dictionnaire
                ``nettoyeur``). Toute clé inconnue provoque une ``ValueError``
                explicite (pas d'ignorance silencieuse). La clé dérivée
                ``mode`` est tolérée puis ignorée (lecture seule).
            source: libellé de la couche (journalisation des messages d'erreur).
        """
        champs_nettoyeur = {f for f in NettoyeurParameters.__dataclass_fields__}
        for cle, valeur in data.items():
            if cle == "mode":
                continue  # propriete derivee (lecture seule), ignoree a l'ecriture
            if cle == "nettoyeur" and isinstance(valeur, dict):
                for sous_cle, sous_valeur in valeur.items():
                    if sous_cle in champs_nettoyeur:
                        setattr(params.nettoyeur, sous_cle, sous_valeur)
                    else:
                        raise ValueError(f"Cle nettoyeur inconnue dans {source} : {sous_cle!r}")
            elif cle in GanParameters.__dataclass_fields__:
                setattr(params, cle, valeur)
            else:
                raise ValueError(f"Cle de configuration inconnue dans {source} : {cle!r}")
        return params

    def valider(self) -> None:
        """Valide les paramètres et lève une erreur explicite en cas d'anomalie.

        Règles vérifiées :
            - ``seuil_doublons`` >= 0 ;
            - ``separateur_abrev`` non vide ;
            - ``separateur_abrev`` absent de ``separateurs_autorises`` ;
            - pas de doublon de caractères dans ``separateurs_autorises``.
        """
        if self.seuil_doublons < 0:
            raise ValueError(f"seuil_doublons doit etre >= 0 (recu : {self.seuil_doublons}).")
        if not self.separateur_abrev:
            raise ValueError("separateur_abrev ne peut pas etre vide.")
        if self.separateur_abrev in self.separateurs_autorises:
            raise ValueError(
                f"Le separateur d'abréviation {self.separateur_abrev!r} ne peut pas figurer "
                "dans les séparateurs autorisés (-p)."
            )
        if len(set(self.separateurs_autorises)) != len(self.separateurs_autorises):
            raise ValueError("separateurs_autorises contient des doublons de caractères.")

    def appliquer_defauts_mode(self) -> None:
        """Aligne le nom du fichier de sortie par défaut sur le mode actif.

        Si le nom courant est l'un des noms par défaut documentés
        (``synthese_conversions_pgan.xlsx`` ou
        ``synthese_conversions_npgan.xlsx``, quel que soit le répertoire),
        il est réécrit avec le suffixe du mode réellement actif
        (« pgan » ou « npgan »). Tout nom personnalisé est laissé tel quel.
        """
        chemin = Path(self.fichier_sortie)
        if chemin.name in ("synthese_conversions_pgan.xlsx", "synthese_conversions_npgan.xlsx"):
            suffixe = "npgan" if self.mode_abrege else "pgan"
            self.fichier_sortie = str(chemin.with_name(f"synthese_conversions_{suffixe}.xlsx"))

    def vers_dictionnaire(self) -> dict:
        """Sérialisation complète en dictionnaire JSON-compatible
        (pour API REST / diagnostics), incluant la clé dérivée ``mode``."""
        data = asdict(self)
        data["mode"] = self.mode  # propriete derivee, incluse pour lisibilite
        return data

    @classmethod
    def depuis_dictionnaire(cls, data: dict) -> "GanParameters":
        """Reconstruit des paramètres depuis un dictionnaire sérialisé
        (symétrique de :meth:`vers_dictionnaire`)."""
        params = cls()
        return cls._appliquer_dict(params, data, source="dictionnaire")

    def copie(self, **ecrasements: Any) -> "GanParameters":
        """Retourne une copie profonde des paramètres avec écrasements
        ponctuels, suivie d'une revalidation (l'original n'est pas altéré).

        Args:
            **ecrasements: champs de ``GanParameters`` à remplacer (une clé
                ``nettoyeur`` de type dict est appliquée champ par champ).

        Raises:
            ValueError: si une clé est inconnue ou si la validation échoue.
        """
        import copy as _copy
        nouvelle = _copy.deepcopy(self)
        for cle, valeur in ecrasements.items():
            if cle == "nettoyeur" and isinstance(valeur, dict):
                for sous_cle, sous_valeur in valeur.items():
                    setattr(nouvelle.nettoyeur, sous_cle, sous_valeur)
            elif hasattr(nouvelle, cle):
                setattr(nouvelle, cle, valeur)
            else:
                raise ValueError(f"Parametre inconnu : {cle!r}")
        nouvelle.valider()
        return nouvelle
