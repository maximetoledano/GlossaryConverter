# Guide d'utilisation — GAN (Glossaire d'Abréviations Normalisées)

Version 2.0.0 · Solution optimisée, paramétrable et testée du programme
`GAN_Convert_Texte_Abrev.py` · Suite de tests : **121 cas** (voir
`guides/TESTS.md`).

> **Bon à savoir** : la solution ne lit **aucune variable d'environnement**.
> Tout le paramétrage provient des quatre couches documentées dans
> `guides/CONFIGURATION.md` (défauts du code < `config/gan.json` < CLI < API).

---

## 1. Principe

La solution convertit des lignes de texte en langage naturel (nomenclatures
externes, libellés métiers…) en :

- **libellés abrégés** (mode **permissif**, défaut) : le texte est raccourci
  par injection d'abréviations prédéfinies, sans toucher au reste
  (`Activités` → `Actv.`) ;
- **codes courts identifiants** (mode **abrégé** / non-permissif, option `-a`) :
  le libellé est intégralement transformé, les éléments non reconnus sont
  supprimés et les codes sont joints par un séparateur
  (`Activités administratives` → `ACTV-ADM`).

Le paramétrage repose sur des fichiers **GAN** : une ligne
`expression_régulière_candidate=abréviation_code_court_de_substitution`,
commentaires `#` acceptés jusqu'en fin de ligne.

## 1.bis Enchaînement des traitements selon le mode d'appel

```mermaid
flowchart TD
    subgraph Appels["Modes d'appel"]
        A["CLI<br/>python -m gan / gan"] --> C
        B["API programme<br/>GanService"] --> C
        D["API REST<br/>FastAPI /convertir"] --> B
    end
    C["GanParameters.charger<br/>stratification à 4 couches + valider()"] --> E["GanService<br/>(journalisation, chargement paresseux)"]
    E --> F{"params.mode_abrege ?"}
    F -- "False : mode permissif" --> G["Convertisseur._convertir_mode_permissif<br/>substitutions séquentielles dans l'ordre du GAN"]
    F -- "True : mode abrégé (-a)" --> H["Convertisseur._convertir_mode_abrege<br/>parcours mot à mot, élimination du non-reconnu"]
    G --> I["Nettoyeur.finaliser<br/>(espaces multiples, trim)"]
    H --> J["_joindre_morceaux<br/>(jointure -j, nettoyages)"]
    I --> K["ResultatConversion"]
    J --> K
    K --> L{"Point d'accès"}
    L -- "CLI (-o)" --> M["ExporteurExcel<br/>3 onglets : Synthese / Doublons / Mots candidats"]
    L -- "API" --> N["convertir_textes / mots_candidats / config"]
    L -- "REST" --> O["JSON : lignes + doublons"]
```

## 2. Installation

```bash
# Prérequis : Python >= 3.10
pip install -r requirements.txt        # openpyxl (obligatoire)
# Optionnel : API REST
pip install fastapi uvicorn
# Optionnel : installation en paquet (fournit la commande `gan`)
pip install -e .
```

Arborescence attendue :

```
<projet>/
├── config/          # fichiers GAN, exceptions.txt, gan.json
├── work/            # fichiers d'entrée et sorties Excel
├── src/gan/         # code source (paquet `gan`)
└── tests/           # suite de tests pytest
```

## 3. Utilisation en ligne de commande (Windows / Linux)

```bash
python -m gan [options]        # Windows et Linux
gan [options]                  # si installé comme paquet
```

### Options (compatibles avec l'origine)

| Option | Longue forme | Rôle | Défaut |
|---|---|---|---|
| `-c` | `--gan` | Fichier de configuration principal (GAN) | `config/glossaire.pgan` (permissif) ou `config/glossaire.npgan` (avec `-a`) |
| `-i` | `--entree` | Dictionnaire de lignes en langage naturel à traiter | `work/donnees.txt` |
| `-o` | `--sortie` | Fichier Excel de sortie | `work/synthese_conversions_<mode>.xlsx` |
| `-s` | `--seuil` | Seuil de détection des doublons (longueur au-delà de laquelle les libellés sont jugés identiques) ; `<= 0` : pas de troncature | `32` |
| `-a` | `--abrege` | Active le mode abrégé (non-permissif) | désactivé |
| `-p` | `--separateurs` | Séparateurs à préserver en mode abrégé (structuration de l'information) | `""` |
| `-j` | `--join` | Séparateur de jointure des codes courts en mode abrégé | `-` |
| `-d` | `--debug` | Mode debug (journalisation détaillée) | désactivé |
| — | `--config` | Fichier JSON de paramètres par défaut (`""` pour désactiver) | `config/gan.json` |
| — | `--repertoire-base` | Répertoire de référence des chemins relatifs | racine du projet |
| — | `--log` | Fichier de journalisation optionnel | — |
| — | `--version` | Version | — |

### Exemples (reprise de « Exemple lancement GAN »)

```bash
# Mode nominal (permissif)
python -m gan -c config/glossaire.pgan
python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese_conversions_pgan.xlsx

# Mode abrégé (non-permissif)
python -m gan -a -p "/.-" -s 0 -c config/glossaire.npgan
python -m gan -a -p "/." -s 250 -c config/glossaire.npgan -i work/donnees_codes_abreges.txt -o work/synthese_conversions_npgan.xlsx
```

**Note Windows (cmd)** : si une variable `PYTHONPATH` existe déjà, préserver
sa valeur : `set PYTHONPATH=src;%PYTHONPATH%`.

### Codes de sortie

| Code | Signification |
|---|---|
| `0` | Succès |
| `2` | Erreur de configuration ou fichier introuvable/illisible |
| `3` | Erreur inattendue |

## 4. Fichier Excel de sortie

Trois onglets (structure conforme au document de référence) :

1. **Synthèse** — chaque ligne lue : texte d'origine, longueur en entrée,
   libellé généré et tronqué (au seuil `-s`), longueur en sortie, libellé brut
   en sortie, mots non-traités.
2. **Doublons** — libellés courts générés jugés identiques (au-delà du seuil
   `-s`), lignes concernées, nombre de doublons.
3. **Mots candidats** — convergence `code court` ↔ ensemble des mots/expressions
   candidats, reconstruite automatiquement depuis les regex du GAN (fonction
   « reverse »). Sert à contrôler la convergence du langage commun.

Les colonnes « Libellé brut » et « Mots non-traités » sont le moyen itératif
pour corriger et enrichir le paramétrage (voir guide de maintenance).

## 5. API programme (Python)

```python
import sys; sys.path.insert(0, "src")   # ou après `pip install -e .`
from gan import GanService

# Mode permissif (défauts + config/gan.json)
service = GanService.depuis_configuration(repertoire_base=".")
resultat = service.convertir_textes(["Taxe sur la valeur ajoutée"])
print(resultat.lignes[0].libelle_brut_sortie)      # "Tva."

# Mode abrégé avec séparateurs structurels
service = GanService.depuis_configuration(
    repertoire_base=".",
    fichier_gan="config/glossaire.npgan",
    mode_abrege=True,
    separateurs_autorises="/.",
    seuil_doublons=0,
)
r = service.convertir_fichier()                     # lit -i, écrit -o
for ligne in r.lignes:
    print(ligne.entree, "->", ligne.libelle_brut_sortie)
```

API de configuration :

```python
service.config                                   # dict complet (JSON-compatible)
service.mettre_a_jour_config(seuil_doublons=40)  # écrasement validé
service.mettre_a_jour_config(mode_abrege=True, fichier_gan="config/glossaire.npgan")
service.mots_candidats()                         # {"ACTV": ["Activite", "Activites"], ...}
```

Raccourci fonctionnel :

```python
from gan import convertir_textes
convertir_textes(["Personne morale"], fichier_gan="config/glossaire.npgan", mode_abrege=True)
```

## 6. API REST (FastAPI, optionnel)

```bash
uvicorn gan.webapi:creer_application --factory --port 8000
# ou
python -m gan.webapi --port 8000
```

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/sante` | État du service, version, mode courant |
| GET | `/config` | Configuration courante (JSON) |
| PUT | `/config` | Mise à jour ponctuelle de paramètres (400 si invalide) |
| POST | `/convertir` | `{"lignes": [...], "separateurs_autorises"?: "/.", "seuil_doublons"?: 0, ...}` → lignes converties + doublons |
| GET | `/mots-candidats` | Convergence code court ↔ mots candidats |

Exemple :

```bash
curl -X POST http://127.0.0.1:8000/convertir -H "Content-Type: application/json" ^
     -d "{\"lignes\": [\"Activites administratives\"]}"
```

Documentation interactive : `http://127.0.0.1:8000/docs`.

## 7. Tests

```bash
python -m pytest -q         # 121 tests : parsing, 2 modes, doublons, Excel, CLI, API, REST
python -m ruff check src tests   # lint : 0 erreur (règles E/F/W/I/UP/B)
```

L'inventaire détaillé de chaque cas de test, avec les modes et options
exercés, figure dans **`guides/TESTS.md`** (et son catalogue bureautique
`guides/Catalogue_tests_GAN.xlsx`).

Voir `guides/CONFIGURATION.md` pour le paramétrage détaillé et
`guides/MAINTENANCE.md` pour la maintenance.

## 8. Notes de comportement

- **Nom du fichier de sortie par défaut** : aligné sur le mode actif
  (`work/synthese_conversions_pgan.xlsx` ou `…npgan.xlsx`) ; un nom
  personnalisé (`-o` ou JSON) est toujours laissé tel quel.
- **API REST *stateful*** : le `GanService` est partagé par toutes les
  requêtes ; les paramètres envoyés sur `/convertir` ou `PUT /config`
  **persistent** pour la vie du processus serveur. Redémarrer le serveur
  revient à la configuration stratiée initiale.
- **Clé JSON `mode`** : tolérée puis ignorée par la stratification (propriété
  dérivée en lecture seule) ; c'est `mode_abrege` qui gouverne le mode.
- **Codes de sortie CLI** : voir le tableau §3 ; argparse utilise également
  le code 2 pour une option invalide.
- **Documentation bureautique** : `guides/Documentation_GAN.docx` (synthèse
  Word), `guides/Catalogue_tests_GAN.xlsx` (catalogue des tests) et
  `guides/Presentation_architecture_GAN.pptx` (synthèse PowerPoint).
