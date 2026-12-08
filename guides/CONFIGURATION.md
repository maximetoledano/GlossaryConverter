# Guide de paramétrage et de configuration — GAN

Ce document décrit **tous** les leviers de paramétrage de la solution :
fichiers GAN, exceptions, JSON, ligne de commande, API.

---

## 1. Stratégie de configuration (ordre de priorité croissant)

```
1. Valeurs par défaut (code, src/gan/parameters.py)
2. Fichier JSON           config/gan.json
3. Ligne de commande      python -m gan -c ... -a -p ... -s ... -j ...
4. Appels explicites API  GanService.depuis_configuration(mode_abrege=True, ...)
                           service.mettre_a_jour_config(seuil_doublons=40)
```

La couche la plus spécifique l'emporte. Toute la configuration est validée
(`GanParameters.valider()`) : seuil ≥ 0, séparateur de jointure non vide et
non présent dans les séparateurs autorisés, pas de doublon dans `-p`,
clés inconnues rejetées avec message explicite.

## 2. Fichiers GAN (glossaires d'abréviations normalisées)

### 2.1 Format d'une ligne

```
expression_régulière_candidate=abréviation_code_court_de_substitution
```

- `#` → commentaire jusqu'à la fin de la ligne (y compris en cours de ligne) ;
- lignes vides ignorées ; encodage **UTF-8** (BOM toléré) ;
- le séparateur est le **premier** `=` : l'abréviation peut contenir `=` ;
- une abréviation **vide** (`des=`) signifie **suppression** de la portion ;
- les expressions sont compilées avec `re.IGNORECASE` ;
- **validations** : regex invalide, motif vide ou motif pouvant correspondre à
  la chaîne vide → erreur avec **numéro de ligne** ; motifs dupliqués →
  avertissement (`Glossaire.avertissements()`).

### 2.2 Structuration imposée (cf. document de référence, p.6)

Un fichier GAN se structure **toujours** en 6 blocs, dans cet ordre :

1. **Expressions composites** (`Taxe sur la valeur ajoutée=TVA`)
2. **Expressions composites conflictuelles** (plusieurs blocs possibles)
3. **Mots simples** (`Personne`)
4. **Mots simples conflictuels**
5. **Abréviations usuelles** (`CA` pour « chiffre d'affaires »)
6. **Abréviations usuelles conflictuelles**

Règles internes :

- **ordre alphabétique inversé** au sein de chaque famille (Z puis Y, X… A) ;
- **formes longues avant formes courtes** (`Morales?` avant `Morale`,
  `Bureautique` avant `Bureaux`) ;
- **blocs conflictuels** : les déclarations qui « polluent » les suivantes dans
  l'ordre alphabétique inversé sont intercalées en blocs dédiés. Exemple
  documenté : `Eau` déclaré avant `Bureau` rend « Bureau » impossible à
  convertir (il contient « eau ») → on déclare `Bureautique`, `Bureaux`
  **avant** `Eaux?`.

### 2.3 Conventions par mode

| | Mode permissif (`glossaire.pgan`) | Mode abrégé (`glossaire.npgan`) |
|---|---|---|
| Abréviations | minuscules, majuscule initiale, point final (`Actv.`) | MAJUSCULES (`ACTV`) |
| Texte non reconnu | conservé | supprimé |
| Sortie | texte lisible raccourci | identifiant : codes joints par `-j` |
| Séparateurs structurels | sans objet | `-p` (ex. `/.`) conservés en place |

Deux fichiers GAN distincts sont maintenus : un permissif, un non-permissif.
Le **non-permissif sert de référence** ; le permissif en est déduit (voir
guide de maintenance, § « itération du glossaire »).

### 2.4 Expressions composites en mode abrégé

Les motifs contenant des espaces sont résolus **en premier** sur le texte
complet (avant le parcours mot à mot), puis repris tels quels dans la séquence
de codes : `Taxe sur la valeur ajoutée des ménages` → `TVA-MNG`.

## 3. `config/exceptions.txt` — règles du nettoyeur

Format texte simple (sections entre crochets), listes séparées par virgules,
commentaires `#`, échappements : `\,` (virgule littérale) et `\\` (antislash) :

```ini
[articles_prepositions]
une, un, vers, toutes, tout, tous, tant, sur, sous, ...

[caracteres_speciaux]
[, ], (, ), {, }, <, >, !, ", #, $, %, &, *, +, -, /, \, :, ., \,, ;, =, @, ^, _, |, ~, ', `

[caracteres_accentues]
à, â, ä, é, è, ê, ë, î, ï, ô, ö, ù, û, ü, ç, À, Â, ...
```

| Section | Effet |
|---|---|
| `articles_prepositions` | mots **ignorés/supprimés** dans les deux modes (purement grammaticaux) |
| `caracteres_speciaux` | supprimés de l'entrée **si** `nettoyeur.supprimer_caracteres_speciaux = true` (désactivé par défaut : les abréviations contiennent `.` et `-`) |
| `caracteres_accentues` | normalisés (NFD) avant application du glossaire si `normaliser_accents = true` |

Les listes du fichier sont **fusionnées** avec les valeurs par défaut du code
(comportement modifiable en API : `charger_exceptions(..., fusionner=False)`).

**Protection des abréviations monosyllabiques** : un jeton ponctué comme
`A.` n'est **pas** confondu avec l'article `a` (la ponctuation n'est retirée
que pour les formes dépouillées de plus d'un caractère).

## 4. `config/gan.json` — paramètres par défaut

```json
{
  "fichier_gan": "config/glossaire.pgan",
  "fichier_entree": "work/donnees.txt",
  "fichier_sortie": "work/synthese_conversions_pgan.xlsx",
  "seuil_doublons": 32,
  "mode_abrege": false,
  "separateurs_autorises": "",
  "separateur_abrev": "-",
  "debug": false,
  "fichier_exceptions": "config/exceptions.txt",
  "nettoyeur": { "normaliser_accents": true, "supprimer_caracteres_speciaux": false }
}
```

Toutes les clés sont optionnelles ; une clé inconnue provoque une erreur
explicite (pas d'ignorance silencieuse). `--config ""` désactive le fichier.

## 5. Référence des paramètres

| Paramètre | CLI | Type | Description |
|---|---|---|---|
| `fichier_gan` | `-c` | chemin | Glossaire principal |
| `fichier_entree` | `-i` | chemin | Lignes à traiter (une par ligne, vides ignorées) |
| `fichier_sortie` | `-o` | chemin | Classeur Excel de synthèse |
| `seuil_doublons` | `-s` | int ≥ 0 | Longueur de troncature servant de clé d'identité des libellés ; `0` = comparaison intégrale |
| `mode_abrege` | `-a` | bool | `true` : non-permissif |
| `separateurs_autorises` | `-p` | caractères | Préservés en place en mode abrégé |
| `separateur_abrev` | `-j` | chaîne | Jointure des codes courts |
| `debug` | `-d` | bool | Journalisation DEBUG |
| `nettoyeur.normaliser_accents` | — | bool | Normalisation NFD avant conversion |
| `nettoyeur.supprimer_caracteres_speciaux` | — | bool | Suppression des caractères listés |
| `nettoyeur.articles_prepositions` | — | liste | Via `exceptions.txt` |
| `fichier_log` | `--log` | chemin | Journal fichier (UTF-8) |
| `repertoire_base` | `--repertoire-base` | chemin | Racine de résolution des chemins relatifs |

## 6. Chemins et portabilité

- Les chemins **relatifs** sont résolus par rapport à `--repertoire-base`
  (défaut : racine du projet), indépendamment du répertoire courant ;
- Les chemins **absolus** sont utilisés tels quels ;
- Tous les fichiers sont lus en **UTF-8 (-sig)** : portabilité Windows/Linux
  garantie, y compris pour les journaux ;
- `-c glossaire.pgan` (nom nu) est résolu vers `config/glossaire.pgan` si ce fichier
  existe (confort d'héritage des exemples historiques).
