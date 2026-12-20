# `CISP2` : antécédents codés en CISP2

Fiche du bloc `CISP2`

*Retourne, à partir des antécédents d'un patient, les codes CISP2 correspondant.*

- **Nom à saisir dans `block_type`** : `CISP2`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `category`
- **Dates exposées** : `condition_start_date` → `start_date`, `condition_end_date` → `end_date`
- **Code source** : `requipso.pipes.atcd.CISP2` (paramètres : `CISP2Params`)

## Ce que fait le bloc

Recherche dans les **antécédents** du patient les pathologies correspondant à des codes CISP2 (Classification internationale des soins primaires). Il fonctionne exactement comme [`CIM10`](https://ipsosante.github.io/requipso/latest/blocs/cim10/index.md), avec la terminologie CISP2.

## Données utilisées

| Table                    | Colonnes                                                                                                                      | Rôle                                                         |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| `concept`                | `concept_id`, `concept_code`, `concept_vocabulary`                                                                            | Codes CISP2 (`cisp`) et pathologies ipso (`ipso_pathology`). |
| `concept_relationship`   | `concept_id_1`, `concept_id_2`                                                                                                | Correspondance CISP2 → pathologie ipso.                      |
| `patient_condition`      | `patient_id`, `patient_condition_id`, `patient_observation_id`, `condition_concept_id`, `condition_concept_type`, `discarded` | Pathologies reconnues dans les antécédents.                  |
| `patient_observation`    | `patient_observation_id`, `patient_observation_label`                                                                         | Rubrique du dossier où l'antécédent est écrit.               |
| `patient_condition_date` | `patient_condition_id`, `patient_condition_date`                                                                              | Dates associées à chaque antécédent.                         |

## Détail du calcul

1. Les codes CISP2 qui **commencent par** l'un des codes de `value` sont sélectionnés (`T9` trouve `T90`, `T93`…). La recherche respecte les majuscules.
1. Ils sont traduits en pathologies ipso, puis les antécédents correspondants des patients sont gardés (type `pathology`, rubriques antécédents médicaux, chirurgicaux ou gynécologiques, hors antécédents écartés par le NLP car niés ou hypothétiques : `discarded`).
1. `x` = le code CISP2 ; `agg_func = COUNT(x)` compte les antécédents trouvés.
1. `start_date` / `end_date` = plus ancienne / plus récente date associée à l'antécédent.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                 |
| ---------------------- | -------------------- | -------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | Code CISP2 / Codes CISP2 séparés de '                                |
| `agg_func`             | `COUNT(x)`           | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>=1`               | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name     | block_type | value |
| -------------- | ---------- | ----- |
| `diabete_cisp` | `CISP2`    | `T90` |

| block_name | operator | block_type | value |
| ---------- | -------- | ---------- | ----- |
| `diabete`  |          | `CIM10`    | `E11` |
|            | `OR`     | `CISP2`    | `T90` |

| block_name | block_type | variable_type | value | post_func |
| ---------- | ---------- | ------------- | ----- | --------- |
| `hta_cisp` | `CISP2`    | `boolean`     | \`K86 | K87\`     |

## Points d'attention

Les mêmes que pour [`CIM10`](https://ipsosante.github.io/requipso/latest/blocs/cim10/#points-dattention). Comme chaque pathologie ipso est reliée à la fois à un code CIM10 et à un code CISP2, les deux blocs trouvent souvent les mêmes patients : combinez-les en `OR` pour être exhaustif.
