# Guide de conception — GAN v2

Architecture, patterns et choix techniques de la version optimisée.

---

## 1. Objectifs de la refonte

| Contrainte d'origine | Réponse de conception |
|---|---|
| Algorithme à préserver | Substitutions séquentielles dans l'ordre du GAN (permissif) ; parcours mot à mot, premier motif gagnant (abrégé) |
| Script monolithique, globales | Paquet `src/gan` modulaire, injection de dépendances |
| Pas de tests | Suite pytest (118 tests) |
| Paramétrage codé en dur / implicite | Stratégie 4 couches : défauts < JSON < CLI < API |
| Pas d'API | Façade `GanService` + API REST FastAPI optionnelle |
| Encodages fragiles | UTF-8 (-sig) systématique, `pathlib` |

## 2. Arborescence et responsabilités

```
src/gan/
├── __init__.py        # API publique (exportations, __version__)
├── __main__.py        # python -m gan
├── parameters.py      # GanParameters / NettoyeurParameters (dataclasses),
│                      #   stratification JSON/CLI/API, validation
├── glossaire.py       # Lecture/validation des fichiers GAN, EntreeGlossaire,
│                      #   avertissements, point d'entrée mots_candidats()
├── mots_candidats.py  # Mini-analyseur récursif borné : regex -> mots concrets
├── exceptions.py      # Parser du fichier exceptions.txt (format section/liste)
├── nettoyeur.py       # Normalisation accents, mots grammaticaux, espaces
├── convertisseur.py   # MOTEUR : LigneConversion, ResultatConversion,
│                      #   Convertisseur (2 stratégies : permissif / abrégé)
├── doublons.py        # Doublon, detecter_doublons (clé = libellé tronqué au seuil)
├── excel_export.py    # ExporteurExcel : 3 onglets, mise en forme openpyxl
├── api.py             # GanService (façade), convertir_textes (raccourci)
├── webapi.py          # API REST FastAPI (factory, modèles Pydantic module-level)
├── cli.py             # argparse : options courtes d'origine + longues
└── logging_setup.py   # logging standard (console + fichier UTF-8)
```

## 3. Patterns de conception utilisés

- **Injection de dépendances** : `Convertisseur(glossaire, params, nettoyeur)` —
  plus d'accès aux globales ; chaque composant est testable isolément.
- **Façade** : `GanService` encapsule le chargement (glossaire + exceptions),
  la conversion, l'export et la configuration.
- **Factory** : `creer_application()` (FastAPI) et `GanService.depuis_configuration()`.
- **Dataclasses** : `GanParameters`, `EntreeGlossaire`, `LigneConversion`,
  `Doublon` — états explicites, sérialisables (`vers_dictionnaire()`).
- **Strategy (de facto)** : les deux modes de conversion partagent le
  préprocessing (`Nettoyeur.preparer`) et divergent dans
  `_convertir_mode_permissif` / `_convertir_mode_abrege`.
- **Objet de valeur** : `LigneConversion` (résultat immuable par ligne).
- **Exceptions métier hiérarchisées** : `ErreurGlossaire`, `ErreurExceptions`,
  `ErreurConfiguration` — messages localisés (n° de ligne, chemin).

## 4. Algorithme de conversion (préservé de l'origine)

### 4.1 Mode permissif

```
texte -> preparer() [normalisation accents, caractères spéciaux]
      -> pour chaque entrée du GAN, dans l'ordre de déclaration :
             texte = regex.sub(abréviation, texte)
      -> suppression des mots grammaticaux (articles/prépositions)
      -> finaliser() [réduction des espaces, trim]
```

L'ordre de déclaration du GAN **est** l'ordre d'arbitrage des conflits
(blocs conflictuels). Les abréviations vides suppriment la portion.

### 4.2 Mode abrégé (non-permissif)

```
texte -> preparer()
      -> résolution des expressions composites (motifs à espaces) :
         chaque correspondance est balisée par des marqueurs internes
      -> parcours caractère par caractère :
           espace           -> marque un séparateur "-j" en attente
           séparateur -p    -> émis tel quel, remplace l'espace en attente
           sinon            -> accumulation du mot en cours
      -> chaque mot : extraction séquentielle des codes (1er motif du GAN
         gagnant, via search), les portions non reconnues sont éliminées
         et remontées dans "mots non-traités"
      -> jointure des codes par -j, nettoyages (doublons/extrémités)
```

Propriété garantie par le document de référence : **aucun élément non reconnu
ne subsiste** en sortie ; les séparateurs structurels `-p` matérialisent la
composition de l'information (`ACTV-ADM.OTR-ACTV.STN-STE`).

### 4.3 Détection des doublons

Clé d'identité = libellé de sortie **tronqué au seuil** `-s` : « longueur
au-delà de laquelle les chaînes obtenues après traitement sont jugées comme
identiques » (cf. PDF p.9/p.14). `seuil <= 0` : comparaison intégrale.

## 5. Reconstitution des mots candidats (« reverse »)

`mots_candidats.analyser_pattern` est un mini-analyseur récursif **borné**
(profondeur max 60) qui développe :

- optionnalités de caractères (`s?`),
- groupes optionnels y compris imbriqués (`(l(le)?)?`),
- alternances (`(f|me)?`),
- classes de caractères et échappements (conservés/nettoyés).

Il reproduit exactement l'exemple documenté :
`Personne(l(le)?)?s?` → {personne, personnes, personnel, personnels,
personnelle, personnelles}. Limite assumée : `*`, `+`, `{n,m}` ne sont pas
étendus (conservés tels quels, génération indicative).

## 6. Gestion des erreurs et journalisation

- Erreurs de configuration/fichiers → messages explicites, code de sortie `2` ;
- regex GAN invalides → `ErreurGlossaire` avec n° de ligne et chemin ;
- motifs danger (correspondance vide) → rejetés au chargement ;
- `logging` standard : console INFO/DEBUG + fichier optionnel UTF-8 ;
- JSON : tous les résultats sont sérialisables (`vers_dictionnaire()`).

## 7. Portée non couverte par l'API REST (volontaire)

L'API REST expose la conversion de textes et la configuration. Le traitement
de fichiers entrants/sortants Excel reste du domaine de la CLI (écriture de
fichiers sur le serveur = surface d'attaque à encadrer ; à encapsuler
ultimement en service de fichiers si besoin).
