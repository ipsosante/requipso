# `CodePostal` : code postal de résidence

Fiche du bloc `CodePostal`

*Retourne le code postal du patient.*

- **Nom à saisir dans `block_type`** : `CodePostal`
- **Niveau** : patient (une ligne par patient)
- **Type de valeur avant `post_func`** : `string`
- **Dates exposées** : aucune (le bloc ne porte pas de date)
- **Code source** : `requipso.pipes.patient.CodePostal` (paramètres : `CodePostalParams`)

## Ce que fait le bloc

Garde les patients dont le code postal de résidence fait partie d'une liste.

## Données utilisées

| Table     | Colonnes                                      |
| --------- | --------------------------------------------- |
| `patient` | `patient_id`, `patient_residence_postal_code` |

## Détail du calcul

- Si `value` est renseignée (ex. `75011|75012`), seuls les patients dont le code postal est **exactement** l'un de ces codes sont gardés.
- Si `value` est vide, tous les patients ayant un code postal sont gardés.
- `x` = le code postal. Par défaut, `post_func = x IS NOT NULL`.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                 |
| ---------------------- | -------------------- | -------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | CP / CPs séparés de '                                                |
| `agg_func`             | —                    | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x IS NOT NULL`      | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé. |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name    | block_type   | value   |
| ------------- | ------------ | ------- |
| `paris_11_12` | `CodePostal` | \`75011 |

| block_name | block_type   | variable_type | post_func |
| ---------- | ------------ | ------------- | --------- |
| `cp`       | `CodePostal` | `categorical` | `x`       |

## Points d'attention

- La correspondance est exacte : `7501` ne trouve pas `75011`. Pour un préfixe, utilisez [`Departement`](https://ipsosante.github.io/requipso/latest/blocs/departement/index.md) ou `post_func = x LIKE '750%'` avec `value` vide.
- Écrivez les codes avec leur zéro initial (`06000`, pas `6000`). Pour un code **seul**, préférez la forme liste `["06000"]` : un nombre isolé peut perdre son zéro ou provoquer l'erreur `Input should be a valid list` (voir [value](https://ipsosante.github.io/requipso/latest/guide/parametres/#value-la-valeur-principale)).
- Ce bloc n'a pas de date : pas de `date_sql`.
