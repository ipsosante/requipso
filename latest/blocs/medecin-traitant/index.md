# `MedecinTraitant` : médecin traitant (MT / MTR)

Fiche du bloc `MedecinTraitant`

*Retourne les périodes de MT / MTR du patient (selon paramètres)*

- **Nom à saisir dans `block_type`** : `MedecinTraitant`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : `regular_doctor_start_date` → `start_date`, `regular_doctor_end_date` → `end_date`
- **Code source** : `requipso.pipes.patient.MedecinTraitant` (paramètres : `MedecinTraitantParams`)

## Ce que fait le bloc

Renvoie les **périodes** pendant lesquelles le patient a eu un médecin traitant ipso. Par défaut, seules les périodes de **médecin traitant renforcé** (MTR) sont prises en compte, et le bloc garde les patients ayant au moins une période.

## Données utilisées

| Table                    | Colonnes                                                                                                                                              |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `regular_doctor_history` | `patient_id`, `health_professional_id`, `regular_doctor_is_external`, `regular_doctor_is_mtr`, `regular_doctor_start_date`, `regular_doctor_end_date` |
| `health_professional`    | `health_professional_id`, `health_professional_first_name`, `health_professional_last_name` (contexte de relecture uniquement)                        |

## Détail du calcul

- Les périodes sans médecin identifié (`health_professional_id` vide) sont ignorées.
- Si `include_external` est faux (défaut), les médecins traitants **externes** à ipso sont ignorés.
- Si `mtr_only` est vrai (défaut), seules les périodes **MTR** sont gardées ; sinon MT classiques et MTR sont gardés.
- Une ligne par période ; `x` = `TRUE`. `agg_func = COUNT(x)` compte les périodes.
- `start_date` / `end_date` = début / fin de la période. Une période en cours (sans date de fin) a pour `end_date` la date du jour.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                 |
| ---------------------- | ----------------- | -------------------------------------------------------------------- |
| `value`                | —                 | Non utilisé par ce bloc : laisser vide.                              |
| `agg_func`             | `COUNT(x)`        | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>=1`            | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé. |

#### Paramètres spécifiques

À renseigner dans la colonne `supplementary_params` sous forme de dictionnaire, par exemple `{"include_external": true}`.

| Paramètre          | Type   | Valeur par défaut | Description (code)                                        |
| ------------------ | ------ | ----------------- | --------------------------------------------------------- |
| `include_external` | `bool` | `false`           | If True, include external médecins traitants.             |
| `mtr_only`         | `bool` | `true`            | If True, only include médecins traitants renforcés (MTR). |

## Exemples

| block_name | block_type        | date_sql                                                      |
| ---------- | ----------------- | ------------------------------------------------------------- |
| `mtr`      | `MedecinTraitant` | `start_date <= reference_date AND end_date >= reference_date` |

| block_name | block_type        | supplementary_params  |
| ---------- | ----------------- | --------------------- |
| `mt_ipso`  | `MedecinTraitant` | `{"mtr_only": false}` |

| block_name | block_type        | variable_type | post_func             | supplementary_params                            |
| ---------- | ----------------- | ------------- | --------------------- | ----------------------------------------------- |
| `a_un_mt`  | `MedecinTraitant` | `boolean`     | `COALESCE(x, 0) >= 1` | `{"mtr_only": false, "include_external": true}` |

## Points d'attention

- **Sans `date_sql`, le bloc regarde toute l'histoire du patient**, y compris après la date de référence. Pour « en MTR à la date de référence », utilisez le filtre ci-dessus.
- La date de début d'un MTR peut servir de date de référence pour la suite (`reference_date_block = mtr`, `reference_date_sql = MIN(start_date)` : date d'entrée en MTR).
