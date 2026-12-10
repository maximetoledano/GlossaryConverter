# -*- coding: utf-8 -*-
"""API REST standard (FastAPI) de la solution GAN — module optionnel.

Nécessite les dépendances optionnelles : ``fastapi``, ``uvicorn`` (et
``httpx`` pour les tests). Lancement :

    uvicorn gan.webapi:creer_application --factory --port 8000
    # ou
    python -m gan.webapi --port 8000

Endpoints :
    GET  /sante          -> état du service (statut, version, mode courant)
    GET  /config         -> configuration courante (JSON)
    PUT  /config         -> mise à jour ponctuelle de paramètres (400 si invalide)
    POST /convertir      -> conversion de lignes JSON ``{"lignes": [...]}``
    GET  /mots-candidats -> convergence code court <-> mots candidats

Note d'implémentation : les modèles Pydantic sont définis au niveau du module
(et non dans l'usine à application) pour que FastAPI puisse les résoudre
malgré « from __future__ import annotations ». Le service est partagé par
toutes les requêtes : les paramètres envoyés sur ``/convertir`` ou ``/config``
persistent pour la suite (stateful) ; redéployer ou redémarrer le serveur
pour revenir à la configuration initiale.
"""
from __future__ import annotations

from typing import List, Optional

from .api import ErreurConfiguration, GanService
from .doublons import detecter_doublons
from .exceptions import ErreurExceptions
from .glossaire import ErreurGlossaire
from .parameters import GanParameters

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field
    FASTAPI_DISPONIBLE = True
except ImportError:  # pragma: no cover
    FASTAPI_DISPONIBLE = False

#: Drapeau de disponibilité des dépendances web (FastAPI/Pydantic) ; s'il est
#: False, :func:`creer_application` lève une RuntimeError explicite.


if FASTAPI_DISPONIBLE:

    class RequeteConversion(BaseModel):
        """Corps d'une requête de conversion (POST /convertir).

        Les champs optionnels écrasent la configuration du service pour la
        durée de sa vie (voir la note de module).
        """

        lignes: List[str] = Field(..., description="Lignes en langage naturel a traiter")
        mode_abrege: Optional[bool] = Field(None, description="True : mode abrégé (non-permissif)")
        separateurs_autorises: Optional[str] = Field(None, description="Séparateurs à préserver (mode abrégé)")
        separateur_abrev: Optional[str] = Field(None, description="Séparateur de jointure des codes courts")
        seuil_doublons: Optional[int] = Field(None, ge=0, description="Seuil de détection des doublons")

    class RequeteConfig(BaseModel):
        """Corps d'une requête de mise à jour de configuration (PUT /config).

        Seules les valeurs non ``None`` sont appliquées (impossible de
        désactiver un paramètre par cette route).
        """

        fichier_gan: Optional[str] = None
        fichier_sortie: Optional[str] = None
        seuil_doublons: Optional[int] = Field(None, ge=0)
        mode_abrege: Optional[bool] = None
        separateurs_autorises: Optional[str] = None
        separateur_abrev: Optional[str] = None
        debug: Optional[bool] = None


def creer_application(service: Optional["GanService"] = None, repertoire_base: str = "."):
    """Fabrique l'application FastAPI (patron Factory : testable sans serveur).

    Args:
        service: service existant à exposer (sinon construit depuis la
            configuration stratiée).
        repertoire_base: racine de résolution des chemins (si ``service`` est None).

    Raises:
        RuntimeError: si FastAPI n'est pas installé.
    """
    if not FASTAPI_DISPONIBLE:
        raise RuntimeError(
            "FastAPI n'est pas installe. Executez : pip install fastapi uvicorn"
        )
    if service is None:
        service = GanService.depuis_configuration(repertoire_base=repertoire_base)

    app = FastAPI(
        title="GAN - Glossaire d'Abreviations Normalisées",
        version="2.0.0",
        description="API standard de conversion de libellés en abréviations ou codes courts.",
    )

    @app.get("/sante")
    def sante():
        """État du service : statut, version du paquet, mode de conversion actif."""
        return {"statut": "ok", "version": app.version, "mode": service.params.mode}

    @app.get("/config")
    def lire_config():
        """Configuration courante, sérialisée (JSON-compatible)."""
        return service.config

    @app.put("/config")
    def ecrire_config(requete: "RequeteConfig"):
        """Mise à jour ponctuelle de paramètres ; 400 si la validation échoue."""
        ecrasements = {c: v for c, v in requete.model_dump().items() if v is not None}
        try:
            service.mettre_a_jour_config(**ecrasements)
        except ErreurConfiguration as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return service.config

    @app.post("/convertir")
    def convertir(requete: "RequeteConversion"):
        """Conversion de lignes JSON ; réponse : mode, nombre de lignes, lignes
        sérialisées et groupes de doublons."""
        ecrasements = {
            c: v for c, v in requete.model_dump().items()
            if c != "lignes" and v is not None
        }
        try:
            if ecrasements:
                service.mettre_a_jour_config(**ecrasements)
            resultat = service.convertir_textes(requete.lignes)
        except (ErreurConfiguration, ErreurGlossaire, ErreurExceptions) as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        return {
            "mode": resultat.mode,
            "nombre_lignes": resultat.nombre_lignes,
            "lignes": [l.vers_dictionnaire(resultat.seuil_doublons) for l in resultat.lignes],
            "doublons": [
                d.vers_dictionnaire()
                for d in detecter_doublons(resultat.lignes, resultat.seuil_doublons)
            ],
        }

    @app.get("/mots-candidats")
    def mots_candidats():
        """Convergence code court -> mots candidats (fonction « reverse »)."""
        try:
            return service.mots_candidats()
        except (ErreurConfiguration, ErreurGlossaire, ErreurExceptions) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return app


def main() -> None:  # pragma: no cover
    """Lancement direct : ``python -m gan.webapi [--port N] [--host H]
    [--repertoire-base R]`` (démarre le serveur uvicorn)."""
    import argparse
    analyseur = argparse.ArgumentParser(prog="gan-webapi")
    analyseur.add_argument("--port", type=int, default=8000)
    analyseur.add_argument("--host", default="127.0.0.1")
    analyseur.add_argument("--repertoire-base", default=".")
    options = analyseur.parse_args()
    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("uvicorn est requis : pip install uvicorn") from exc
    application = creer_application(repertoire_base=options.repertoire_base)
    uvicorn.run(application, host=options.host, port=options.port)


if __name__ == "__main__":  # pragma: no cover
    main()
