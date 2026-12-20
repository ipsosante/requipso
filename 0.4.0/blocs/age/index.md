# `Age` : âge du patient

Fiche du bloc `Age`

*Retourne l'âge du patient en années au moment de la référence.*

- **Nom à saisir dans `block_type`** : `Age`
- **Niveau** : patient (une ligne par patient)
- **Type de valeur avant `post_func`** : `number`
- **Dates exposées** : `patient_birth_date` (début = fin)
- **Code source** : `requipso.pipes.patient.Age` (paramètres : `AgeParams`)

## Ce que fait le bloc

Calcule l'âge de chaque patient, en années, **à la date de référence**. Par défaut, il garde les patients majeurs (`x>=18`).

## Données utilisées

| Table     | Colonnes                           |
| --------- | ---------------------------------- |
| `patient` | `patient_id`, `patient_birth_date` |

## Détail du calcul

- `x` = (date de référence − date de naissance) en jours / 365, arrondi à 1 décimale (ex. `47.3`).
- La date de référence est celle de l'onglet `Project`, ou celle de chaque patient si `reference_date_block` est renseigné (ex. « âge au diagnostic »).
- La date de naissance est exposée comme `start_date` = `end_date`.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                 |
| ---------------------- | ----------------- | -------------------------------------------------------------------- |
| `value`                | —                 | Non utilisé par ce bloc : laisser vide.                              |
| `agg_func`             | —                 | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>=18`           | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name | block_type | post_func |
| ---------- | ---------- | --------- |
| `adultes`  | `Age`      |           |

| block_name  | block_type | post_func            |
| ----------- | ---------- | -------------------- |
| `age_40_75` | `Age`      | `x >= 40 AND x < 75` |

| block_name | block_type | variable_type | post_func | subsets            |
| ---------- | ---------- | ------------- | --------- | ------------------ |
| `age`      | `Age`      | `numerical`   | `x`       | `[18, 45, 65, 75]` |

| block_name | block_type | variable_type | post_func | reference_date_block |
| ---------- | ---------- | ------------- | --------- | -------------------- |
| `age_diag` | `Age`      | `numerical`   | `x`       | `diabete`            |

## Points d'attention

- Pour une variable numérique, **écrivez `post_func = x`**, sinon vous obtenez un vrai/faux « majeur ».
- Avec `reference_date_block`, un patient sans date dans le bloc référencé n'a pas d'âge (valeur vide).
- L'âge est calculé sur 365 jours par an : à quelques jours de l'anniversaire, il peut y avoir un léger décalage dû aux années bissextiles.
- Un `date_sql` porterait sur la **date de naissance** (ex. `start_date >= DATE '2000-01-01'` pour les patients nés depuis 2000).
