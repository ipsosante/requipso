# Les blocs : fonctionnement interne

Tout le code est dans `requipso/pipes/base.py`.

## Hiérarchie

```
classDiagram
    class BaseBlock {
        <<abstract>>
        +name: str
        +has_date: bool
        +execute(data, reference_date, patient_ids) Data
    }
    class TableBlock~ParamsT~ {
        <<abstract>>
        +config: BlockConfig
        +params: ParamsT
        +reference_date: DataFrame
        +transform(**tables) DataFrame
        +get_tables()
        +set_reference_date()
        +filter_date()
    }
    class CombinedBlock {
        +blocks: list~BaseBlock~
        +operator: list
        +expose_date_for_future_references: list~bool~
    }
    class Score {
        +blocks: list~BaseBlock~
        +post_func: TransformFunc
        +expose_date_for_future_references: list~bool~
    }
    class Negation {
        +target: BaseBlock
    }
    class BlockConfig {
        +output_type: OutputType
        +block_type: patient or event
        +date_column: str or tuple or None
        +description: str
    }
    BaseBlock <|-- TableBlock
    BaseBlock <|-- CombinedBlock
    BaseBlock <|-- Score
    BaseBlock <|-- Negation
    TableBlock --> BlockConfig
    CombinedBlock o-- BaseBlock
    Score o-- BaseBlock
    Negation --> BaseBlock
    TableBlock <|-- Age
    TableBlock <|-- CIM10
    TableBlock <|-- Consultations
```

- **`BaseBlock`** définit l'interface commune : `execute(data, reference_date, patient_ids) -> Data`. Pipelines, `CombinedBlock` et `Score` ne manipulent que cette interface.
- **`TableBlock[ParamsT]`** est la base des blocs concrets, qui lisent des tables brutes. Il est générique sur sa classe de paramètres : `class Age(TableBlock[AgeParams])`. C'est ce paramètre générique que lisent `PipelineBuilder` et `signature_exporter` pour savoir quels paramètres instancier.
- **`CombinedBlock`** compose plusieurs blocs booléens avec `AND` / `OR`. Il peut contenir d'autres `CombinedBlock` ou `Score`.
- **`Score`** exécute plusieurs blocs booléens sur les mêmes `patient_ids`, compte combien sont vrais par patient (`0..len(blocks)`), puis applique optionnellement `post_func` (ex. `x >= 3`).
- **`Negation`** est le complément d'une autre étape par rapport à son parent, pour les branches « sinon » (voir [Le pipeline](https://ipsosante.github.io/requipso/latest/technique/pipeline/#branche-sinon-negation)).

## `BlockConfig`

Chaque bloc concret déclare un attribut de classe `config` :

```
class Age(TableBlock[AgeParams]):
    config = BlockConfig(
        output_type=OutputType.NUMBER,
        block_type="patient",
        date_column="patient_birth_date",
        description="Retourne l'âge du patient en années au moment de la référence.",
    )
```

| Champ         | Rôle                                                                                                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `output_type` | Type de la valeur produite par `transform` (`BOOLEAN`, `NUMBER`, `STRING`, `CATEGORY`). Documentaire aujourd'hui : il n'est pas vérifié à l'exécution.                  |
| `block_type`  | `"patient"` (une ligne par patient) ou `"event"` (plusieurs lignes, à agréger). Documentaire.                                                                           |
| `date_column` | `None` (pas de date), un nom de colonne (date ponctuelle : début = fin) ou un tuple `(début, fin)`. Active `has_date`, le filtrage `date_sql` et le stockage des dates. |
| `description` | Affichée dans `🔒 Blocks` et dans cette documentation. **En français, destinée aux utilisateurs.**                                                                      |

## Cycle d'exécution de `TableBlock.execute`

```
sequenceDiagram
    participant P as Pipeline
    participant B as TableBlock
    participant D as Data
    P->>B: execute(data, reference_date, patient_ids)
    B->>B: noms des tables = arguments de transform()
    B->>D: get_tables(noms, patient_ids)
    B->>B: set_reference_date(data, reference_date)
    B->>B: df = transform(**tables)
    B->>B: ajoute start_date / end_date (end_date vide = aujourd'hui)
    alt has_date
        B->>B: filter_date(df) avec date_sql
        B->>B: tri par patient_id, date
        B->>D: all_results[name]["dates"] = df
    end
    opt agg_func
        B->>B: group_by(patient_id).agg(agg_func(x))
    end
    B->>D: all_results[name]["events"] = événements + context + produces_value
    B->>B: jointure gauche avec tous les patients d'entrée
    opt post_func
        B->>B: post_func(x)
    end
    B->>D: all_results[name]["post"] = df
    B-->>P: data
```

Points importants :

1. **Les tables sont déduites de la signature.** `inspect.signature(self.transform)` donne les noms des arguments, qui sont les noms des tables. Elles sont filtrées sur `patient_ids` (les patients retenus par l'étape parente) si elles ont une colonne `patient_id`.
1. **`transform` renvoie** un DataFrame contenant au moins `patient_id` et une colonne nommée `self.name` (la valeur `x`), plus les colonnes de date déclarées dans `config.date_column`.
1. **Les dates** sont recopiées dans `start_date` / `end_date`. Une `end_date` vide est remplacée par la date du jour (événement en cours).
1. **`filter_date`** joint la date de référence par patient (`reference_date`) puis applique `pl.sql_expr(date_sql)`. Si les dates portent un fuseau horaire, `reference_date` est aligné dessus. Sans `has_date`, `date_sql` n'est jamais évalué.
1. **Le tri** par `patient_id` puis date de début garantit le sens de `FIRST(x)` / `LAST(x)`.
1. **L'agrégation** n'a lieu que si `agg_func` est défini : `group_by("patient_id").agg(agg_func(pl.col(name)))`.
1. **La jointure gauche** sur la liste des patients d'entrée (ou tous les patients) garantit une ligne par patient ; les patients sans ligne ont `null`.
1. **`post_func`** est appliqué colonne entière, nulls compris.

## Contexte de relecture

Pour la relecture par des annotateurs, chaque bloc renvoie une colonne `context` : un court texte multi-ligne qui montre la donnée source derrière `x` (date de naissance pour `Age`, extrait de texte pour les blocs regex, posologie pour les prescriptions…). `execute` la range, avec les événements retenus après `date_sql`, dans `all_results[name]["events"]` :

| Colonne                  | Contenu                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `patient_id`, `name`     | Le patient et la valeur `x` de l'événement (avant agrégation).                                                                                                                                                                                                                                                                                                           |
| `start_date`, `end_date` | Si le bloc est daté.                                                                                                                                                                                                                                                                                                                                                     |
| `context`                | Texte de relecture, `null` si le bloc n'en fournit pas.                                                                                                                                                                                                                                                                                                                  |
| `produces_value`         | Vrai pour les événements à l'origine de la valeur du patient : le premier / dernier événement (ordre des dates) pour `FIRST(x)` / `LAST(x)` ; les événements égaux à la valeur agrégée pour les autres agrégations qui choisissent un événement (`MAX(x)`, `MIN(x)`…, ex-aequo compris) ; sinon (`COUNT(x)`, `SUM(x)`, pas d'`agg_func`) tous les événements du patient. |

`context` n'est pas recopié dans `post`. Les helpers de `requipso/pipes/context.py` construisent ce texte : `field("Libellé", col)` donne une ligne `Libellé : valeur` (ou rien si la valeur est nulle), `lines(...)` les assemble, `period`, `fmt_date` et `yes_no` formatent dates et booléens, et `highlight` / `highlight_expr` extraient les 2 phrases autour d'une position de texte en encadrant le passage par `<<<` et `>>>`. `merge_contexts` déduplique comme `unique()` en concaténant les contextes fusionnés (utilisé par `CIM10` / `CISP2` pour ne pas changer leur `COUNT(x)`).

Les blocs composites (`CombinedBlock`, `Score`, `Negation`) n'ont pas d'`events` : on relit ceux de leurs sous-blocs.

Ces contextes contiennent du texte médical des patients : ils suivent les mêmes règles que les exports RED (pas de sortie de l'environnement). Ils sont construits à partir des colonnes pseudonymisées, jamais des colonnes `_ident`.

## Résolution de la date de référence

`set_reference_date` fixe `self.reference_date`, un DataFrame `(patient_id, reference_date)` :

```
flowchart TD
    start{"params.reference_date_block<br/>défini ?"}
    start -->|oui| ref["all_results[bloc]['dates']<br/>group_by(patient_id)<br/>.agg(reference_date_sql)"]
    start -->|non| kind{"type de reference_date"}
    kind -->|datetime| lit["même date pour tous<br/>les patients de data.patient"]
    kind -->|DataFrame| df["DataFrame fourni<br/>(1 ligne par patient)"]
    kind -->|None| none["pas de date de référence"]
```

- `reference_date_sql` vaut `MIN(start_date)` par défaut ; c'est une **agrégation** SQL évaluée par patient sur les dates du bloc référencé.
- Les patients absents du bloc référencé n'ont pas de date de référence : la jointure gauche de `filter_date` leur donne `null` et toute comparaison les élimine.
- Si le bloc référencé n'a pas de dates, `all_results[bloc]["dates"]` n'existe pas : `KeyError`.

## `CombinedBlock`

```
CombinedBlock(
    blocks=[CIM10(params=...), CISP2(params=...)],
    operator=["OR"],                          # len(blocks) - 1, ou une seule chaîne
    name="diabete",
    expose_date_for_future_references=[True, True],
)
```

- Le nom par défaut est construit à partir des sous-blocs : `(_A_OR_B)`.
- `execute` exécute chaque sous-bloc sur les **mêmes** `patient_ids`, puis joint leurs colonnes `post` et calcule l'expression **de gauche à droite sans priorité** : `((A op1 B) op2 C)`. Les nulls sont remplacés par `False`.
- `store_intermediate_results=True` (défaut) conserve les colonnes des sous-blocs dans `all_results[name]["post"]`.
- **Dates** : pour chaque sous-bloc daté dont `expose_date_for_future_references` est vrai, ses dates (restreintes aux patients pour lesquels il est vrai) sont concaténées dans `all_results[name]["dates"]`, et `has_date` du groupe devient vrai.

Dans l'onglet du Sheet, les sous-blocs s'appellent `<nom>_0`, `<nom>_1`, … (voir [Chargement du Sheet](https://ipsosante.github.io/requipso/latest/technique/chargement-sheet/index.md)).

## Types de valeurs et nulls

| Situation                                                | Valeur de `x`                                                       |
| -------------------------------------------------------- | ------------------------------------------------------------------- |
| Patient sans aucune ligne après `transform` / `date_sql` | `null`                                                              |
| `COUNT(x)` sur un patient sans ligne                     | `null` (pas `0` : la jointure gauche a lieu **après** l'agrégation) |
| `x >= 1` sur `null`                                      | `null`                                                              |
| Étape d'inclusion                                        | `filter(pl.col(name))` : `null` est traité comme `False`            |
| Tableau descriptif booléen                               | `null` compté en `missing`                                          |

C'est la raison des recommandations `COALESCE(x, 0)` du guide utilisateur.
