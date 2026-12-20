# Utiliser l'application

L'application Requipso s'ouvre dans le navigateur (voir [Démarrage](https://ipsosante.github.io/requipso/latest/guide/demarrage/#4-lancer-lapplication)). Elle se lit de haut en bas : chaque section n'apparaît que lorsque la précédente est complète.

## 1. Choisir le dossier de données

**Source des données** : **Local** ou **S3**.

En **Local**, le sélecteur **« choisir le dossier local contenant les données »** permet de naviguer dans vos dossiers. Sélectionnez le dossier qui contient les fichiers `.parquet` (par ex. `patient.parquet`). Il s'ouvre à côté du dernier dossier local utilisé.

En **S3**, renseignez le **profil AWS** (les profils de `~/.aws/credentials`), la **région** (par exemple `fr-par`) et l'**endpoint** (par exemple `https://s3.fr-par.scw.cloud`). Le sélecteur **« choisir le dossier S3 contenant les données »** liste alors les buckets, puis les dossiers. Le dernier dossier S3 est rouvert s'il existe encore.

La source, le profil, la région, l'endpoint, le dossier et la feuille sont mémorisés pour le prochain lancement.

- Le chargement des données en mémoire prend quelques secondes à quelques minutes selon la machine.

## 2. Choisir le Google Sheet

La liste **« choisir le Google Sheet »** affiche toutes les feuilles du dossier Drive Requipso. La dernière feuille utilisée est présélectionnée.

Tant que le dossier et la feuille ne sont pas choisis, l'application affiche « renseigner le dossier contenant les données et choisir le Google Sheet pour continuer ».

Une fois les deux choisis, l'application rappelle le dossier et un lien vers la feuille, affiche le curseur **« fraction de patients »** (de 0 à 1, par pas de 0,01, valeur 1 par défaut) et le bouton vert **« (re)lancer la pipeline »**. La fraction est la part des `patient_id` sur laquelle la pipeline tourne. La modifier, puis recliquer, relance le calcul sur ce sous-ensemble.

## 3. Lancer le calcul

Cliquez sur **« (re)lancer la pipeline »**. Requipso relit **à chaque clic** le contenu de la feuille : vous pouvez donc modifier la feuille, puis recliquer, sans relancer l'application.

1. **Inclusion** : une barre de progression `inclusion ...` affiche chaque étape et son effectif (`bloc adultes : 52000 patients`). Le flowchart est ensuite dessiné et déposé sur le Drive.
1. **Tableau descriptif** : une barre `tableau descriptif ...` affiche chaque variable calculée. Le résultat est écrit dans l'onglet `🔒 Results` de la feuille.
1. **Résultats** : l'application affiche les liens vers le tableau et le flowchart, puis le flowchart et le tableau eux-mêmes.

Les blocs NLP sont plus lents

Les blocs qui analysent du texte libre (`RegexConsultation`, `RegexDocuments`, `RegexPatientObservation`, `PaquetAnnees`) peuvent prendre plusieurs minutes sur toute la base. Placez-les de préférence **après** des étapes qui réduisent déjà la population : ils ne traitent que les patients retenus par l'étape parente.

### Recalcul automatique

Si l'onglet `Inclusion` n'a pas changé depuis le dernier calcul, l'application affiche « pipeline déjà exécutée, pas de recalcul nécessaire » et ne recalcule que le tableau descriptif. C'est pratique pour ajuster le tableau sans attendre l'inclusion.

Seul l'onglet `Inclusion` est surveillé. Si vous changez **uniquement** la date de référence (onglet `Project`), **rechargez la page** du navigateur pour forcer un recalcul complet.

### En cas d'erreur

Si quelque chose ne va pas dans la feuille, l'application affiche un encadré rouge avec le message d'erreur. Le message utile est en général la **dernière ligne**. La page [Erreurs fréquentes](https://ipsosante.github.io/requipso/latest/guide/erreurs/index.md) explique les messages les plus courants.

Le message « pipeline non exécutée, pas de tableau descriptif disponible » signifie que l'inclusion n'a pas abouti : corrigez d'abord l'onglet `Inclusion`. Si l'inclusion réussit mais que le tableau descriptif échoue, l'encadré rouge apparaît dans la section du tableau : corrigez l'onglet `Descriptive_table` puis recliquez.

## 4. Télécharger une liste de patients

Après un calcul réussi, la section **Liste de patients** permet d'exporter les patients retenus à une étape :

1. **« choisir l'étape »** : une étape de l'onglet `Inclusion` ;
1. **« clé de permutation des ID patients (1Password) »** (optionnelle) : la clé numérique stockée dans 1Password ;
1. **« télécharger la liste des patients (CSV) »** : télécharge `patients.csv`.

| Colonne               | Contenu                                                                             |
| --------------------- | ----------------------------------------------------------------------------------- |
| `patient_id`          | Identifiant pseudonymisé (permuté avec la clé). Absente si aucune clé n'est saisie. |
| `shuffled_patient_id` | Identifiant interne RED d'origine.                                                  |
| `patient_identifier`  | Trigramme du patient visible dans le dossier médical.                               |

Données identifiantes

Ce fichier permet de retrouver les patients dans le dossier médical. Il doit être manipulé et stocké selon les règles de protection des données de santé en vigueur.

## 5. Sauvegarder une cohorte

La section **Sauvegarder une cohorte** écrit toutes les tables RED, restreintes aux patients retenus à une étape, dans un dossier de votre ordinateur :

1. **« choisir l'étape »** : une étape de l'onglet `Inclusion` ;
1. **« choisir le dossier local où créer la cohorte »** : le dossier parent ;
1. **« nom du dossier de la cohorte »** (optionnel) : par défaut `<google sheet>_<étape>` ;
1. **« sauvegarder la cohorte »** : crée le dossier et y écrit un fichier parquet par table.

Le dossier obtenu a la même structure que les données d'origine : il peut être choisi comme dossier de données lors d'un prochain lancement. Si une fraction de patients est sélectionnée, seule cette fraction est sauvegardée.

Données de santé

La cohorte contient des données de santé à caractère personnel. Choisissez un dossier conforme aux règles de protection des données de santé en vigueur, et ne la copiez pas hors de cet environnement.
