# `RegexPatientObservation` : recherche dans les observations patient

Fiche du bloc `RegexPatientObservation`

*Retourne les entités extraites des notes d'observations du patient correspondant à la regex ou à la pipe edsnlp spécifiée.*

- **Nom à saisir dans `block_type`** : `RegexPatientObservation`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : aucune (le bloc ne porte pas de date)
- **Code source** : `requipso.pipes.atcd.RegexPatientObservation` (paramètres : `RegexPatientObservationParams`)

## Ce que fait le bloc

Recherche des mots ou expressions dans les **observations patient** du dossier : antécédents médicaux et chirurgicaux, mode de vie, allergies, prévention… Par défaut, il garde les patients ayant au moins une mention, hors négations et hypothèses.

Le fonctionnement des motifs, des pipelines `edsnlp.xxx` et des qualificatifs est décrit dans [Recherche dans le texte libre](https://ipsosante.github.io/requipso/latest/blocs/regex-nlp/index.md).

## Données utilisées

| Table                 | Colonnes                                                                                         |
| --------------------- | ------------------------------------------------------------------------------------------------ |
| `patient_observation` | `patient_id`, `patient_observation_id`, `patient_observation_label`, `patient_observation_value` |

## Détail du calcul

- Seules les observations des rubriques listées dans `patient_observation_label` sont analysées.
- Une ligne par mention trouvée (hors qualificatifs écartés) ; `x` = le texte trouvé.
- Les observations ne sont **pas datées** : ce bloc n'a pas de `start_date` / `end_date`.

Rubriques disponibles pour `patient_observation_label` :

| Rubrique                      | Contenu                                                                                                          | Analysée par défaut |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------- |
| `medical_background_data`     | Antécédents médicaux                                                                                             | Oui                 |
| `chirurgical_background_data` | Antécédents chirurgicaux                                                                                         | Oui                 |
| `lifestyle_data`              | Mode de vie                                                                                                      | Oui                 |
| `allergies_data`              | Allergies                                                                                                        | Oui                 |
| `prevention_data`             | Prévention (vaccins, dépistages)                                                                                 | Oui                 |
| `family_background_data`      | Antécédents familiaux                                                                                            | Non                 |
| `gynecologic_background_data` | Antécédents gynécologiques                                                                                       | Non                 |
| `gynecologic_monitoring_data` | Suivi gynécologique                                                                                              | Non                 |
| `pregnancies_data`            | Grossesses                                                                                                       | Non                 |
| `birth_data`                  | Naissance                                                                                                        | Non                 |
| `smoking_pack_years`          | Paquets-années (voir [`PaquetAnnees`](https://ipsosante.github.io/requipso/latest/blocs/paquet-annees/index.md)) | Non                 |

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                                          |
| ---------------------- | -------------------- | --------------------------------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | regex / Liste de regex / pipe edsnlp (e.g. 'edsnlp.diabetes') à appliquer. (type `list[str]`) |
| `agg_func`             | `COUNT(x)`           | Agrégation des événements par patient (colonne `agg_func`).                                   |
| `post_func`            | `x>=1`               | Transformation finale de la valeur patient (colonne `post_func`).                             |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.                             |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.                                 |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé.                          |

#### Paramètres spécifiques

À renseigner dans la colonne `supplementary_params` sous forme de dictionnaire, par exemple `{"patient_observation_label": ["medical_background_data"]}`.

| Paramètre                   | Type        | Valeur par défaut                                                                                                   | Description (code)                                   |
| --------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `patient_observation_label` | `list[str]` | `["medical_background_data", "lifestyle_data", "allergies_data", "chirurgical_background_data", "prevention_data"]` | Patient observation labels to search through.        |
| `qualifiers`                | `list[str]` | `["negation", "hypothesis"]`                                                                                        | NLP qualifiers to apply (e.g. negation, hypothesis). |

## Exemples

| block_name | block_type                | value                   | supplementary_params |
| ---------- | ------------------------- | ----------------------- | -------------------- |
| `saos`     | `RegexPatientObservation` | \`apnee\\w\* du sommeil | saos\`               |

| block_name      | block_type                | value             |
| --------------- | ------------------------- | ----------------- |
| `diabete_texte` | `RegexPatientObservation` | `edsnlp.diabetes` |

| block_name      | block_type                | value         | supplementary_params |
| --------------- | ------------------------- | ------------- | -------------------- |
| `allergie_peni` | `RegexPatientObservation` | \`penicilline | amoxicilline\`       |

| block_name      | block_type                | variable_type | value            | post_func             | supplementary_params                                                                                  |
| --------------- | ------------------------- | ------------- | ---------------- | --------------------- | ----------------------------------------------------------------------------------------------------- |
| `atcd_fam_sein` | `RegexPatientObservation` | `boolean`     | `cancer du sein` | `COALESCE(x, 0) >= 1` | `{"patient_observation_label": ["family_background_data"], "qualifiers": ["negation", "hypothesis"]}` |

## Points d'attention

- **Pas de `date_sql`** avec ce bloc : les observations n'ont pas de date. Il ne peut pas non plus servir de `reference_date_block`.
- Le bloc ne tient pas compte de la date de référence : il lit l'état actuel du dossier, y compris des informations ajoutées après cette date.
- Pour chercher dans les antécédents familiaux, ajoutez `family_background_data` **et** ne mettez pas `family` dans `qualifiers` (sinon les mentions familiales sont écartées).
- Écrivez les motifs **sans accents**.
- Un `patient_observation_label` seul peut s'écrire comme un texte : `{"patient_observation_label": "lifestyle_data"}`.
