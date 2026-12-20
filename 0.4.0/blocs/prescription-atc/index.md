# `PrescriptionATC` : prescriptions par classe ATC

Fiche du bloc `PrescriptionATC`

*Retourne un booléen indiquant si on a un match de la recherche dans les prescription sur le code ATC.*

- **Nom à saisir dans `block_type`** : `PrescriptionATC`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : `drug_posology_start_date` → `start_date`, `drug_posology_end_date` → `end_date`
- **Code source** : `requipso.pipes.prescription.PrescriptionATC` (paramètres : `PrescriptionATCParams`)

## Ce que fait le bloc

Recherche les **prescriptions médicamenteuses** du patient dont le code ATC commence par l'un des codes demandés. Par défaut, il garde les patients ayant au moins une telle prescription.

## Données utilisées

| Table               | Colonnes                                                                     |
| ------------------- | ---------------------------------------------------------------------------- |
| `drug_prescription` | `patient_id`, `drug_prescription_id`, `drug_prescription_atc`                |
| `drug_posology`     | `drug_prescription_id`, `drug_posology_start_date`, `drug_posology_end_date` |

## Détail du calcul

- Les prescriptions dont le code ATC **commence par** l'un des codes de `value` sont gardées (`A10` trouve `A10BA02`…). La recherche respecte les majuscules.
- Chaque prescription est associée à ses **posologies** : une ligne par posologie, avec ses dates.
- `x` = le code ATC ; `agg_func = COUNT(x)` compte les lignes de posologie.
- `start_date` / `end_date` = début / fin de la posologie.

La classification ATC est hiérarchique : plus le code est long, plus il est précis.

| Niveau | Exemple   | Signification                      |
| ------ | --------- | ---------------------------------- |
| 1      | `A`       | Voies digestives et métabolisme    |
| 2      | `A10`     | Médicaments du diabète             |
| 3      | `A10B`    | Hypoglycémiants, insulines exclues |
| 5      | `A10BA02` | Metformine                         |

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                 |
| ---------------------- | -------------------- | -------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | ATC / ATCs séparés de '                                              |
| `agg_func`             | `COUNT(x)`           | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>=1`               | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name | block_type        | value |
| ---------- | ----------------- | ----- |
| `antidiab` | `PrescriptionATC` | `A10` |

| block_name | block_type        | value   | date_sql                                                      |
| ---------- | ----------------- | ------- | ------------------------------------------------------------- |
| `statine`  | `PrescriptionATC` | `C10AA` | `start_date <= reference_date AND end_date >= reference_date` |

| block_name       | block_type        | value     | date_sql                                                                            |
| ---------------- | ----------------- | --------- | ----------------------------------------------------------------------------------- |
| `metformine_12m` | `PrescriptionATC` | `A10BA02` | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

| block_name   | block_type        | variable_type | value | agg_func | post_func |
| ------------ | ----------------- | ------------- | ----- | -------- | --------- |
| `nb_antihta` | `PrescriptionATC` | `numerical`   | \`C02 | C03      | C07       |

## Points d'attention

- `COUNT(x)` compte des **lignes de posologie**, pas des ordonnances : une même prescription peut en avoir plusieurs. Pour un nombre de médicaments différents, utilisez `COUNT(DISTINCT x)`.
- Les codes doivent être en **majuscules** (`C10`, pas `c10`).
- Une prescription sans posologie n'est pas trouvée (elle n'a pas de date).
