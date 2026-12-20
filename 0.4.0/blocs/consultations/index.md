# `Consultations` : consultations

Fiche du bloc `Consultations`

*Retourne les consultations du patient.*

- **Nom à saisir dans `block_type`** : `Consultations`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : `consultation_start_datetime` → `start_date`, `consultation_end_datetime` → `end_date`
- **Code source** : `requipso.pipes.consultations.Consultations` (paramètres : `ConsultationsParams`)

## Ce que fait le bloc

Renvoie les consultations du patient, éventuellement filtrées par motif, statut, centre ou professionnel. Par défaut, il compte les consultations **terminées** et garde les patients qui en ont au moins une.

## Données utilisées

| Table                 | Colonnes                                                                                                                                                                                                      |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `consultation`        | `patient_id`, `consultation_id`, `consultation_motive_category_label`, `consultation_status_label`, `consultation_start_datetime`, `consultation_end_datetime`, `medical_center_id`, `health_professional_id` |
| `medical_center`      | `medical_center_id`, `medical_center_initials`                                                                                                                                                                |
| `health_professional` | `health_professional_id`, `health_professional_first_name`, `health_professional_last_name`                                                                                                                   |

## Détail du calcul

- Une ligne par consultation ; `x` = `TRUE`. `agg_func = COUNT(x)` compte les consultations.
- `start_date` / `end_date` = date et heure de début / fin de la consultation.
- Les filtres de `supplementary_params` s'additionnent (une consultation doit tous les respecter) :

| Paramètre                            | Filtre                                 | Valeurs possibles (exemples)                                                                                                                                                                |
| ------------------------------------ | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `consultation_status_label`          | Statut. **Par défaut `["Ended"]`.**    | `Ended`, `Canceled`, `Planned`, `Waiting`…                                                                                                                                                  |
| `consultation_motive_category_label` | Catégorie de motif.                    | `médecine générale adulte`, `santé de la femme`, `enfant et nourrisson`, `femme enceinte et jeune maman`, `sage-femme`, `programme Médecin Traitant Renforcé`, `addictologie`, `nutrition`… |
| `medical_center_initials`            | Centre ipso (initiales).               | `StM`, `Nat`, `Our`, `Ita`, `RiL`, `Bro`, `Men`, `StH`, `SMi`, `Bor`                                                                                                                        |
| `health_professional_names`          | Professionnel, au format `Prénom Nom`. | `Marie Dupont`                                                                                                                                                                              |

La liste complète des valeurs est dans [`RED.dbml`](https://ipsosante.github.io/requipso/latest/technique/donnees/index.md).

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

À renseigner dans la colonne `supplementary_params` sous forme de dictionnaire, par exemple `{"consultation_motive_category_label": "..."}`.

| Paramètre                            | Type        | Valeur par défaut | Description (code)                                        |
| ------------------------------------ | ----------- | ----------------- | --------------------------------------------------------- |
| `consultation_motive_category_label` | `list[str]` | —                 | Filter by consultation motive category labels.            |
| `consultation_status_label`          | `list[str]` | `["Ended"]`       | Filter by consultation status labels.                     |
| `health_professional_names`          | `list[str]` | —                 | Filter by health professional name (format surname name). |
| `medical_center_initials`            | `list[str]` | —                 | Filter by medical center initials.                        |

## Exemples

| block_name | block_type      | date_sql                                                                            |
| ---------- | --------------- | ----------------------------------------------------------------------------------- |
| `cs_12m`   | `Consultations` | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

| block_name | block_type      | post_func | supplementary_params                                                   |
| ---------- | --------------- | --------- | ---------------------------------------------------------------------- |
| `mg_3cs`   | `Consultations` | `x >= 3`  | `{"consultation_motive_category_label": ["médecine générale adulte"]}` |

| block_name | block_type      | variable_type | post_func        | date_sql                                                                            |
| ---------- | --------------- | ------------- | ---------------- | ----------------------------------------------------------------------------------- |
| `nb_cs`    | `Consultations` | `numerical`   | `COALESCE(x, 0)` | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

## Points d'attention

- Les filtres attendent des **listes** : `{"medical_center_initials": ["StM"]}`, pas `"StM"`.
- Pour compter aussi les consultations annulées, remplacez le statut : `{"consultation_status_label": ["Ended", "Canceled"]}`.
- Une partie des consultations n'a pas d'heure de début renseignée (surtout les consultations annulées) : elles sont éliminées par tout `date_sql` portant sur `start_date`.
- Pour le nombre de consultations dans le tableau descriptif, utilisez `COALESCE(x, 0)` : sans cela, les patients sans consultation ont une valeur vide et sont exclus de la moyenne.
