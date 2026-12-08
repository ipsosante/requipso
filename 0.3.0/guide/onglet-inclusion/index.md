# Onglet `Inclusion`

L'onglet `Inclusion` décrit le **flowchart d'inclusion** : une suite d'étapes, chacune ne gardant qu'une partie des patients de l'étape précédente.

## Le principe

- Chaque **étape** est une boîte du flowchart. Elle est définie par une ligne (ou un [groupe de lignes](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/index.md)) de l'onglet.
- Une étape applique un **bloc** (ex. `Age`) qui calcule une valeur par patient, puis une condition (ex. `x>=18`) qui dit si le patient est **retenu** (`TRUE`) ou **exclu** (`FALSE` ou vide).
- Une étape n'est évaluée que sur les patients **retenus par son étape parente**. Le nombre affiché `(n=…)` est le nombre de patients retenus ; la boîte « Excluded » affiche la différence avec le parent.
- Tout en haut, une boîte `Patients` indique le nombre total de patients de la base.

Une étape d'inclusion doit renvoyer vrai/faux

Dans l'onglet `Inclusion`, la valeur finale d'un bloc (après `post_func`) doit être un booléen. Les valeurs par défaut des blocs sont prévues pour ça (ex. `Age` → `x>=18`, `CIM10` → `x>=1`, c'est-à-dire « au moins un code trouvé »).

## Les colonnes

| Colonne                             | Obligatoire      | Description                                                                                                                                                                                                                          |
| ----------------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `block_name`                        | Oui              | Nom **unique** de l'étape. Il sert à y faire référence ailleurs (`parent_step`, `reference_date_block`, populations). Préférez des noms courts sans caractères spéciaux (ex. `adultes`, `diabete_t2`).                               |
| `block_type`                        | Oui              | Le bloc à utiliser, par ex. `Age`, `CIM10`, `Consultations`. Voir le [catalogue](https://ipsosante.github.io/requipso/latest/blocs/index.md). Une ligne sans `block_type` est ignorée.                                               |
| `parent_step`                       | Non              | Le `block_name` de l'étape parente. **Vide = l'étape définie juste au-dessus dans la feuille.** Doit rester vide pour la toute première étape. **`-`** = critère détaché, hors flowchart, utilisable dans un bloc [`Score`](#score). |
| `text`                              | Non              | Texte affiché dans la boîte du flowchart (ex. `Patients majeurs`).                                                                                                                                                                   |
| `excluded_text`                     | Non              | Texte de la boîte d'exclusion à droite (ex. `Mineurs`). Vide = pas de boîte d'exclusion.                                                                                                                                             |
| `operator`                          | Pour les groupes | `AND` ou `OR`, uniquement sur les lignes 2, 3… d'un groupe. Voir [Combiner des blocs](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/index.md).                                                                    |
| `expose_date_for_future_references` | Pour les groupes | Case à cocher. Dans un groupe, indique si les dates de cette ligne sont utilisables par `reference_date_block`. Voir [Combiner des blocs](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/#dates-dun-groupe).       |
| `value`                             | Selon le bloc    | La valeur principale du bloc (codes CIM10, libellé de biométrie…). Pour `Negation`, le nom de l'étape à inverser ; pour `Score`, les noms des critères à compter.                                                                    |
| `agg_func`                          | Non              | Comment résumer plusieurs événements d'un patient (ex. `COUNT(x)`). Nécessaire pour les blocs de type `event` (qui peuvent produire plus d'une valeur par patient)                                                                   |
| `post_func`                         | Non              | La condition finale (ex. `x>=18`).                                                                                                                                                                                                   |
| `date_sql`                          | Non              | Filtre temporel sur les événements.                                                                                                                                                                                                  |
| `reference_date_block`              | Non              | Étape antérieure fournissant une date de référence propre à chaque patient.                                                                                                                                                          |
| `reference_date_sql`                | Non              | Quelle date prendre dans `reference_date_block` (défaut `MIN(start_date)`).                                                                                                                                                          |
| `supplementary_params`              | Non              | Paramètres spécifiques au bloc, au format `{"nom": valeur}`.                                                                                                                                                                         |

Les colonnes `value` à `supplementary_params` sont détaillées dans [Paramètres des blocs](https://ipsosante.github.io/requipso/latest/guide/parametres/index.md).

## Exemple : une chaîne simple

| block_name | parent_step | text                      | excluded_text               | block_type      | value | post_func | date_sql                                                                            |
| ---------- | ----------- | ------------------------- | --------------------------- | --------------- | ----- | --------- | ----------------------------------------------------------------------------------- |
| `vivants`  |             | Patients vivants          | Décédés                     | `EstVivant`     |       |           |                                                                                     |
| `adultes`  |             | Patients majeurs          | Mineurs                     | `Age`           |       |           |                                                                                     |
| `diabete`  |             | Diabète de type 2         | Sans diabète T2             | `CIM10`         | `E11` |           |                                                                                     |
| `suivis`   |             | Consultation dans l'année | Pas de consultation récente | `Consultations` |       |           | `start_date >= reference_date - INTERVAL '1 year' AND start_date <= reference_date` |

`parent_step` est vide partout : chaque étape s'enchaîne sur la précédente. Le flowchart obtenu est :

```
flowchart TB
    p["Patients (n=…)"] --> v["Patients vivants (n=…)"]
    v --> a["Patients majeurs (n=…)"]
    a --> d["Diabète de type 2 (n=…)"]
    d --> s["Consultation dans l'année (n=…)"]
    v -.-> e1["Excluded : Mineurs"]
    a -.-> e2["Excluded : Sans diabète T2"]
    d -.-> e3["Excluded : Pas de consultation récente"]
```

## Exemple : des branches

Pour séparer un groupe en plusieurs sous-groupes (« bras »), donnez à plusieurs étapes le **même parent** :

| block_name    | parent_step | text               | block_type | value | post_func        |
| ------------- | ----------- | ------------------ | ---------- | ----- | ---------------- |
| `adultes`     |             | Patients majeurs   | `Age`      |       |                  |
| `femmes`      | `adultes`   | Femmes             | `Genre`    |       | `x = 'féminin'`  |
| `hommes`      | `adultes`   | Hommes             | `Genre`    |       | `x = 'masculin'` |
| `hommes_diab` | `hommes`    | Hommes diabétiques | `CIM10`    | `E11` |                  |

`femmes` et `hommes` sont côte à côte sous `adultes`, et `hommes_diab` poursuit la branche `hommes`.

Attention au `parent_step` vide après une branche

Un `parent_step` vide signifie « l'étape **écrite juste au-dessus dans la feuille** », pas « la dernière étape de la branche principale ». Après avoir défini des branches, renseignez toujours explicitement `parent_step`.

## Exemple : « si … sinon … » avec `Negation`

Pour un arbre de décision (« si le patient est diabétique, appliquer ces étapes, sinon celles-ci »), utilisez le bloc `Negation`. Une étape `Negation` garde les patients de l'étape parente que l'étape indiquée dans `value` **n'a pas retenus** (y compris ceux pour lesquels elle ne trouve rien). Elle est placée automatiquement à côté de cette étape, sous le **même parent**.

| block_name    | parent_step | text             | block_type        | value     | post_func |
| ------------- | ----------- | ---------------- | ----------------- | --------- | --------- |
| `adultes`     |             | Patients majeurs | `Age`             |           |           |
| `diabete`     |             | Diabétiques      | `CIM10`           | `E11`     |           |
| `insuline`    |             | Sous insuline    | `PrescriptionATC` | `A10A`    |           |
| `non_diabete` |             | Non diabétiques  | `Negation`        | `diabete` |           |
| `ages`        |             | 50 ans et plus   | `Age`             |           | `x>=50`   |

```
flowchart TB
    a["Patients majeurs (n=…)"] --> q{"Diabétiques"}
    q --> d["Yes (n=…)"]
    q --> nd["No (n=…)"]
    d --> i["Sous insuline (n=…)"]
    nd --> g["50 ans et plus (n=…)"]
```

`diabete` et `non_diabete` partagent les patients de `adultes` : leurs effectifs s'additionnent. `ages` s'enchaîne sur `non_diabete` (l'étape juste au-dessus).

Dans le flowchart, les deux étapes sont remplacées par un losange portant le `text` de l'étape inversée (`Diabétiques`), avec une sortie « Yes » en bas à gauche et « No » en bas à droite, chacune avec son effectif. Le `text` de l'étape `Negation` n'est pas affiché.

Règles du bloc `Negation` :

- `value` contient le `block_name` de l'étape à inverser, définie **plus haut**. Cette étape peut être un [groupe de lignes](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/index.md) mais pas la première étape de l'onglet.
- `parent_step` reste vide : le parent est celui de l'étape inversée.
- `excluded_text` reste vide, sur l'étape `Negation` **et** sur l'étape inversée : les patients non retenus d'une branche ne sont pas exclus, ils sont dans l'autre branche.
- Les autres colonnes de paramètres (`post_func`, `date_sql`, `supplementary_params`…) restent vides, et `Negation` ne peut pas être groupée avec d'autres lignes.
- Une étape `Negation` n'a pas de dates : elle ne peut pas servir de `reference_date_block`.
- Elle n'est utilisable que dans l'onglet `Inclusion`. Comme toute étape, elle peut servir de population pour le tableau descriptif.

## Exemple : « au moins *k* critères sur *n* » avec `Score`

Pour retenir les patients qui remplissent **au moins *k *critères parmi* n*** (par exemple au moins 3 critères sur 7, comme pour un syndrome métabolique ou un score diagnostique) :

1. Définissez chaque critère comme un **bloc détaché** en écrivant **`-`** dans `parent_step`. Un bloc détaché n'apparaît pas dans le flowchart et ne casse pas l'enchaînement des étapes ; il peut lui-même être un [groupe de lignes](https://ipsosante.github.io/requipso/latest/guide/combiner-blocs/index.md) (`AND`/`OR`).
1. Ajoutez ensuite une étape de type **`Score`** qui liste ces critères dans `value` (séparés par `|` ou `,`) et fixe le seuil dans `post_func` (ex. `x >= 3`).

| block_name     | parent_step | operator | text               | excluded_text | block_type     | value                     | post_func  |
| -------------- | ----------- | -------- | ------------------ | ------------- | -------------- | ------------------------- | ---------- |
| `adultes`      |             |          | Patients majeurs   | Mineurs       | `Age`          |                           |            |
| `crit_diab`    | `-`         |          |                    |               | `CIM10`        | `E11`                     |            |
|                |             | `OR`     |                    |               | `CISP2`        | `T90`                     |            |
| `crit_hta`     | `-`         |          |                    |               | `Biometry`     | `blood_pressure_systolic` | `x >= 140` |
| `crit_obesite` | `-`         |          |                    |               | `Biometry`     | `bmi`                     | `x >= 30`  |
| `crit_tabac`   | `-`         |          |                    |               | `PaquetAnnees` |                           | `x >= 10`  |
| `score_metabo` |             |          | ≥ 3 critères sur 4 | < 3 critères  | `Score`        | \`crit_diab               | crit_hta   |

`score_metabo` a `parent_step` vide : il s'enchaîne directement sur `adultes` (les blocs `-` ne modifient pas l'étape précédente), évalue les 4 critères sur les patients de `adultes`, puis ne garde que ceux qui remplissent au moins 3 critères. Dans le flowchart, seule la boîte `score_metabo` apparaît.

Règles des blocs détachés (`parent_step = -`) et du bloc `Score` :

- chaque critère doit renvoyer un booléen (`TRUE`/`FALSE`, les valeurs vides comptent comme `FALSE`) ;
- `excluded_text` doit rester vide sur un bloc détaché (`-`), et un bloc détaché ne peut pas servir de `parent_step` ni être visé par `Negation` ;
- l'onglet doit contenir au moins une étape qui n'est pas détachée ;
- dans l'onglet `Inclusion`, `Score` n'accepte que des blocs détachés définis **plus haut** dans `value`, et `post_func` est obligatoire (ex. `x >= 3`) ; les autres colonnes de paramètres (`agg_func`, `date_sql`, `reference_date_block`, `supplementary_params`…) restent vides ;
- un même critère ne peut pas apparaître deux fois dans `value`, et `Score` ne peut pas se citer lui-même ;
- un bloc `Score` peut lui-même être utilisé dans un groupe (`AND`/`OR`), inversé par `Negation`, ou déclaré avec `parent_step = -` pour composer un score de scores ;
- si au moins un critère porte des dates, `Score` expose l'union des dates des critères remplis pour les patients retenus (utilisable comme `reference_date_block`).

Dans l'onglet `Descriptive_table`, `Score` peut aussi compter ces mêmes critères détachés (ou des variables booléennes définies plus haut dans `Descriptive_table`) : laissez `post_func` vide (ou `x`) avec `variable_type = numerical` pour décrire le score brut `0..n`, ou renseignez `post_func = x >= 3` avec `variable_type = boolean`.

## Bonnes pratiques

- **Construisez progressivement** : ajoutez une étape, lancez, vérifiez les effectifs, puis continuez.
- **Gardez des noms stables** : les noms d'étapes sont réutilisés dans les populations et les références de date ; les renommer oblige à mettre à jour ces références.
- Une étape ne peut référencer (en `parent_step` ou `reference_date_block`) qu'une étape **située plus haut** dans la feuille.
