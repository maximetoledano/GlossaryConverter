# Guide de maintenance — GAN v2

Maintenance courante, dépannage, évolution du glossaire et qualité logicielle.

---

## 1. Carte des fichiers à maintenir

| Fichier | Fréquence | Qui |
|---|---|---|
| `config/glossaire.npgan` | Évolution du langage commun (référence) | Métier / référentiel données |
| `config/glossaire.pgan` | Dérivé du npgan (abréviations lisibles) | Métier / référentiel données |
| `config/exceptions.txt` | Cas particuliers (mots grammaticaux, caractères) | Référentiel données |
| `config/gan.json` | Valeurs par défaut du projet | Technique |
| `work/donnees.txt` | Fichier regroupant les lignes de texte à convertir | Utilisateur |
| `src/gan/**` | Évolutions fonctionnelles | Développeur |
| `tests/**` | À étendre à chaque évolution | Développeur |

## 2. Itération du glossaire (boucle d'amélioration continue)

Le classeur Excel de synthèse est l'outil de travail principal :

1. **Lancer** la conversion sur le jeu de données métier ;
2. **Onglet « Synthèse »** :
   - colonne « Mots non-traités » → termes absents du GAN : les **ajouter**
     (bloc concerné : composite / mot simple / abréviation usuelle) ;
   - colonne « Libellé brut en sortie » → déclarations **conflictuelles** ou
     abréviations inadaptées : réordonner / déplacer en bloc conflictuel ;
3. **Onglet « Doublons »** : libellés trop proches → affiner les codes ;
4. **Onglet « Mots candidats »** : contrôler que la convergence
   (plusieurs mots → un même code) est celle attendue ;
5. **Rejouer** jusqu'à stabilisation.

### Règle de convergence inter-glossaires

Le **GAN non-permissif fait foi** (codes courts en majuscules, langage commun
d'entreprise). Le GAN permissif en est **déduit** : même couverture de motifs,
abréviations au format « minuscules, majuscule initiale, point final ».
Tout ajout au npgan doit être répercuté dans le pgan (et inversement, avec
vigilance sur les conventions de sortie).

### Procedure d'ajout d'une entrée

1. Choisir le bloc (1 à 6) selon la nature : composite > simple > abréviation ;
2. Respecter l'**ordre alphabétique inversé** et la règle **forme longue
   avant forme courte** ;
3. Vérifier l'absence de **pollution** : le nouveau motif ne doit pas être
   contenu (insensiblement) dans un mot déjà déclaré, ni contenir la
   sous-chaîne d'un mot traité plus bas (cf. conflit Eau/Bureau) ;
4. Relancer les tests : `python -m pytest -q` ;
5. Contrôler l'onglet « Mots candidats » du résultat.

## 3. Diagnostic des erreurs courantes

| Symptôme | Cause probable | Remède |
|---|---|---|
| `Erreur de configuration ... Fichier GAN introuvable` | chemin relatif résolu depuis `--repertoire-base` | utiliser `config/...` ou chemin absolu |
| `Expression reguliere invalide ... (ligne N)` | regex GAN fautive ligne N | corriger la ligne N du fichier |
| `Expression reguliere pouvant correspondre a la chaine vide` | motif type `a*`, `(x)?` seul | rendre le motif non vide (littéral requis) |
| `Motif duplique` (avertissement) | même motif déclaré deux fois | supprimer la doublon ou assumé (1re déclaration gagne) |
| Code court vide / texte effacé en mode abrégé | abréviation vide non volontaire | vérifier le `=` et l'abréviation |
| Abréviations non reconnues malgré une déclaration | accents : GAN sans accents + `normaliser_accents=false` | remettre `true` (défaut) ou accentuer les regex |
| `ModuleNotFoundError: openpyxl` | dépendance absente | `pip install -r requirements.txt` |
| CLI sous Windows : imports cassés | `set PYTHONPATH=src` écrase la valeur existante | `set PYTHONPATH=src;%PYTHONPATH%` |
| Doublons non détectés | `-s 0` (comparaison intégrale) | utiliser `-s 32` (défaut) |

## 4. Journalisation

- Console : INFO (DEBUG avec `-d`) ;
- Fichier optionnel : `--log work/gan.log` (UTF-8, écrasé à chaque run) ;
- API : `configurer_journalisation(debug, fichier_log, repertoire_log)` ;
- Les avertissements de glossaire (doublons de motifs) sont journalisés en
  WARNING au chargement — les traiter, ils signalent souvent des conflits.

## 5. Qualité logicielle

```bash
python -m pytest -q          # 121 tests — à exécuter à chaque modification
python -m ruff check src tests   # lint : doit rester à 0 erreur (config pyproject.toml)
```

Warning pytest connu et sans impact : `PytestRemovedIn10Warning` émis par le
plugin tiers **anyio** (alias `CallSpec2` déprécié) — il disparaîtra avec
pytest 10 ; il n'est pas émis par le code GAN.

Règles pour les contributions :

- tout correctif de bug est **accompagné d'un test de non-régression** ;
- toute nouvelle option CLI est ajoutée dans `cli.py` (couche courte + longue),
  documentée dans `guides/CONFIGURATION.md` et testée dans `tests/test_cli.py` ;
- les messages d'erreur des exceptions métier indiquent **toujours** le
  fichier et la ligne fautifs quand c'est possible ;
- respect des conventions : UTF-8, `pathlib`, dataclasses, pas de globales
  mutables, typage des signatures.

## 6. Évolutions prévues / extensions naturelles

- **Export CSV/JSON** du résultat (en plus d'Excel) : brancher un exporteur
  supplémentaire sur `ResultatConversion` (même interface que `ExporteurExcel`) ;
- **Glossaires par source externe** (un GAN pgan par jeu de données) :
  instancier un `GanService` par source via l'API ;
- **Dérivation automatique pgan ⇐ npgan** : outil de génération des abréviations
  permissives à partir du npgan (mêmes motifs, abréviations reformatées) ;
- **Service web persistant** : `uvicorn gan.webapi:creer_application --factory`
  derrière un reverse proxy ; ajouter l'authentification au niveau proxy ;
- **Précompilation des motifs** : pour de très gros volumes, regrouper les
  motifs simples en une alternance unique (`|`) triée par priorité —
  l'ordre de déclaration devant être préservé, l'optimisation doit conserver
  la sémantique « premier motif gagnant ».

## 7. Références croisées

- `guides/UTILISATION.md` — modes, CLI, API, REST, exemples ;
- `guides/CONFIGURATION.md` — GAN, exceptions, JSON, paramètres ;
- `guides/CONCEPTION.md` — architecture, patterns, algorithmes ;
- `guides/TESTS.md` — inventaire des 121 cas de test, modes/options exercés ;
- Documents bureautiques : `guides/Catalogue_tests_GAN.xlsx`,
  `guides/Documentation_GAN.docx`, `guides/Presentation_architecture_GAN.pptx` ;
- Document de référence : « Présentation du Glossaire d'Abréviations
  Normalisées (GAN) » (PDF/PPTX).
