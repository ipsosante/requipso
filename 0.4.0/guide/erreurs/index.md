# Erreurs fréquentes

Quand la feuille contient une erreur, l'application affiche un encadré rouge. Le message utile est en général **la dernière ligne**. Cette page regroupe les messages les plus courants et leur solution.

Retrouver un message

Utilisez la recherche de votre navigateur (`Ctrl`+`F` ou `Cmd`+`F`) avec un morceau du message d'erreur.

## Onglet `Project`

| Message                                             | Cause et solution                                                                                                          |
| --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `Reference date not found in 'Project' cell B1`     | La cellule B1 est vide. Saisissez la date de référence.                                                                    |
| `time data '…' does not match format '%d/%m/%Y'`    | La date de B1 n'est pas au format `JJ/MM/AAAA`. Corrigez-la (ex. `31/12/2024`).                                            |
| `Populations row not found in 'Project' row 2`      | L'onglet n'a pas de ligne 2, ou rien après la colonne A. Ajoutez `Populations` en A2 et les noms en B2, C2…                |
| `Expected cell A2 of 'Project' to be 'Populations'` | La cellule A2 doit contenir exactement `Populations`.                                                                      |
| `No populations found in 'Project' row 2`           | Aucune population en B2, C2… Ajoutez au moins un nom d'étape.                                                              |
| `Populations {…} not found in inclusion pipeline`   | Un nom de population ne correspond à aucun `block_name` de l'onglet `Inclusion` (attention aux majuscules et aux espaces). |

## Structure des onglets

| Message                                           | Cause et solution                                                                                                 |
| ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `Missing required pipeline columns: […]`          | Une colonne obligatoire a été renommée ou supprimée dans l'onglet `Inclusion`. Reprenez les en-têtes du template. |
| `Missing required descriptive columns: […]`       | Idem pour l'onglet `Descriptive_table`.                                                                           |
| `Sheet is empty` / `Descriptive sheet … is empty` | Aucune ligne n'a de `block_type`.                                                                                 |
| `Spreadsheet … not found`                         | La feuille n'est plus dans le dossier Drive Requipso.                                                             |

## Noms d'étapes et références

| Message                                                                     | Cause et solution                                                                                                                                                                   |
| --------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Unknown block type: '…'. Available: […]`                                   | Le `block_type` est mal orthographié. La liste des blocs valides est affichée dans le message (et dans le [catalogue](https://ipsosante.github.io/requipso/latest/blocs/index.md)). |
| `Step … already exists`                                                     | Deux étapes portent le même `block_name`. Les noms doivent être uniques.                                                                                                            |
| `Step … already exists in inclusion pipeline, use a different name`         | Une variable de `Descriptive_table` porte le nom d'une étape d'`Inclusion`. Renommez la variable.                                                                                   |
| `Parent step … not found`                                                   | Le `parent_step` ne correspond à aucune étape **située plus haut**. Vérifiez l'orthographe et l'ordre des lignes.                                                                   |
| `A parent step is not permitted for the first step`                         | La première étape ne doit pas avoir de `parent_step`.                                                                                                                               |
| `reference_date_block '…' not found — it must appear earlier in the sheet.` | Le bloc de référence n'existe pas ou est défini plus bas. Déplacez-le au-dessus.                                                                                                    |
| `KeyError: 'dates'`                                                         | Le `reference_date_block` désigne un bloc **sans dates** (ex. `Genre`), ou un groupe dont aucune ligne n'est cochée dans `expose_date_for_future_references`.                       |

## Groupes de lignes

| Message                                                    | Cause et solution                                                                                                                                                             |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Invalid operator None in block '…'`                       | Une ligne sans `block_name` est rattachée au groupe précédent mais n'a pas d'`operator`. Soit vous avez oublié le `block_name` d'une nouvelle étape, soit l'opérateur manque. |
| `Invalid operator 'and' in block '…'`                      | L'opérateur doit être `AND` ou `OR`, en majuscules.                                                                                                                           |
| `Invalid expose_date_for_future_references … in block '…'` | Sur les lignes 2, 3… d'un groupe, la colonne doit être une case à cocher (`TRUE`/`FALSE`).                                                                                    |

## Blocs détachés, `Score` et `Negation`

Voir [Score](https://ipsosante.github.io/requipso/latest/guide/onglet-inclusion/#score) et [Negation](https://ipsosante.github.io/requipso/latest/guide/onglet-inclusion/#negation).

| Message                                                                   | Cause et solution                                                                                                      |
| ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `Pipeline has no inclusion steps (all blocks have parent_step = '-')`     | Toutes les lignes de `Inclusion` sont des blocs détachés. Il faut au moins une étape sans `-` dans `parent_step`.      |
| `Parent step '…' is a detached block and cannot be used as a parent step` | Le `parent_step` désigne un bloc détaché (`-`), qui n'est pas dans le flowchart. Choisissez une étape du flowchart.    |
| `'excluded_text' must be empty for detached blocks`                       | Un bloc détaché (`-`) n'a pas de boîte d'exclusion. Videz `excluded_text`.                                             |
| `Score needs block names in 'value'`                                      | `value` est vide. Listez les critères, séparés par \`                                                                  |
| `block '…' not found — it must appear earlier in the sheet.`              | Un nom de `value` (`Score`) ne correspond à aucun bloc défini plus haut. Vérifiez l'orthographe et l'ordre des lignes. |
| `'…' is an inclusion pipeline step and cannot be used in Score`           | `Score` cite une étape du flowchart. Mettez `-` dans le `parent_step` de ce critère pour en faire un bloc détaché.     |
| `Score requires a boolean 'post_func' here`                               | Dans `Inclusion`, ou dans un groupe `AND`/`OR`, `Score` doit avoir une condition (ex. `x >= 3`).                       |
| `Score only uses 'value' and 'post_func', leave empty: […]`               | Videz les colonnes listées (`agg_func`, `date_sql`, `supplementary_params`…).                                          |
| `Duplicate block '…' in Score '…'`                                        | Le même critère apparaît deux fois dans `value`.                                                                       |
| `Score '…' cannot reference a block with the same name`                   | `Score` se cite lui-même dans `value`.                                                                                 |
| `Score '…': block '…' must produce a boolean column`                      | Un critère ne renvoie pas vrai/faux. Ajoutez une condition dans son `post_func` (ex. `x >= 140`).                      |
| `Negation needs the step to negate in 'value'`                            | `value` est vide. Indiquez le `block_name` de l'étape à inverser.                                                      |
| `step '…' not found — it must appear earlier in the sheet.`               | L'étape citée dans `value` (`Negation`) n'existe pas ou est définie plus bas.                                          |
| `the first step ('…') cannot be negated`                                  | La première étape n'a pas de parent : rien à partager en deux branches.                                                |
| `'…' is a detached block (parent_step = '-') and cannot be negated`       | Seule une étape du flowchart peut être inversée.                                                                       |
| `leave 'parent_step' empty, the parent of '…' ('…') is used`              | Videz `parent_step` sur la ligne `Negation` : son parent est forcément celui de l'étape inversée.                      |
| `'excluded_text' must be empty for Negation`                              | Videz `excluded_text` sur la ligne `Negation`.                                                                         |
| `step '…' is split into two branches, its 'excluded_text' must be empty`  | L'étape inversée a un `excluded_text`. Videz-le : ses patients non retenus sont dans la branche « No ».                |
| `Negation only uses 'value', leave empty: […]`                            | Videz les colonnes listées (`post_func`, `date_sql`, `supplementary_params`…).                                         |
| `Negation cannot be grouped`                                              | Une ligne `Negation` est suivie de lignes de continuation (`operator`). `Negation` s'utilise seule.                    |
| `Negation can only be used alone, in the 'Inclusion' sheet.`              | `Negation` est utilisée dans `Descriptive_table` ou dans un groupe `AND`/`OR` d'une autre étape.                       |

## Paramètres

| Message                                                 | Cause et solution                                                                                                                                                                                                 |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Field required` (sur `value`)                          | Ce bloc exige une `value` (ex. `Biometry` : le libellé de la mesure).                                                                                                                                             |
| `Input should be a valid list` (sur `value`)            | La valeur a été lue comme un nombre (ex. code postal seul). Écrivez-la sous forme de liste : `["75011"]`. Voir [value](https://ipsosante.github.io/requipso/latest/guide/parametres/#value-la-valeur-principale). |
| `Extra inputs are not permitted`                        | Un nom de paramètre de `supplementary_params` n'existe pas pour ce bloc. Vérifiez la fiche du bloc.                                                                                                               |
| `Must contain 'start_date' or 'end_date'`               | `date_sql` ou `reference_date_sql` ne mentionne aucune date.                                                                                                                                                      |
| `cannot compare 'date/datetime/time' to a string value` | Une date fixe est écrite comme un texte. Écrivez `DATE '2024-01-01'`.                                                                                                                                             |
| `unsupported function 'mean'`                           | Utilisez `AVG(x)`. Voir les [fonctions disponibles](https://ipsosante.github.io/requipso/latest/guide/parametres/#agg_func-resumer-plusieurs-evenements).                                                         |
| `SQLSyntaxError` / `SQLInterfaceError`                  | La formule `agg_func`, `post_func` ou `date_sql` est mal écrite (parenthèse, guillemet ou mot-clé manquant).                                                                                                      |
| `Specified edsnlp pipe '…' not found in edsnlp.pipes.`  | Le nom après `edsnlp.` ne correspond à aucun pipeline NLP. Voir [Recherche dans le texte libre](https://ipsosante.github.io/requipso/latest/blocs/regex-nlp/index.md).                                            |

## Tableau descriptif

| Message                                                                                          | Cause et solution                                                                                                       |
| ------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| `Invalid variable_type '…'`                                                                      | `variable_type` doit valoir `boolean`, `numerical` ou `categorical`.                                                    |
| `Column … is not numeric (got Boolean), but variable_type is numerical. Maybe check post_func ?` | La valeur par défaut de `post_func` transforme le nombre en vrai/faux. Écrivez `post_func = x`.                         |
| `Column … is not boolean (got …), but variable_type is boolean.`                                 | La valeur finale n'est pas vrai/faux. Ajoutez une condition dans `post_func` (ex. `x >= 1`) ou changez `variable_type`. |

## Les effectifs semblent faux

Pas de message d'erreur, mais un résultat surprenant ? Quelques pistes :

- **Une étape à 0 patient** : vérifiez la `value` (codes avec la bonne casse, ex. `E11` et non `e11`), et le `date_sql` (une période trop étroite).
- **Un `date_sql` sans effet** : sur un bloc sans dates (`Genre`, `Departement`, `CodePostal`, `RegexPatientObservation`), `date_sql` est ignoré sans message d'erreur.
- **Trop de patients exclus après une branche** : un `parent_step` vide désigne l'étape écrite juste au-dessus, pas forcément celle de votre branche.
- **Beaucoup de `missing`** dans le tableau : c'est normal pour les blocs qui comptent des événements, voir [`COALESCE`](https://ipsosante.github.io/requipso/latest/guide/onglet-tableau-descriptif/#boolean).
- **La date de référence a changé mais pas les effectifs** : rechargez la page de l'application (voir [Recalcul automatique](https://ipsosante.github.io/requipso/latest/guide/application/#recalcul-automatique)).
