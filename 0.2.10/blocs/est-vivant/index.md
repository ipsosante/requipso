# `EstVivant` : patient vivant

Fiche du bloc `EstVivant`

*Retourne un booléen indiquant si le patient est vivant.*

- **Nom à saisir dans `block_type`** : `EstVivant`
- **Niveau** : patient (une ligne par patient)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : `patient_death_date` (début = fin)
- **Code source** : `requipso.pipes.patient.EstVivant` (paramètres : `EstVivantParams`)

## Ce que fait le bloc

Indique si le patient est **vivant à la date de référence**. C'est en général la première étape d'un flowchart d'inclusion.

## Données utilisées

| Table     | Colonnes                           |
| --------- | ---------------------------------- |
| `patient` | `patient_id`, `patient_death_date` |

## Détail du calcul

- `x` = `TRUE` si le patient n'a pas de date de décès, ou si la date de référence est **antérieure** à sa date de décès ; `FALSE` sinon.
- La date de décès est exposée comme `start_date` = `end_date` (vide pour les patients vivants).

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                 |
| ---------------------- | ----------------- | -------------------------------------------------------------------- |
| `value`                | —                 | Non utilisé par ce bloc : laisser vide.                              |
| `agg_func`             | —                 | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x`               | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name | text             | excluded_text | block_type  |
| ---------- | ---------------- | ------------- | ----------- |
| `vivants`  | Patients vivants | Décédés       | `EstVivant` |

| block_name | block_type  | variable_type | post_func |
| ---------- | ----------- | ------------- | --------- |
| `deces`    | `EstVivant` | `boolean`     | `NOT x`   |

## Points d'attention

- **N'utilisez pas `date_sql` avec ce bloc** : il filtrerait sur la date de décès, ce qui éliminerait tous les patients vivants (qui n'en ont pas).
- Le statut vital dépend de la qualité de la saisie de la date de décès dans le dossier médical.
