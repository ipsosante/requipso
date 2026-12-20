# Données et stockage

## La base RED

Les données sont un export de la base **RED** : un fichier parquet par table (`patient.parquet`, `consultation.parquet`…). Le schéma complet, avec la description de chaque colonne, les valeurs possibles des énumérations et des statistiques de remplissage, est disponible via (ce site)[https://dbdocs.io/thomas.petitjean/RED]

Les tables utilisées par les blocs actuels :

| Table                                         | Contenu                                                                       | Blocs                                                                      |
| --------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `patient`                                     | Une ligne par patient : naissance, décès, genre, code postal.                 | `Age`, `EstVivant`, `Genre`, `Departement`, `CodePostal`, `Biometry` (IMC) |
| `consultation`                                | Consultations, motifs, statuts, textes libres.                                | `Consultations`, `RegexConsultation`                                       |
| `document`                                    | Documents du dossier (courriers, comptes rendus, ordonnances…) et leur texte. | `RegexDocuments`                                                           |
| `medical_center`                              | Centres ipso.                                                                 | `Consultations`                                                            |
| `health_professional`                         | Professionnels de santé.                                                      | `Consultations`, `RegexDocuments`                                          |
| `regular_doctor_history`                      | Périodes de médecin traitant (MT / MTR).                                      | `MedecinTraitant`                                                          |
| `biometry`                                    | Mesures biométriques.                                                         | `Biometry`                                                                 |
| `form`, `form_answer`                         | Formulaires remplis par les patients et leurs réponses (scores).              | `Formulaire`                                                               |
| `patient_ald`                                 | Affections de longue durée.                                                   | `ALD`                                                                      |
| `patient_insurance`                           | Droits d'assurance maladie.                                                   | `Insurance`                                                                |
| `drug_prescription`, `drug_posology`          | Prescriptions et posologies.                                                  | `PrescriptionATC`                                                          |
| `patient_observation`                         | Rubriques texte du dossier (antécédents, mode de vie…).                       | `RegexPatientObservation`, `CIM10`, `CISP2`, `PaquetAnnees`                |
| `patient_condition`, `patient_condition_date` | Pathologies reconnues dans les antécédents et leurs dates.                    | `CIM10`, `CISP2`                                                           |
| `concept`, `concept_relationship`             | Terminologies (CIM10, CISP2, ipso) et correspondances.                        | `CIM10`, `CISP2`                                                           |
| `smoking`                                     | Tabagisme structuré.                                                          | `PaquetAnnees`                                                             |

Toutes les tables patient-dépendantes ont une colonne `patient_id`.

## `Data`

`requipso.data.Data` est le conteneur central, passé de bloc en bloc.

```
from requipso import Data

data = Data("/chemin/vers/final_data")    # ou "s3://bucket/prefix"
data.patient                               # pl.DataFrame de la table patient
data.get_table("consultation")
```

- À la construction, **aucune** table n'est lue, sauf la table `patient` quand `patient_ids` est une fraction. Chaque autre table est chargée en mémoire à son premier accès (`data.patient`, `data["consultation"]` ou `get_table`), puis conservée dans `data.data`. `Data(path, empty=True)` ne lit que le schéma (0 ligne) de la table demandée, utile pour des tests.
- `Data(path, patient_ids=serie)` restreint, au moment où chaque table est lue, les lignes dont `patient_id` est dans la série. Un nombre entre 0 et 1 tire cette fraction des `patient_id` (graine fixe) et lit pour cela la table `patient` dès la construction. Les tables sans colonne `patient_id` sont gardées entières.
- Les tables sont accessibles par attribut (`data.patient`), par index (`data["patient"]`) ou par `get_table`.

### Les résultats : `all_results`

`data.all_results` est un `defaultdict(dict)` indexé par nom de bloc :

```
data.all_results["adultes"]["post"]    # une ligne par patient : patient_id, adultes
data.all_results["adultes"]["dates"]   # une ligne par événement : patient_id, adultes, start_date, end_date
data.all_results["adultes"]["events"]  # une ligne par événement : patient_id, adultes, [start_date, end_date], context, produces_value
```

| Clé        | Contenu                                                                                                                                                                                                                                                                                                      | Présent                          |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| `"post"`   | Valeur finale par patient, après agrégation et `post_func`. Pour un `CombinedBlock`, contient aussi les colonnes des sous-blocs.                                                                                                                                                                             | Toujours                         |
| `"dates"`  | Événements datés retenus après `date_sql` (dates converties en `pl.Date`). Dans le pipeline d'inclusion, restreint aux patients ayant franchi l'étape.                                                                                                                                                       | Seulement si le bloc a des dates |
| `"events"` | Événements retenus après `date_sql`, avant agrégation, avec leur `context` (texte destiné à la relecture humaine) et `produces_value`. Couvre tous les patients d'entrée du bloc. Voir [Contexte de relecture](https://ipsosante.github.io/requipso/latest/technique/blocs-internes/#contexte-de-relecture). | Blocs `TableBlock` uniquement    |

`data.reset()` vide `all_results` ; l'application l'appelle avant chaque nouveau calcul d'inclusion.

### Sauvegarder une cohorte : `save_cohort`

```
data.save_cohort("/chemin/vers/cohorte", "adultes")
```

Écrit toutes les tables (celles de la source et celles déjà chargées dans `data.data`) dans un dossier **local** (un chemin `s3://` lève une `ValueError`), restreintes aux patients pour lesquels `all_results[étape]["post"]` est vrai. Les tables sans colonne `patient_id` sont copiées entières. Le dossier cible obtient ainsi la même structure que la source et peut être relu avec `Data(chemin)`. L'étape doit avoir été calculée (sinon `ValueError`), et le chemin cible ne peut pas être celui de la source.

## Entrées / sorties : `io.py`

`Data` délègue la lecture à un `BaseIO`, choisi selon le chemin :

| Classe    | Chemin               | Remarques                                                                                                 |
| --------- | -------------------- | --------------------------------------------------------------------------------------------------------- |
| `LocalIO` | Dossier local        | Liste `*.parquet` du dossier.                                                                             |
| `S3IO`    | `s3://bucket/prefix` | Utilise `boto3` ; exige `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` et `AWS_ENDPOINT_URL`. |

Les deux implémentent `list_tables`, `read_table(name, n_rows)` et `write_table(name, df)`.

## Google : `google.py`

`GoogleConnector` s'authentifie avec le **compte Google de l'utilisateur** (OAuth), via `get_user_credentials()` :

- le client OAuth est lu dans `google_oauth_client.json` (à la racine du dépôt, à côté du package `requipso`) ;
- au premier appel, un navigateur s'ouvre pour la connexion ; le jeton obtenu est mis en cache dans `~/.config/requipso/google_token.json` et rafraîchi automatiquement ensuite ;
- on peut aussi passer des identifiants déjà obtenus : `GoogleConnector(credentials=creds)`.

L'utilisateur doit avoir accès au dossier Drive Requipso (lecture pour les Sheets, édition pour `upload_file`).

- `list_sheets()` liste les Google Sheets du dossier Drive Requipso (`folder_id`).
- `set_spreadsheet(nom)` ouvre une feuille (via `gspread-pandas`).
- `open_sheet(onglet, header_rows=1)` lit un onglet en `pandas.DataFrame`. Le contenu transite par un CSV pour que pandas infère les types de façon homogène (nombres, booléens `TRUE`/`FALSE`) ; les cellules vides deviennent `None`.
- `upload_file(chemin, nom)` dépose ou remplace un fichier dans le dossier Drive et renvoie son URL.

Secret

`google_oauth_client.json` identifie l'application et peut être versionné : l'écran de consentement est « Interne », seuls les comptes `@ipsosante.fr` peuvent s'y connecter. En revanche, `google_token.json` donne accès au Drive de l'utilisateur et ne doit jamais être partagé.

Inférence de types par pandas

Le passage par CSV a une conséquence visible côté utilisateur : si une colonne ne contient que des nombres, pandas la lit en `int`/`float`, et les paramètres de type liste (`MultiStringParam`) échouent (`Input should be a valid list`). Voir le [guide utilisateur](https://ipsosante.github.io/requipso/latest/guide/parametres/#value-la-valeur-principale).
