# `CIM10` : antécédents codés en CIM10

Fiche du bloc `CIM10`

*Retourne, à partir des antécédents d'un patient, les codes CIM10 correspondant.*

- **Nom à saisir dans `block_type`** : `CIM10`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `category`
- **Dates exposées** : `condition_start_date` → `start_date`, `condition_end_date` → `end_date`
- **Code source** : `requipso.pipes.atcd.CIM10` (paramètres : `CIM10Params`)

## Ce que fait le bloc

Recherche dans les **antécédents** du patient les pathologies correspondant à des codes CIM10. Par défaut, il garde les patients ayant au moins un de ces antécédents.

## Données utilisées

| Table                    | Colonnes                                                                                                                      | Rôle                                                          |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `concept`                | `concept_id`, `concept_code`, `concept_vocabulary`                                                                            | Codes CIM10 (`cim10`) et pathologies ipso (`ipso_pathology`). |
| `concept_relationship`   | `concept_id_1`, `concept_id_2`                                                                                                | Correspondance CIM10 → pathologie ipso.                       |
| `patient_condition`      | `patient_id`, `patient_condition_id`, `patient_observation_id`, `condition_concept_id`, `condition_concept_type`, `discarded` | Pathologies reconnues dans les antécédents.                   |
| `patient_observation`    | `patient_observation_id`, `patient_observation_label`                                                                         | Rubrique du dossier où l'antécédent est écrit.                |
| `patient_condition_date` | `patient_condition_id`, `patient_condition_date`                                                                              | Dates associées à chaque antécédent.                          |

## Détail du calcul

```
flowchart LR
    codes["Codes de value<br/>(ex. E11)"] --> cim["Concepts CIM10<br/>commençant par E11"]
    cim --> ipso["Pathologies ipso<br/>équivalentes"]
    ipso --> cond["Antécédents des patients<br/>(type pathology)"]
    cond --> res["Une ligne par antécédent<br/>x = code CIM10"]
```

1. Les codes CIM10 qui **commencent par** l'un des codes de `value` sont sélectionnés (`E11` trouve `E11`, `E11.9`, …). La recherche respecte les majuscules.
1. Ils sont traduits en **pathologies ipso** (la terminologie utilisée dans le dossier médical), via la table de correspondance.
1. Les antécédents des patients correspondant à ces pathologies sont gardés, à condition d'être de type `pathology` et écrits dans les rubriques **antécédents médicaux**, **chirurgicaux** ou **gynécologiques**, et à condition de ne pas avoir été écartés par le NLP (`discarded` : antécédent nié ou hypothétique).
1. `x` = le code CIM10 ; `agg_func = COUNT(x)` compte les antécédents trouvés.
1. `start_date` / `end_date` = plus ancienne / plus récente date associée à l'antécédent (date extraite du texte, ou date de création / modification de la ligne).

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                 |
| ---------------------- | -------------------- | -------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | Code CIM10 / Codes CIM10 séparés de '                                |
| `agg_func`             | `COUNT(x)`           | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>=1`               | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name   | block_type | value |
| ------------ | ---------- | ----- |
| `diabete_t2` | `CIM10`    | `E11` |

| block_name | block_type | value |
| ---------- | ---------- | ----- |
| `diabete`  | `CIM10`    | \`E10 |

| block_name | block_type | value | date_sql                       |
| ---------- | ---------- | ----- | ------------------------------ |
| `hta`      | `CIM10`    | `I10` | `start_date <= reference_date` |

| block_name | block_type | variable_type | value | post_func             |
| ---------- | ---------- | ------------- | ----- | --------------------- |
| `hta`      | `CIM10`    | `boolean`     | `I10` | `COALESCE(x, 0) >= 1` |

## Points d'attention

- Le bloc ne trouve que les pathologies **reconnues et codées** dans les antécédents. Une pathologie écrite en texte libre mais non reconnue n'est pas trouvée : complétez si besoin avec [`RegexPatientObservation`](https://ipsosante.github.io/requipso/latest/blocs/regex-patient-observation/index.md) dans un [groupe](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/index.md) `OR`.
- Un code CIM10 sans pathologie ipso équivalente ne trouvera jamais rien.
- Les dates d'un antécédent ne disent pas s'il s'agit du début ou de la fin de la maladie ; elles peuvent être absentes. Un `date_sql` élimine les antécédents sans date.
- Les codes doivent être en **majuscules** (`E11`, pas `e11`).
- Les antécédents familiaux ne sont pas pris en compte.
