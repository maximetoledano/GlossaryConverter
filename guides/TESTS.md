# Guide des tests — GAN (Glossaire d'Abréviations Normalisées)

Ce guide documente **le dossier `tests/`** : organisation, fixtures partagées,
rôle de chaque cas de test et, pour chacun, les **modes et options d'appels
exercés**. Il complète `guides/UTILISATION.md`, `guides/CONFIGURATION.md`,
`guides/CONCEPTION.md` et `guides/MAINTENANCE.md`.

---

## 1. Panorama de la suite

| Indicateur | Valeur |
|---|---|
| Nombre de tests | **121** (vérifié : `python -m pytest -q` → « 121 passed ») |
| Framework | pytest ≥ 7.4 (suite passée avec pytest 9.2) |
| Configuration | `pyproject.toml` → `[tool.pytest.ini_options]` : `testpaths = ["tests"]`, `pythonpath = ["src"]`, `addopts = "-ra"` |
| Dépendances de test | `pytest`, `httpx` (API REST), `openpyxl` (Excel), optionnellement `fastapi`/`uvicorn` |
| Warning connu | `PytestRemovedIn10Warning` émis par le plugin tiers **anyio** (aucun lien avec le code GAN) |

Commandes usuelles :

```bash
python -m pytest -q                 # suite complète (121 tests)
python -m pytest -q tests/test_cli.py          # un fichier
python -m pytest -q -k "abrege"               # sous-ensemble par mot-clé
python -m pytest -q -k "doublons or seuil"    # sélection multiple
python -m pytest --collect -q       # inventaire des cas sans exécution
```

La résolution des imports (`src/gan`) est assurée de deux façons complémentaires :
par `pythonpath = ["src"]` (pytest) et par l'insertion explicite de la racine
`src` dans `sys.path` au sommet de `tests/conftest.py` — la suite fonctionne
**sans installation préalable** du paquet.

## 2. `tests/conftest.py` — briques partagées

Deux **mini-glossaires** écrits dans `tmp_path` respectent la structuration
documentée (ordre alphabétique inversé, expressions composites d'abord,
blocs conflictuels) :

- `GAN_PERMISSIF_MINI` : abréviations lisibles (`Actv.`, `Mng.`, `Srv.`,
  `Pers.`…) ; contient le couple conflictuel `Bureautique`/`Bureaux` déclaré
  **avant** `Eaux?` ;
- `GAN_ABREGE_MINI` : codes courts en majuscules (`ACTV`, `MNG`, `PRS`…) ;
  même topology que le permissif, seule la convention de sortie change.

| Fixture | Portée | Contenu |
|---|---|---|
| `chemin_gan_permissif` | fonction | Écrit `mini.pgan` dans `tmp_path`, renvoie son `Path`. |
| `chemin_gan_abrege` | fonction | Écrit `mini.npgan` dans `tmp_path`, renvoie son `Path`. |
| `chemin_exceptions` | fonction | Écrit un `exceptions.txt` **vide** : les valeurs par défaut du code (`ARTICLES_PREPOSITIONS_DEFAUT`, etc.) s'appliquent sans fusion. |
| `params_permissif` | fonction | `GanParameters` validé : mode permissif, `seuil_doublons=32`, `separateur_abrev="-"`, `separateurs_autorises=""`. |
| `params_abrege` | fonction | `GanParameters` validé : `mode_abrege=True`, `seuil_doublons=0` (comparaison intégrale), `separateurs_autorises="/."`. |

Fixtures locales complètent le dispositif : `service` (GanService permissif,
dans `test_api.py` et `test_excel.py`), `convertisseur` (moteur du mode
concerné, dans `test_convertisseur_*.py`), `nettoyeur` (valeurs par défaut,
dans `test_nettoyeur.py`), `client` (TestClient FastAPI, dans
`test_webapi.py`).

## 3. Inventaire des cas de test, par fichier

Chaque ligne indique le rôle du cas et les **modes/options d'appels exercés**.

### 3.1 `test_parameters.py` — 15 tests (couche configuration)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_defauts_sans_fichier_json` | Valeurs par défaut du code (couche 1) | `fichier_config_json=None` ; mode permissif, `-s 32`, `-j -` |
| `test_chargement_json` | Chargement de la couche JSON | Clés directes + bloc `nettoyeur` de `gan.json` |
| `test_ecrasements_prioritaires_sur_json` | Priorité de la couche 4 sur la couche 2 | Écrasements API > JSON |
| `test_cle_inconnue_rejetee` | Rejet explicite des clés inconnues | `ValueError` (pas d'ignorance silencieuse) |
| `test_validation_seuil_negatif` | Règle `seuil_doublons >= 0` | Option `-s` |
| `test_validation_separateur_vide` | Règle `separateur_abrev` non vide | Option `-j` |
| `test_validation_separateur_abrev_present_dans_autorises` | Le séparateur de jointure ne peut figurer dans `-p` | Options `-j` + `-p` |
| `test_validation_separateurs_autorises_doublons` | Pas de doublon de caractères dans `-p` | Option `-p` |
| `test_resolution_chemins_relatifs_et_absolus` | Résolution `--repertoire-base` ; chemins absolus conservés | Option `--repertoire-base` |
| `test_defauts_mode_sortie` | Nom de sortie aligné sur le mode actif | Mode permissif ↔ abrégé |
| `test_defauts_mode_sortie_normalise_les_deux_suffixes` | **Régression** : le nom hérité du JSON (`…npgan.xlsx`) est réaligné dans les deux sens ; nom personnalisé préservé | `mode_abrege` False/True |
| `test_copie_avec_ecrasement` | `copie()` indépendant, revalidé | Écrasements API |
| `test_copie_parametre_inconnu` | `copie()` rejette une clé inconnue | — |
| `test_aller_retour_serialisation` | `vers_dictionnaire` ⇄ `depuis_dictionnaire` | Sérialisation REST/diagnostics |
| `test_nettoyeur_parametres_defaut` | Listes par défaut du nettoyeur | `exceptions.txt` vide (défauts du code) |

### 3.2 `test_glossaire.py` — 14 tests (parsing et validation GAN)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_depuis_texte_compte_les_entrees` | Parsing `motif=abréviation`, ordre préservé | Les deux modes (texte brut) |
| `test_commentaire_en_fin_de_ligne_ignore` | Commentaires « # » | Les deux modes |
| `test_abreviation_vide_autorise_suppression` | Abréviation vide = suppression de la portion | Mode permissif (ponctuateurs) |
| `test_separateur_manquant_leve_erreur_avec_ligne` | `ErreurGlossaire` localisée (n° ligne + chemin) | — |
| `test_motif_vide_leve_erreur` | Motif vide rejeté | — |
| `test_regex_invalide_leve_erreur_avec_ligne` | Regex fautive rejetée avec son n° de ligne | — |
| `test_motif_correspondant_a_vide_rejete` | Motif type `a*` (cascade de substitutions) rejeté | — |
| `test_regex_compensee_insensible_a_la_casse` | Compilation `re.IGNORECASE` | — |
| `test_fichier_introuvable` | `Glossaire.charger` sur fichier absent | Option `-c` |
| `test_chargement_fichier_avec_bom` | Tolérance BOM UTF-8 (Windows) | Portabilité |
| `test_ordre_de_declaration_preserve` | Ordre = ordre d'arbitrage des conflits | Les deux modes |
| `test_avertissements_motif_duplique` | Diagnostic des doublons de motifs | — |
| `test_mots_candidats_groupee_par_abreviation` | Convergence mots candidats par code | Fonction « reverse » |
| `test_entree_glossaire_est_imuable` | `EntreeGlossaire` figée (`FrozenInstanceError`) | — |

### 3.3 `test_nettoyeur.py` — 13 tests (normalisation)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_normaliser_accents_enleves_diactritiques` | Normalisation NFD | `normaliser_accents=True` |
| `test_preparer_normalise_les_accents` | `preparer()` avant glossaire | Mode par défaut |
| `test_preparer_sans_normalisation_des_accents` | Drapeau `normaliser_accents=False` | JSON `nettoyeur` |
| `test_caracteres_speciaux_non_supprimes_quand_desactive` | Drapeau `supprimer_caracteres_speciaux=False` | JSON `nettoyeur` |
| `test_separateurs_autorises_proteges_malgre_la_suppression` | Les caractères `-p` ne sont jamais rasterisés | Option `-p` |
| `test_caracteres_speciaux_supprimes_si_active` | Suppression des caractères listés | `exceptions.txt` + JSON |
| `test_elision_conservee_ou_supprimee_selon_le_drapeau` | L'apostrophe d'élision suit le drapeau | `supprimer_caracteres_speciaux` |
| `test_est_mot_grammatical_articles` | Articles/prépositions reconnus | `[articles_prepositions]` |
| `test_est_mot_grammatical_insensible_a_la_casse` | Casse des mots grammaticaux | — |
| `test_protection_des_abreviations_monosyllabiques` | « A. »/« L. » non confondus avec « a »/« l' » | — |
| `test_mots_non_grammaticaux` | Les mots à sens ne sont pas grammaticaux | — |
| `test_est_mot_vide` | Vide / espaces / grammatical | — |
| `test_finaliser_reduit_les_espaces` | Espaces multiples réduits, trim | Mode permissif |

### 3.4 `test_convertisseur_permissif.py` — 12 tests (mode permissif)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_exemple_documente_pdf` | Exemple du PDF p.10 (raccourcissements + mots grammaticaux) | Mode permissif |
| `test_expression_composite_permissive` | « Taxe sur la valeur ajoutée » → TVA | Mode permissif |
| `test_composite_chiffre_affaires_protegee` | « Chiffre d'affaires » → CA | Mode permissif |
| `test_abreviation_monosyllabique_non_supprimee` | « CA » ≠ article « a » | Mode permissif |
| `test_mots_non_reconnus_conserves` | Le non-reconnu subsiste (spécificité du mode) | Mode permissif |
| `test_mots_non_traites_signales` | Colonne « Mots non-traités » alimentée | Mode permissif |
| `test_espaces_multiples_reduits` | `finaliser()` : « Actv. Mng. » | Mode permissif |
| `test_conjugaisons_via_groupe_optionnel` | Toutes les flexions de `Personne(l(le)?)?s?` | Mode permissif |
| `test_conflit_eau_bureau_resolu_par_bloc_conflictuel` | Arbitrage par l'ordre de déclaration | Mode permissif |
| `test_accents_normalises_avant_substitution` | NFD préalable au matching | `normaliser_accents` |
| `test_troncature_au_seuil` | `libelle_tronque` ; seuil 0 = intégral | Option `-s` |
| `test_conversion_de_liste` | `convertir()` par liste, mode « permissif » | Mode permissif |

### 3.5 `test_convertisseur_abrege.py` — 16 tests (mode abrégé)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_codes_joints_par_le_separateur_defaut` | Jointure « - » par défaut | Mode abrégé (`-a`, `-j`) |
| `test_elements_non_reconnus_supprimes` | Élimination du non-reconnu + remontée | Mode abrégé |
| `test_non_reconnu_entre_deux_mots_reconnus` | Un élément inconnu intercalé ne décale pas la jointure | Mode abrégé |
| `test_separateur_structurel_conserve_en_place` | `-p "/."` préservé en place | Option `-p` |
| `test_separateur_structurel_slash` | « / » comme séparateur structurel | Option `-p` |
| `test_separateur_de_jointure_personnalise` | Jointure « _ » | Option `-j` |
| `test_separateur_jointure_point` | `-j` interdit dans `-p` (validation) | Options `-j` + `-p` |
| `test_expression_composite_multi_mots` | Composite → TVA | Mode abrégé |
| `test_composite_suivie_de_mot_simple` | TVA-MNG | Mode abrégé |
| `test_composite_chiffre_affaires` | « Chiffre d'affaires » → CA | Mode abrégé |
| `test_conflit_eau_bureau_en_mode_abrege` | BUR / EAU arbitrés par l'ordre | Mode abrégé |
| `test_conjugaisons_groupe_optionnel` | PRS pour personnel/personnes | Mode abrégé |
| `test_mots_grammaticaux_ignores` | Articles/prépositions ignorés | Les deux modes |
| `test_aucun_element_non_reconu_ne_subsiste` | Propriété documentée du mode abrégé | Mode abrégé |
| `test_resultat_mode_et_seuil` | `ResultatConversion.mode == "abrege"` | Mode abrégé |
| `test_exemple_documente_pdf_p11` | **Reproduction de l'exemple complet du PDF p.11** avec le vrai `config/glossaire.npgan` + `config/exceptions.txt` | Mode abrégé, `-p "/."`, `-s 0` |

### 3.6 `test_doublons.py` — 5 tests

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_aucun_doublon` | Liste vide si aucun libellé partagé | Option `-s 0` |
| `test_doublons_identiques` | Regroupement + `nombre` + ordre des entrées | Option `-s 0` |
| `test_seuil_tronque_regroupe_les_prefisses_communs` | La clé tronquée au seuil rend des libellés distincts identiques | Option `-s 32` vs `-s 0` |
| `test_tri_par_nombre_de_doubletons` | Tri décroissant par fréquence | Les deux modes |
| `test_serialisation` | `Doublon.vers_dictionnaire` (3 clés) | API REST |

### 3.7 `test_excel.py` — 7 tests

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_generation_fichier` | Classeur créé, non vide | Mode permissif |
| `test_trois_onglets_et_entetes` | Onglets « Synthese », « Doublons », « Mots candidats » + en-têtes contractuels | Mode permissif |
| `test_contenu_onglet_synthese` | Textes, longueurs, troncature au seuil, mots non-traités | Option `-s` |
| `test_onglet_doublons_rempli` | Groupes + nombre | Option `-s 32` |
| `test_onglet_mots_candidats_trie_et_convergent` | Tri et convergence par code | Fonction « reverse » |
| `test_repertoire_cree_automatiquement` | Création automatique du répertoire | — |
| `test_convertir_fichier_genere_excel` | Pipeline complet `-i` → conversion → `-o` | Mode permissif |

### 3.8 `test_api.py` — 12 tests (façade programme)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_conversion_de_textes` | Conversion de 2 lignes via la façade | Mode permissif |
| `test_conversion_serialisable` | Les 6 clés de `LigneConversion.vers_dictionnaire` | — |
| `test_config_exposee_et_serialisable` | `service.config` (mode, seuil, nettoyeur) | — |
| `test_mise_a_jour_config_bascule_le_mode` | `-j` vide rejeté (`ErreurConfiguration`) | Option `-j` |
| `test_mise_a_jour_config_parametre_inconnu` | Clé inconnue rejetée | — |
| `test_mise_a_jour_seuil_valide` | Écrasement `-s` validé | Option `-s` |
| `test_mots_candidats_via_api` | Convergence via la façade | Fonction « reverse » |
| `test_convertir_fichier_entree_introuvable` | `-i` absent → `ErreurConfiguration` | Option `-i` |
| `test_convertir_fichier_complet` | Pipeline `-i` → Excel `-o` | Mode permissif |
| `test_depuis_configuration_avec_ecrasements` | Écrasements > défauts | Couches 1→4 |
| `test_raccourci_fonctionnel_avec_erreur` | `convertir_textes()` enveloppe les erreurs | — |
| `test_rechargement_apres_changement_de_glossaire` | Bascule permissif → abrégé à chaud (`recharger()`) | **Les deux modes** |

### 3.9 `test_cli.py` — 10 tests (ligne de commande)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_version` | `--version` → code 0 | Option `--version` |
| `test_aide` | `-h` → code 0 | Option `-h` |
| `test_options_courtes_d_orige_parsees` | Parsing conjoint de **toutes** les options courtes | `-c -i -o -s -a -p -j -d` |
| `test_execution_complete_mode_permissif` | Exécution complète, code 0, Excel produit | Mode permissif, `--config ""`, `--repertoire-base` |
| `test_execution_complete_mode_abrege` | Exécution complète, code 0 | Mode abrégé, `-a -p "/." -s 0`, `--config ""` |
| `test_gan_introuvable_retourne_code_2` | Code de sortie 2 | Option `-c` |
| `test_entree_introuvable_retourne_code_2` | Code de sortie 2 | Option `-i` |
| `test_mode_abrege_sans_c_utilise_npgan_par_defaut` | Sans `-c`, `-a` utilise `config/glossaire.npgan` | Défauts dépendants du mode |
| `test_debug_active` | Journalisation détaillée, code 0 | Option `-d` |
| `test_version_constante` | Format de `VERSION` | — |

### 3.10 `test_webapi.py` — 8 tests (API REST, ignorés si fastapi/httpx absents)

| Cas | Rôle | Modes / options exercés |
|---|---|---|
| `test_sante` | `GET /sante` : statut, version, mode | Mode permissif |
| `test_lecture_config` | `GET /config` | — |
| `test_conversion_de_lignes` | `POST /convertir` : 2 lignes → Actv. | Mode permissif |
| `test_conversion_avec_options_mode_abrege` | `POST /convertir` avec options ponctuelles | Options de requête |
| `test_mise_a_jour_config` | `PUT /config` paramètre valide | Option `-s` |
| `test_mise_a_jour_config_invalide` | `PUT /config` → HTTP 400 | Option `-j` vide |
| `test_mots_candidats` | `GET /mots-candidats` | Fonction « reverse » |
| `test_erreur_configuration_sur_conversion` | Glossaire absent → HTTP 400 | Option `-c` |

## 4. Matrice de couverture des options d'appel

| Option / levier | Exercée par |
|---|---|
| Mode **permissif** (défaut) | `test_convertisseur_permissif.py` (12), `test_api.py`, `test_excel.py`, `test_webapi.py` |
| Mode **abrégé** (`-a` / `mode_abrege=True`) | `test_convertisseur_abrege.py` (16), `test_cli.py`, `test_api.py` (bascule à chaud) |
| `-c` / `fichier_gan` | `test_glossaire.py`, `test_cli.py`, `test_webapi.py`, `test_api.py` |
| `-i` / `fichier_entree` | `test_cli.py`, `test_api.py`, `test_excel.py` |
| `-o` / `fichier_sortie` | `test_cli.py`, `test_excel.py`, `test_parameters.py` (défauts par mode) |
| `-s` / `seuil_doublons` | `test_doublons.py`, `test_convertisseur_permissif.py`, `test_parameters.py`, `test_cli.py`, `test_webapi.py` |
| `-p` / `separateurs_autorises` | `test_convertisseur_abrege.py`, `test_nettoyeur.py`, `test_parameters.py`, `test_cli.py` |
| `-j` / `separateur_abrev` | `test_convertisseur_abrege.py`, `test_parameters.py`, `test_api.py`, `test_webapi.py` |
| `-d` / `debug` | `test_cli.py` |
| `--config ""` (JSON désactivé) | `test_cli.py`, `test_parameters.py` |
| `--repertoire-base` | `test_cli.py`, `test_parameters.py` |
| `exceptions.txt` | `conftest.py` (fichier vide → défauts du code) ; cas de fusion documentés dans `test_parameters.py` |
| Bascule entre modes à chaud | `test_api.py::test_rechargement_apres_changement_de_glossaire` |

## 5. Conventions de la suite

- Chaque fichier de test porte une **docstring de module** décrivant sa portée ;
  chaque cas de test porte une **docstring d'une ligne** (rôle + options).
- Un correctif de bug est **toujours** accompagné d'un test de non-régression
  (règle du projet ; voir `test_defauts_mode_sortie_normalise_les_deux_suffixes`).
- Les tests n'écrivent que dans `tmp_path` (aucun état résiduel), à l'exception
  de `test_mode_abrege_sans_c_utilise_npgan_par_defaut` qui utilise le vrai
  `config/` et `work/` du projet puis nettoie le fichier produit.
- L'ensemble de la suite est vérifié en lint : `python -m ruff check src tests`
  doit rester strictement vide (configuration `pyproject.toml`, règles
  E/F/W/I/UP/B).

## 6. Références croisées

- `guides/UTILISATION.md` — modes, CLI, API, REST ;
- `guides/CONFIGURATION.md` — fichiers GAN, exceptions, JSON, paramètres ;
- `guides/CONCEPTION.md` — architecture, algorithmes des deux modes ;
- `guides/MAINTENANCE.md` — itération du glossaire, diagnostic ;
- `guides/Catalogue_tests_GAN.xlsx` — catalogue bureautique du présent guide
  (onglets : Synthèse, Catalogue, Fixtures, Modes & options).
