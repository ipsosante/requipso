# `Formulaire` : score d'un formulaire

Fiche du bloc `Formulaire`

*Retourne la réponse principale (score) du formulaire demandé.*

- **Nom à saisir dans `block_type`** : `Formulaire`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `number`
- **Dates exposées** : `form_completed_at` (début = fin)
- **Code source** : `requipso.pipes.form.Formulaire` (paramètres : `FormulaireParams`)

## Ce que fait le bloc

Renvoie la **réponse principale** (le score final) d'un formulaire rempli par le patient (PHQ-9, GAD-7, EPWORTH…). Par défaut, il renvoie le score du **dernier** formulaire rempli, tel quel.

## Données utilisées

| Table                 | Colonnes                                                                                                                       |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `form`                | `form_id`, `patient_id`, `health_professional_id`, `form_name`, `form_completed_at`                                            |
| `form_answer`         | `form_id`, `form_answer_id`, `form_answer_label`, `form_answer_value`                                                          |
| `health_professional` | `health_professional_id`, `health_professional_first_name`, `health_professional_last_name` (contexte de relecture uniquement) |

## Détail du calcul

- `value` = le nom du formulaire (obligatoire), tel qu'il apparaît dans `form_name` (ex. `PHQ-9`). La comparaison est **exacte** (casse et tirets compris).
- Seule la réponse de libellé `score` est gardée : c'est la réponse principale de la plupart des formulaires. Un formulaire sans réponse `score` est ignoré.
- Une ligne par formulaire rempli ; `x` = le score ; `start_date` = `end_date` = date de complétion.
- `agg_func = LAST(x)` garde le formulaire **le plus récent** (après `date_sql`).

Formulaires présents dans RED : `PRECAR`, `GAD-7`, `PHQ-9`, `GDS-15`, `IADL`, `TFEQ R21`, `DUKE`, `EPWORTH`, `ACT`, `MBI`, `EPDS`, `BERLIN`, `FTCD`, `MAC ISAAC`, `MMS`, `COPD`, `FACE`, `GENÈVE`, `SPPB`, `FGS`.

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut | Rôle                                                                  |
| ---------------------- | ----------------- | --------------------------------------------------------------------- |
| `value`                | **obligatoire**   | Nom du formulaire (e.g. 'PHQ-9', 'GAD-7', 'EPWORTH'...). (type `str`) |
| `agg_func`             | `LAST(x)`         | Agrégation des événements par patient (colonne `agg_func`).           |
| `post_func`            | `x`               | Transformation finale de la valeur patient (colonne `post_func`).     |
| `date_sql`             | —                 | Filtre temporel sur `start_date` / `end_date` / `reference_date`.     |
| `reference_date_block` | —                 | Bloc antérieur fournissant une date de référence par patient.         |
| `reference_date_sql`   | —                 | Calcul de la date de référence à partir des dates du bloc référencé.  |

Ce bloc n'a pas de paramètre spécifique : la colonne `supplementary_params` reste vide.

## Exemples

| block_name | block_type   | value   | post_func | date_sql                       |
| ---------- | ------------ | ------- | --------- | ------------------------------ |
| `phq9_10`  | `Formulaire` | `PHQ-9` | `x >= 10` | `start_date <= reference_date` |

| block_name | block_type   | value   | agg_func   | post_func | date_sql                                                                            |
| ---------- | ------------ | ------- | ---------- | --------- | ----------------------------------------------------------------------------------- |
| `gad7_12m` | `Formulaire` | `GAD-7` | `COUNT(x)` | `x >= 1`  | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

| block_name    | block_type   | variable_type | value     | agg_func |
| ------------- | ------------ | ------------- | --------- | -------- |
| `epworth_max` | `Formulaire` | `numerical`   | `EPWORTH` | `MAX(x)` |

## Points d'attention

- Sans `date_sql`, « le dernier formulaire » peut être **postérieur** à la date de référence. Ajoutez `start_date <= reference_date` pour le dernier score connu à cette date.
- Ici `post_func = x` par défaut : pour l'inclusion, il faut écrire une condition (ex. `x >= 10`), sinon l'étape ne renvoie pas un vrai/faux.
- Certains formulaires (`DUKE`, `MBI`, `TFEQ R21`, `BERLIN`…) exposent surtout des sous-scores (`depression`, `anxiete`…) que ce bloc ne renvoie pas.
