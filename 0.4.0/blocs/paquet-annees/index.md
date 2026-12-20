# `PaquetAnnees` : tabagisme en paquets-années

Fiche du bloc `PaquetAnnees`

*Retourne le nombre de paquets-annees (smoking_pack_years) du patient renseignée dans l'EMR*

- **Nom à saisir dans `block_type`** : `PaquetAnnees`
- **Niveau** : patient (une ligne par patient)
- **Type de valeur avant `post_func`** : `number`
- **Dates exposées** : `smoking_start_date` → `start_date`, `smoking_end_date` → `end_date`
- **Code source** : `requipso.pipes.patient.PaquetAnnees` (paramètres : `PaquetAnneesParams`)

## Ce que fait le bloc

Estime la consommation de tabac du patient en **paquets-années** (PA). Par défaut, il garde les patients ayant fumé (`x>0`).

## Données utilisées

| Table                 | Colonnes                                                                                                |
| --------------------- | ------------------------------------------------------------------------------------------------------- |
| `smoking`             | `patient_id`, `smoking_product`, `smoking_cigarettes_per_day`, `smoking_start_date`, `smoking_end_date` |
| `patient_observation` | `patient_id`, `patient_observation_label` (`lifestyle_data`), `patient_observation_value` (texte libre) |

## Détail du calcul

Le bloc combine deux sources :

**1. Les données structurées** (table `smoking`, saisie structurée du tabac dans le dossier) :

- seules les périodes de consommation de **cigarettes** commençant avant la date de calcul sont gardées ;
- une période sans date de fin (tabagisme en cours) court jusqu'à la date de calcul ;
- PA d'une période = (cigarettes par jour / 20) × durée en années ;
- `x` = somme des PA de toutes les périodes, arrondie à 1 décimale ;
- un patient présent dans la table `smoking` sans période de cigarette (ex. non-fumeur déclaré, e-cigarette) a `x = 0`.

**2. Le texte libre** (si `use_nlp` est vrai, ce qui est le cas par défaut) : les notes « mode de vie » (`lifestyle_data`) sont analysées par le pipeline NLP `tobacco` d'edsnlp, qui repère les mentions du type « tabac 20 PA ». La valeur extraite est utilisée **uniquement pour les patients sans donnée structurée**.

Avec `use_nlp`, la date de calcul est la **date du jour** (les notes ne sont pas datées) ; sans NLP, c'est la date de référence.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                 |
| ---------------------- | ----------------- | -------------------------------------------------------------------- |
| `value`                | —                 | Non utilisé par ce bloc : laisser vide.                              |
| `agg_func`             | —                 | Agrégation des événements par patient (colonne `agg_func`).          |
| `post_func`            | `x>0`             | Transformation finale de la valeur patient (colonne `post_func`).    |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.    |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.        |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé. |

#### Paramètres spécifiques

À renseigner dans la colonne `supplementary_params` sous forme de dictionnaire, par exemple `{"use_nlp": false}`.

| Paramètre | Type   | Valeur par défaut | Description (code)                                                                                                                                   |
| --------- | ------ | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `use_nlp` | `bool` | `true`            | If True, use the NLP to extract the smoking information from the patient's observations. In this case, the smoking start and end dates are not used. |

## Exemples

| block_name | block_type     |
| ---------- | -------------- |
| `fumeurs`  | `PaquetAnnees` |

| block_name     | block_type     | post_func |
| -------------- | -------------- | --------- |
| `gros_fumeurs` | `PaquetAnnees` | `x >= 20` |

| block_name | block_type     | variable_type | post_func | subsets           |
| ---------- | -------------- | ------------- | --------- | ----------------- |
| `pa`       | `PaquetAnnees` | `numerical`   | `x`       | `[0, 10, 20, 40]` |

## Points d'attention

- Les patients sans aucune information tabac (ni structurée, ni dans le texte) ont une valeur vide : ils sont **exclus** de l'inclusion et comptés en `missing` dans le tableau.
- Avec `use_nlp` (défaut), le calcul n'est pas « à la date de référence » mais à la date du jour, et les valeurs issues du texte n'ont pas de date : évitez `date_sql` avec ce bloc.
- L'analyse NLP de toutes les notes « mode de vie » est **lente** : placez ce bloc après des étapes qui réduisent la population.
