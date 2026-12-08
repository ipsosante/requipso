# Catalogue des blocs

Un **bloc** est une brique de requête : il lit une ou plusieurs tables de la base RED et calcule une valeur par patient. Le nom du bloc est ce que l'on écrit dans la colonne `block_type` du Google Sheet.

Le tableau ci-dessous est généré automatiquement à partir du code : il liste toujours les blocs réellement disponibles.

| Famille            | Bloc                                                                                                              | Niveau  | Daté | Description                                                                                                                                                                                             |
| ------------------ | ----------------------------------------------------------------------------------------------------------------- | ------- | ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Patient            | [`Age`](https://ipsosante.github.io/requipso/latest/blocs/age/index.md)                                           | patient | oui  | Retourne l'âge du patient en années au moment de la référence.                                                                                                                                          |
| Patient            | [`EstVivant`](https://ipsosante.github.io/requipso/latest/blocs/est-vivant/index.md)                              | patient | oui  | Retourne un booléen indiquant si le patient est vivant.                                                                                                                                                 |
| Patient            | [`Genre`](https://ipsosante.github.io/requipso/latest/blocs/genre/index.md)                                       | patient | non  | Retourne le genre déclaré du patient.                                                                                                                                                                   |
| Patient            | [`Departement`](https://ipsosante.github.io/requipso/latest/blocs/departement/index.md)                           | patient | non  | Retourne le département du patient.                                                                                                                                                                     |
| Patient            | [`CodePostal`](https://ipsosante.github.io/requipso/latest/blocs/code-postal/index.md)                            | patient | non  | Retourne le code postal du patient.                                                                                                                                                                     |
| Patient            | [`PaquetAnnees`](https://ipsosante.github.io/requipso/latest/blocs/paquet-annees/index.md)                        | patient | oui  | Retourne le nombre de paquets-annees (smoking_pack_years) du patient renseignée dans l'EMR                                                                                                              |
| Parcours de soins  | [`MedecinTraitant`](https://ipsosante.github.io/requipso/latest/blocs/medecin-traitant/index.md)                  | event   | oui  | Retourne les périodes de MT / MTR du patient (selon paramètres)                                                                                                                                         |
| Parcours de soins  | [`Consultations`](https://ipsosante.github.io/requipso/latest/blocs/consultations/index.md)                       | event   | oui  | Retourne les consultations du patient.                                                                                                                                                                  |
| Couverture         | [`ALD`](https://ipsosante.github.io/requipso/latest/blocs/ald/index.md)                                           | event   | oui  | Retourne les codes ALD du patient matchant les critères spécifiés.                                                                                                                                      |
| Couverture         | [`Insurance`](https://ipsosante.github.io/requipso/latest/blocs/insurance/index.md)                               | event   | oui  | Retourne les différentes couvertures d'assurance du patient.                                                                                                                                            |
| Antécédents        | [`CIM10`](https://ipsosante.github.io/requipso/latest/blocs/cim10/index.md)                                       | event   | oui  | Retourne, à partir des antécédents d'un patient, les codes CIM10 correspondant.                                                                                                                         |
| Antécédents        | [`CISP2`](https://ipsosante.github.io/requipso/latest/blocs/cisp2/index.md)                                       | event   | oui  | Retourne, à partir des antécédents d'un patient, les codes CISP2 correspondant.                                                                                                                         |
| Prescriptions      | [`PrescriptionATC`](https://ipsosante.github.io/requipso/latest/blocs/prescription-atc/index.md)                  | event   | oui  | Retourne un booléen indiquant si on a un match de la recherche dans les prescription sur le code ATC.                                                                                                   |
| Prescriptions      | [`RegexPrescription`](https://ipsosante.github.io/requipso/latest/blocs/regex-prescription/index.md)              | event   | oui  | Retourne un booléen indiquant si on a un match de la recherche dans les prescriptions (nom commercial ou dénomination officielle).                                                                      |
| Biométrie          | [`Biometry`](https://ipsosante.github.io/requipso/latest/blocs/biometry/index.md)                                 | event   | oui  | Retourne la biométrie demandée du patient.                                                                                                                                                              |
| Formulaires        | [`Formulaire`](https://ipsosante.github.io/requipso/latest/blocs/formulaire/index.md)                             | event   | oui  | Retourne la réponse principale (score) du formulaire demandé.                                                                                                                                           |
| Texte libre (NLP)  | [`RegexConsultation`](https://ipsosante.github.io/requipso/latest/blocs/regex-consultation/index.md)              | event   | oui  | Retourne les entités extraites des notes de consultation du patient correspondant à la regex ou à la pipe edsnlp spécifiée.                                                                             |
| Texte libre (NLP)  | [`RegexPatientObservation`](https://ipsosante.github.io/requipso/latest/blocs/regex-patient-observation/index.md) | event   | non  | Retourne les entités extraites des notes d'observations du patient correspondant à la regex ou à la pipe edsnlp spécifiée.                                                                              |
| Branches et scores | [`Negation`](https://ipsosante.github.io/requipso/latest/guide/onglet-inclusion/#negation)                        | patient | non  | Complément d'une étape : patients de l'étape parente non retenus par l'étape indiquée dans value. Permet de créer la branche « sinon ».                                                                 |
| Branches et scores | [`Score`](https://ipsosante.github.io/requipso/latest/guide/onglet-inclusion/#score)                              | patient | non  | Compte le nombre de critères (blocs booléens) remplis par chaque patient. Utiliser post_func (ex. x >= 3) pour filtrer sur un seuil, ou laisser post_func vide / à 'x' pour obtenir le score numérique. |

## Deux familles de blocs

**Les blocs « patient »** lisent une information unique par patient (date de naissance, genre, code postal…). Ils n'ont pas besoin d'`agg_func`.

**Les blocs « événement »** lisent des données qui peuvent apparaître plusieurs fois par patient (consultations, prescriptions, antécédents, mesures…). Ils produisent une ligne par événement, puis `agg_func` les résume en une valeur par patient (par défaut, souvent `COUNT(x)` : le nombre d'événements).

La colonne **Daté** indique si le bloc fournit des dates (`start_date` / `end_date`) : seuls ces blocs acceptent un `date_sql` et peuvent servir de `reference_date_block`.

## Lire une fiche de bloc

Chaque fiche suit le même plan :

1. **Fiche du bloc** (encadré généré depuis le code) : nom exact, niveau patient/événement, type de la valeur produite, dates fournies.
1. **Ce que fait le bloc**, en une phrase.
1. **Données utilisées** : les tables et colonnes de la base RED lues par le bloc.
1. **Détail du calcul** : ce que contient `x` et comment les lignes sont filtrées.
1. **Paramètres** (tableaux générés depuis le code) : valeurs par défaut des colonnes communes et paramètres spécifiques à mettre dans `supplementary_params`.
1. **Exemples** de lignes à copier dans le Google Sheet.
1. **Points d'attention**.

Pour le fonctionnement général des colonnes `value`, `agg_func`, `post_func` et `date_sql`, voir [Paramètres des blocs](https://ipsosante.github.io/requipso/latest/guide/parametres/index.md). Les blocs qui recherchent dans le texte libre partagent une page commune : [Recherche dans le texte libre](https://ipsosante.github.io/requipso/latest/blocs/regex-nlp/index.md).
