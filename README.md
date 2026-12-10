# GlossaryConverter — Glossaire d'Abréviations Normalisées (GAN)

**GAN** convertit des lignes de texte en langage naturel (nomenclatures,
libellés métiers…) en **libellés abrégés lisibles** (mode *permissif*) ou en
**codes courts identifiants** (mode *abrégé* / non-permissif), à partir de
glossaires d'abréviations normalisées (fichiers `.pgan` / `.npgan`).

- **Version** : 2.0.0 · **Python** ≥ 3.10 · **Licence** : MIT
- **Tests** : 121 (pytest) · **Lint** : ruff à 0 erreur · **Aucune variable d'environnement**

## Exemple

```python
from gan import GanService

service = GanService.depuis_configuration(repertoire_base=".")
resultat = service.convertir_textes(["Activites administratives"])
print(resultat.lignes[0].libelle_brut_sortie)   # "Actv." (permissif) / "ACTV" (abrégé)
```

```bash
python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese.xlsx
python -m gan -a -p "/." -s 0 -c config/glossaire.npgan -i work/donnees.txt -o work/synthese_npgan.xlsx
```

## Arborescence

```
├── config/            # glossaire.pgan, glossaire.npgan, exceptions.txt, gan.json
├── guides/            # documentation (Markdown + Word/Excel/PowerPoint)
├── src/gan/           # paquet Python (CLI, API, REST, moteur de conversion)
├── tests/             # suite pytest (121 cas, voir guides/TESTS.md)
├── work/              # données d'entrée et classeurs de synthèse
├── prompts/            # analyse d'archive (historique)
├── pyproject.toml     # paquet `gan-abreviations`, commande `gan`, pytest, ruff
└── requirements.txt   # dépendances épinglées
```

## Documentation (dossier `guides/`)

| Document | Contenu |
|---|---|
| [`guides/UTILISATION.md`](guides/UTILISATION.md) | Modes, CLI, API programme, API REST, exemples, schéma d'enchaînement |
| [`guides/CONFIGURATION.md`](guides/CONFIGURATION.md) | Fichiers GAN, exceptions.txt, gan.json, stratification à 4 couches |
| [`guides/CONCEPTION.md`](guides/CONCEPTION.md) | Architecture, patterns, algorithmes des deux modes, schémas Mermaid |
| [`guides/MAINTENANCE.md`](guides/MAINTENANCE.md) | Itération du glossaire, diagnostic, qualité logicielle |
| [`guides/TESTS.md`](guides/TESTS.md) | Inventaire des 121 cas de test, modes/options d'appels exercés |
| `guides/Catalogue_tests_GAN.xlsx` | Catalogue bureautique des tests (Synthèse, Catalogue, Fixtures, Modes & options) |
| `guides/Documentation_GAN.docx` | Documentation consolidée (Word) |
| `guides/Presentation_architecture_GAN.pptx` | Synthèse d'architecture (PowerPoint) |
| `guides/Présentation du GAN (PDF/PPTX)` | Document de référence d'origine |

## Démarrage rapide

```bash
pip install -r requirements.txt        # openpyxl (obligatoire), fastapi/uvicorn (REST), pytest
python -m pytest -q                    # 121 tests
python -m gan -c config/glossaire.pgan -i work/donnees.txt -o work/synthese.xlsx
```
