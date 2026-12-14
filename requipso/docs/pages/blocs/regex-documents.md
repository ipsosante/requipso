# `RegexDocuments` : recherche dans les documents

{{ bloc_resume("RegexDocuments") }}

## Ce que fait le bloc

Recherche des mots ou expressions dans le **texte des documents** du dossier (`document_text`) :
courriers, comptes rendus, ordonnances, résultats… Par défaut, il garde les patients ayant au moins
une mention, hors négations et hypothèses, et il **écarte les documents rédigés en interne**.

Le fonctionnement des motifs, des pipelines `edsnlp.xxx` et des qualificatifs est décrit dans
[Recherche dans le texte libre](regex-nlp.md).

## Données utilisées

| Table | Colonnes |
| --- | --- |
| `document` | `patient_id`, `document_id`, `document_text`, `document_type`, `document_author_id`, `document_datetime` |
| `health_professional` | `health_professional_id` |

## Détail du calcul

- Le texte analysé est `document_text`. Les documents sans texte sont ignorés.
- Si `document_types` n'est pas vide, seuls ces types (`document_type`) sont analysés.
- Par défaut (`include_internal_docs` faux), un document est conservé seulement si
  `document_author_id` est vide, ou s'il ne correspond à aucun `health_professional_id`.
  Avec `include_internal_docs` vrai, tous les documents (après le filtre de type) sont analysés.
- Une ligne par mention trouvée (hors qualificatifs écartés) ; `x` = le texte trouvé.
- `start_date` et `end_date` sont toutes les deux égales à `document_datetime`.

Types présents dans `document_type` (à recopier tels quels, accents compris) :

`ordo médicament`, `ordo biologie`, `résultats bio`, `courrier`, `ordo imagerie`,
`résultats imagerie`, `ordo paramédicale`, `CR consultation`, `photo`, `ordonnance`,
`certificat`, `frottis`, `autre document med`, `CR d'hospitalisation`, `ordo sécurisée`,
`ECG`, `examen / CR`, `autre doc medical`, `médical`, `certificat medical`,
`CR opératoire`, `IVG`, `auto-surveillance`, `CR d'urgence`,
`carnet de santé / vaccination`, `autre exam. complémentaire`, `consentement éclairé`,
`consentement recherche`, `spirométrie`, `CR polygraphie ventilatoire`, `CR paramedical`,
`spirométrie - interprétation IA`, `spirométrie - analyse qualité IA`,
`décharge de responsabilité`, `modèle consentement recherche`.

## Paramètres

{{ bloc_parametres("RegexDocuments") }}

## Exemples

=== "Inclusion : cancer mentionné dans un courrier externe"

    | block_name | block_type | value | supplementary_params |
    | --- | --- | --- | --- |
    | `cancer_courrier` | `RegexDocuments` | `cancer` | `{"document_types": ["courrier"]}` |

=== "Inclusion : comptes rendus, y compris ceux rédigés en interne"

    | block_name | block_type | value | supplementary_params |
    | --- | --- | --- | --- |
    | `cancer_cr` | `RegexDocuments` | `cancer` | `{"include_internal_docs": true, "document_types": ["CR consultation", "CR d'hospitalisation"]}` |

=== "Inclusion : diabète (pipeline edsnlp) dans l'année"

    | block_name | block_type | value | date_sql |
    | --- | --- | --- | --- |
    | `diab_doc_12m` | `RegexDocuments` | `edsnlp.diabetes` | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

=== "Tableau : nombre de mentions d'asthme dans les courriers et certificats"

    | block_name | block_type | variable_type | value | post_func | supplementary_params |
    | --- | --- | --- | --- | --- | --- |
    | `nb_mentions_asthme_doc` | `RegexDocuments` | `numerical` | `asthme` | `COALESCE(x, 0)` | `{"document_types": ["courrier", "certificat"]}` |

## Points d'attention

- **Documents internes exclus par défaut.** Un document est interne quand `document_author_id`
  est l'identifiant d'un professionnel de `health_professional`. Les documents sans auteur restent
  inclus. Passez `include_internal_docs` à `true` pour tout analyser.
- `document_types` vide n'applique aucun filtre de type. La comparaison est **exacte** : `courrier`
  ne trouve pas `CR consultation`, et les accents comptent (`résultats bio`, pas `resultats bio`).
- Plusieurs types peuvent s'écrire `"courrier|certificat"` ou `["courrier", "certificat"]`.
- Écrivez les motifs **sans accents** (voir [Recherche dans le texte libre](regex-nlp.md#1-des-motifs-expressions-regulieres)).
- `COUNT(x)` compte les **mentions**, pas les documents.
- Les documents sans `document_text` sont ignorés.
