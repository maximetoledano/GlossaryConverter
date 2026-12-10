# Guide de conception — GAN v2

Architecture, patterns et choix techniques de la version optimisée.

---

## 1. Objectifs de la refonte

| Contrainte d'origine | Réponse de conception |
|---|---|
| Algorithme à préserver | Substitutions séquentielles dans l'ordre du GAN (permissif) ; parcours mot à mot, premier motif gagnant (abrégé) |
| Script monolithique, globales | Paquet `src/gan` modulaire, injection de dépendances |
| Pas de tests | Suite pytest (**121 tests**, inventaire complet dans `guides/TESTS.md`) |
| Paramétrage codé en dur / implicite | Stratégie 4 couches : défauts < JSON < CLI < API |
| Pas d'API | Façade `GanService` + API REST FastAPI optionnelle |
| Encodages fragiles | UTF-8 (-sig) systématique, `pathlib` |
| Pas de variable d'environnement | Aucun `os.environ`/`getenv` n'est lu : la configuration est entièrement stratiée (voir `guides/CONFIGURATION.md`) |
| Lint non maîtrisé | `python -m ruff check src tests` : **0 erreur** (règles E/F/W/I/UP/B, `pyproject.toml`) |

## 1.bis Schéma d'architecture des modules

```mermaid
flowchart TB
    subgraph CoucheAppels["Couche d'appel"]
        CLI["cli.py<br/>argparse : -c -i -o -s -a -p -j -d<br/>+ options longues"]
        REST["webapi.py<br/>FastAPI (optionnel)<br/>/sante /config /convertir /mots-candidats"]
        PUB["__init__.py<br/>API publique du paquet"]
    end
    subgraph CoucheFacade["Façade"]
        SVC["api.py<br/>GanService + ErreurConfiguration<br/>+ convertir_textes()"]
    end
    subgraph CoucheConfig["Configuration"]
        PAR["parameters.py<br/>GanParameters / NettoyeurParameters<br/>stratification 4 couches + valider()"]
        EXC["exceptions.py<br/>parser exceptions.txt"]
        LOG["logging_setup.py<br/>logging console + fichier UTF-8"]
    end
    subgraph CoucheMoteur["Moteur de conversion"]
        CVT["convertisseur.py<br/>Convertisseur, LigneConversion,<br/>ResultatConversion"]
        GLO["glossaire.py<br/>Glossaire, EntreeGlossaire,<br/>ErreurGlossaire"]
        NET["nettoyeur.py<br/>Nettoyeur (NFD, caractères,<br/>mots grammaticaux)"]
        MCS["mots_candidats.py<br/>analyser_pattern (« reverse »)"]
        DOU["doublons.py<br/>detecter_doublons (clé = libellé tronqué)"]
        XLS["excel_export.py<br/>ExporteurExcel (3 onglets)"]
    end
    CLI --> SVC
    REST --> SVC
    PUB --> SVC
    SVC --> PAR
    SVC --> LOG
    SVC --> CVT
    CVT --> GLO
    CVT --> NET
    CVT --> DOU
    GLO --> MCS
    PAR --> EXC
    XLS --> DOU
    XLS --> GLO
```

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

### 4.0 Arbre de décision selon les options d'appel

```mermaid
flowchart TD
    DEBUT["Ligne en langage naturel<br/>(work/donnees.txt, API, REST)"] --> PREP["Nettoyeur.preparer()<br/>accents NFD + caractères spéciaux (-p protégés)"]
    PREP --> MODE{"mode_abrege ?<br/>(CLI -a / API / REST)"}
    MODE -- "non : permissif" --> SEQ["Substitution séquentielle de TOUTES les entrées du GAN<br/>dans l'ordre de déclaration"]
    SEQ --> GRAM["_supprimer_mots_grammaticaux<br/>([articles_prepositions])"]
    GRAM --> FIN1["Nettoyeur.finaliser()<br/>(espaces, trim)"]
    FIN1 --> NT1["_detecter_mots_non_traites<br/>(colonne « Mots non-traités »)"]
    MODE -- "oui : abrégé (-a)" --> COMP["_resoudre_expressions_composites<br/>(motifs à espaces, balisés \x01…\x02)"]
    COMP --> PARC["Parcours caractère par caractère :<br/>espace -> jointure -j en attente ;<br/>séparateur -p -> émis en place ;<br/>mot -> _extraire_codes (1er motif gagnant)"]
    PARC --> ELIM["Élimination du non-reconnu<br/>+ remontée en mots non-traités"]
    ELIM --> JOIN["_joindre_morceaux : jointure -j,<br/>doublons/extrémités nettoyés"]
    NT1 --> RES["ResultatConversion"]
    JOIN --> RES
    RES --> DOU["detecter_doublons : clé = libellé tronqué au seuil -s"]
    RES --> XLSX["ExporteurExcel : Synthese / Doublons / Mots candidats"]
```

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
- JSON : tous les résultats sont sérialisables (`vers_dictionnaire()`) ;
- API REST : erreurs métier enveloppées en HTTP 400 (404 pour un fichier
  manquant), avec chaînage d'exceptions (`raise … from exc`, règle B904) ;
- **aucune variable d'environnement** n'est lue par la solution ;
- lint `ruff` maintenu strictement à 0 erreur (`pyproject.toml`).

## 6.bis Correction appliquée (v2.0.0)

`GanParameters.appliquer_defauts_mode()` réaligne désormais le nom du
fichier de sortie par défaut sur le mode actif **dans les deux sens**
(`synthese_conversions_pgan.xlsx` ⇄ `…npgan.xlsx`) : auparavant, un nom
hérité du JSON (`…npgan.xlsx`) n'était pas réaligné en mode permissif,
contrairement au comportement documenté. Un test de non-régression
(`test_defauts_mode_sortie_normalise_les_deux_suffixes`) verrouille ce
comportement ; la comparaison sémantique de chemins (`Path`) rend le test
portable Windows/Linux.

## 7. Portée non couverte par l'API REST (volontaire)

L'API REST expose la conversion de textes et la configuration. Le traitement
de fichiers entrants/sortants Excel reste du domaine de la CLI (écriture de
fichiers sur le serveur = surface d'attaque à encadrer ; à encapsuler
ultimement en service de fichiers si besoin).
