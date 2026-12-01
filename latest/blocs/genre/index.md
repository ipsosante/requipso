# `Genre` : genre déclaré

Fiche du bloc `Genre`

*Retourne le genre déclaré du patient.*

- **Nom à saisir dans `block_type`** : `Genre`
- **Niveau** : patient (une ligne par patient)
- **Type de valeur avant `post_func`** : `category`
- **Dates exposées** : aucune (le bloc ne porte pas de date)
- **Code source** : `requipso.pipes.patient.Genre` (paramètres : `GenreParams`)

## Ce que fait le bloc

Renvoie le genre déclaré du patient. Par défaut, il garde les patientes (`x=='féminin'`).

## Données utilisées

| Table     | Colonnes                             |
| --------- | ------------------------------------ |
| `patient` | `patient_id`, `patient_gender_label` |

## Détail du calcul

`x` = le libellé du genre, parmi : `féminin`, `masculin`, `non genré`.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                 |
| ---------------------- | ----------------- | -------------------------------------------------------------------- |
| `value`                | —                 | Non utilisé par ce bloc : laisser vide.                              |
| `agg_func`             | —                 | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x=='féminin'`    | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name | block_type | post_func |
| ---------- | ---------- | --------- |
| `femmes`   | `Genre`    |           |

| block_name | block_type | post_func        |
| ---------- | ---------- | ---------------- |
| `hommes`   | `Genre`    | `x = 'masculin'` |

| block_name | block_type | variable_type | post_func | subsets                                |
| ---------- | ---------- | ------------- | --------- | -------------------------------------- |
| `genre`    | `Genre`    | `categorical` | `x`       | `["féminin", "masculin", "non genré"]` |

## Points d'attention

- Les libellés sont en minuscules et accentués : `'féminin'`, pas `'Féminin'` ni `'feminin'`.
- Ce bloc n'a pas de date : pas de `date_sql`.
