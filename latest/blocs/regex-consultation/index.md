# `RegexConsultation` : recherche dans les notes de consultation

Fiche du bloc `RegexConsultation`

*Retourne les entités extraites des notes de consultation du patient correspondant à la regex ou à la pipe edsnlp spécifiée.*

- **Nom à saisir dans `block_type`** : `RegexConsultation`
- **Niveau** : événement (plusieurs lignes par patient, agrégées)
- **Type de valeur avant `post_func`** : `boolean`
- **Dates exposées** : `consultation_start_datetime` → `start_date`, `consultation_end_datetime` → `end_date`
- **Code source** : `requipso.pipes.atcd.RegexConsultation` (paramètres : `RegexConsultationParams`)

## Ce que fait le bloc

Recherche des mots ou expressions dans les **notes de consultation** (observation et conclusion rédigées par le praticien). Par défaut, il garde les patients ayant au moins une mention, hors négations et hypothèses.

Le fonctionnement des motifs, des pipelines `edsnlp.xxx` et des qualificatifs est décrit dans [Recherche dans le texte libre](https://ipsosante.github.io/requipso/latest/blocs/regex-nlp/index.md).

## Données utilisées

| Table          | Colonnes                                                                                                                                           |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `consultation` | `patient_id`, `consultation_id`, `consultation_observation`, `consultation_conclusion`, `consultation_start_datetime`, `consultation_end_datetime` |

## Détail du calcul

- Pour chaque consultation, le texte analysé est l'observation suivie de la conclusion.
- Une ligne par mention trouvée (hors qualificatifs écartés) ; `x` = le texte trouvé.
- `start_date` / `end_date` = début / fin de la consultation : on peut donc filtrer dans le temps (« mention dans l'année précédente »).

## Paramètres

#### Paramètres communs

| Colonne du Sheet       | Valeur par défaut    | Rôle                                                                                          |
| ---------------------- | -------------------- | --------------------------------------------------------------------------------------------- |
| `value`                | vide = pas de filtre | regex / Liste de regex / pipe edsnlp (e.g. 'edsnlp.diabetes') à appliquer. (type `list[str]`) |
| `agg_func`             | `COUNT(x)`           | Agrégation des événements par patient (colonne `agg_func`).                                   |
| `post_func`            | `x>=1`               | Transformation finale de la valeur patient (colonne `post_func`).                             |
| `date_sql`             | —                    | Filtre temporel sur `start_date` / `end_date` / `reference_date`.                             |
| `reference_date_block` | —                    | Bloc antérieur fournissant une date de référence par patient.                                 |
| `reference_date_sql`   | —                    | Calcul de la date de référence à partir des dates du bloc référencé.                          |

#### Paramètres spécifiques

À renseigner dans la colonne `supplementary_params` sous forme de dictionnaire, par exemple `{"qualifiers": ["negation"]}`.

| Paramètre    | Type        | Valeur par défaut            | Description (code)                                   |
| ------------ | ----------- | ---------------------------- | ---------------------------------------------------- |
| `qualifiers` | `list[str]` | `["negation", "hypothesis"]` | NLP qualifiers to apply (e.g. negation, hypothesis). |

## Exemples

| block_name           | block_type          | value                    |
| -------------------- | ------------------- | ------------------------ |
| `douleur_thoracique` | `RegexConsultation` | `douleurs? thoraciques?` |

| block_name    | block_type          | value             | date_sql                                                                            |
| ------------- | ------------------- | ----------------- | ----------------------------------------------------------------------------------- |
| `diab_cs_12m` | `RegexConsultation` | `edsnlp.diabetes` | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

| block_name    | block_type          | value            | supplementary_params                                   |
| ------------- | ------------------- | ---------------- | ------------------------------------------------------ |
| `cancer_sein` | `RegexConsultation` | `cancer du sein` | `{"qualifiers": ["negation", "hypothesis", "family"]}` |

| block_name           | block_type          | variable_type | value    | post_func        |
| -------------------- | ------------------- | ------------- | -------- | ---------------- |
| `nb_mentions_asthme` | `RegexConsultation` | `numerical`   | `asthme` | `COALESCE(x, 0)` |

## Points d'attention

- Si l'observation ou la conclusion est vide, seule l'autre partie est analysée ; les consultations sans aucun texte sont ignorées.
- Écrivez les motifs **sans accents** (voir [Recherche dans le texte libre](https://ipsosante.github.io/requipso/latest/blocs/regex-nlp/#1-des-motifs-expressions-regulieres)).
- `COUNT(x)` compte les **mentions**, pas les consultations : une note qui cite trois fois « asthme » compte pour 3.
- Les consultations annulées ne sont pas filtrées : leur texte est analysé s'il existe.
