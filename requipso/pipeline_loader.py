"""Pipeline loader: build a Pipeline from a Google Sheets definition.

Uses ``gspread-pandas`` to read worksheets directly as pandas DataFrames,
providing cleaner column access and simpler row handling compared to the
raw ``gspread`` approach.

Usage::

    from requipso.pipeline_loader import PipelineBuilder

    builder = PipelineBuilder()
    pipeline = builder.build()
    data = pipeline.run(data)
"""

from __future__ import annotations

import ast
import datetime
import importlib
import inspect
import json
import logging
import pkgutil
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal, cast, get_args, get_origin

import pandas as pd
from gspread_pandas import Spread  # type: ignore

from requipso.data import Data
from requipso.descriptive_pipeline import VARIABLE_TYPE, DescriptivePipeline
from requipso.google import GoogleConnector
from requipso.pipeline import Pipeline
from requipso.pipes.base import (
    BaseBlock,
    CombinedBlock,
    Negation,
    Score,
    TableBlock,
)
from requipso.pipes.params import BlockParams

logger = logging.getLogger(__name__)

SHEET_ID = "1a3pZ-9AIQrzN26cxjlrIdR7BdNN2KB-ZHwI74dEKSRI"
PIPELINE_SHEET_NAME = "Inclusion"
DESCRIPTIVE_PIPELINE_SHEET_NAME = "Descriptive_table"
PROJECT_SHEET_NAME = "Project"

SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]

COMMON_PARAM_COLUMNS = [
    "value",
    "agg_func",
    "post_func",
    "reference_date_block",
    "reference_date_sql",
    "date_sql",
]

NEGATION_BLOCK_TYPE = Negation.__name__
SCORE_BLOCK_TYPE = Score.__name__
DETACHED_PARENT_SENTINEL = "-"

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class RowGroup:
    """A group of consecutive sheet rows that define a single pipeline step."""

    name: str
    rows: list[pd.Series]
    parent_step: str
    text: str
    excluded_text: str
    operator: list[Literal["AND", "OR"]]
    expose_date_for_future_references: list[bool]


@dataclass
class DescriptiveRowGroup:
    """A group of consecutive sheet rows that define a descriptive-pipeline row."""

    name: str
    rows: list[pd.Series]
    operator: list[Literal["AND", "OR"]]
    description: str | None
    subsets: list[Any] | None
    variable_type: VARIABLE_TYPE


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def parse_supplementary_params(raw: Any) -> dict[str, Any]:
    """Lenient JSON parsing for the ``supplementary_params`` column.

    Tries, in order: ``json.loads``, quote-normalisation + unquoted-key fix,
    ``ast.literal_eval``.  Returns ``{}`` on total failure.
    """
    if raw is None or pd.isna(raw):
        return {}
    raw = str(raw).strip()
    if not raw:
        return {}

    try:
        result = json.loads(raw)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    normalized = raw.replace("'", '"')
    normalized = re.sub(r'([{,])\s*(\w+)"\s*:', r'\1"\2":', normalized)
    normalized = re.sub(r"([{,])\s*(\w+)\s*:", r'\1"\2":', normalized)
    try:
        result = json.loads(normalized)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    try:
        result = ast.literal_eval(raw)
        if isinstance(result, dict):
            return result
    except (ValueError, SyntaxError):
        pass

    logger.warning("Could not parse supplementary_params: %r", raw)
    return {}


def parse_subsets(raw: Any) -> list[Any] | None:
    """Lenient parsing for the ``subsets`` column (expected to be a list literal)."""
    if raw is None or pd.isna(raw):
        return None
    text = str(raw).strip()
    if not text:
        return None

    for parser in (
        json.loads,
        lambda s: json.loads(s.replace("'", '"')),
        ast.literal_eval,
    ):
        try:
            result = parser(text)
        except (json.JSONDecodeError, ValueError, SyntaxError):
            continue
        if isinstance(result, list):
            return result

    logger.warning("Could not parse subsets: %r", raw)
    return None


def extract_params_type(block_cls: type) -> type[BlockParams] | None:
    """Read the generic ``Params`` arg from ``TableBlock[P]``."""
    for base in getattr(block_cls, "__orig_bases__", ()):
        origin = get_origin(base)
        if origin is TableBlock:
            args = get_args(base)
            if args and inspect.isclass(args[0]):
                return args[0]
    return None


def build_block_registry() -> dict[str, type[TableBlock]]:
    """Walk ``requipso.pipes`` and return ``{class_name: class}``."""
    pkg = importlib.import_module("requipso.pipes")
    modules: list[Any] = [pkg]
    if hasattr(pkg, "__path__"):
        for info in pkgutil.walk_packages(pkg.__path__, prefix=f"{pkg.__name__}."):
            try:
                modules.append(importlib.import_module(info.name))
            except Exception:  # noqa: BLE001
                continue

    registry: dict[str, type[TableBlock]] = {}
    for mod in modules:
        for _, obj in inspect.getmembers(mod, inspect.isclass):
            if (
                obj not in (TableBlock, BaseBlock)
                and issubclass(obj, TableBlock)
                and obj.__module__.startswith("requipso.pipes")
            ):
                registry[obj.__name__] = obj
    return registry


def _is_empty(value: Any) -> bool:
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return value is None or bool(pd.isna(value)) or not str(value).strip()


def parse_block_names(raw: Any) -> list[str]:
    """Parse a list of block names from a sheet cell.

    Accepts pipe- or comma-separated strings (``"a|b|c"``, ``"a, b, c"``)
    as well as JSON/Python list literals (``["a", "b", "c"]``).
    """
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if not _is_empty(item)]
    if _is_empty(raw):
        return []

    text = str(raw).strip()
    if text.startswith("["):
        parsed = parse_subsets(text)
        if parsed is not None:
            return [str(item).strip() for item in parsed if not _is_empty(item)]

    return [part.strip() for part in re.split(r"[|,]", text) if part.strip()]


def _check_required_columns(
    df: pd.DataFrame, required: list[str], context: str
) -> None:
    missing = [c for c in required if c not in df]
    if missing:
        raise ValueError(f"Missing required {context} columns: {missing}")


def _iter_block_groups(
    df: pd.DataFrame,
) -> Iterator[tuple[str, list[pd.Series]]]:
    """Yield ``(block_name, rows)`` for each consecutive group of rows.

    Rows are grouped by ``block_name`` continuity: a non-empty ``block_name``
    that differs from the previous one starts a new group; rows without a
    ``block_name`` (or repeating it) are appended to the current group.
    """
    current_name: str | None = None
    current_rows: list[pd.Series] = []
    for _, row in df.iterrows():
        block_name = row.block_name
        if block_name and block_name != current_name:
            if current_rows and current_name is not None:
                yield current_name, current_rows
            current_name = block_name
            current_rows = [row]
        elif current_name is not None:
            current_rows.append(row)
    if current_rows and current_name is not None:
        yield current_name, current_rows


def _extract_operators(
    rows: list[pd.Series], block_name: str
) -> list[Literal["AND", "OR"]]:
    """Validate and collect ``operator`` values from continuation rows."""
    operators: list[Literal["AND", "OR"]] = []
    for row in rows[1:]:
        op = row.operator
        if op not in ("AND", "OR"):
            raise ValueError(f"Invalid operator {op!r} in block {block_name!r}")
        operators.append(cast(Literal["AND", "OR"], op))
    return operators


def parse_row_groups(df: pd.DataFrame) -> list[RowGroup]:
    """Group consecutive DataFrame rows by ``block_name`` continuity."""
    _check_required_columns(
        df,
        required=[
            "block_name",
            "parent_step",
            "operator",
            "text",
            "excluded_text",
            "block_type",
            "expose_date_for_future_references",
        ],
        context="pipeline",
    )

    groups: list[RowGroup] = []
    for name, rows in _iter_block_groups(df):
        first = rows[0]
        operators = _extract_operators(rows, name)

        expose_dates: list[bool] = [first.expose_date_for_future_references]
        for row in rows[1:]:
            val = row.expose_date_for_future_references
            if not isinstance(val, bool):
                raise ValueError(
                    f"Invalid expose_date_for_future_references {val!r} in block {name!r}"
                )
            expose_dates.append(val)

        groups.append(
            RowGroup(
                name=name,
                rows=rows,
                parent_step=first.parent_step,
                text=first.text,
                excluded_text=first.excluded_text,
                operator=operators,
                expose_date_for_future_references=expose_dates,
            )
        )

    return groups


def parse_descriptive_row_groups(df: pd.DataFrame) -> list[DescriptiveRowGroup]:
    """Group consecutive DataFrame rows from the Descriptive sheet."""
    _check_required_columns(
        df,
        required=["block_name", "operator", "block_type", "variable_type"],
        context="descriptive",
    )

    allowed_types = get_args(VARIABLE_TYPE)
    groups: list[DescriptiveRowGroup] = []
    for name, rows in _iter_block_groups(df):
        first = rows[0]
        operators = _extract_operators(rows, name)

        variable_type = first.variable_type
        if variable_type not in allowed_types:
            raise ValueError(
                f"Invalid variable_type {variable_type!r} in block {name!r}; "
                f"expected one of {allowed_types}"
            )

        description = first.get("variable_description")
        if description is not None and pd.isna(description):
            description = None

        groups.append(
            DescriptiveRowGroup(
                name=name,
                rows=rows,
                operator=operators,
                description=description,
                subsets=parse_subsets(first.get("subsets")),
                variable_type=cast(VARIABLE_TYPE, variable_type),
            )
        )

    return groups


# ---------------------------------------------------------------------------
# PipelineBuilder
# ---------------------------------------------------------------------------


class PipelineBuilder:
    """Build a :class:`~requipso.pipeline.Pipeline` from a Google Sheet.

    Uses ``gspread-pandas`` to read worksheets as pandas DataFrames.

    Parameters
    ----------
    spreadsheet_key : str
        The spreadsheet ID (from the Google Sheets URL).
    sheet_name : str
        Name of the worksheet containing the pipeline definition.
    credentials_path : Path
        Path to a service-account JSON key file.
    """

    def __init__(
        self,
        google_connector: GoogleConnector,
    ) -> None:
        self.google_connector = google_connector

        if self.google_connector.spreadsheet_name is None:
            raise ValueError("Spreadsheet name not set")

        self.spreadsheet_key = self.google_connector.spreadsheet_key
        self.spreadsheet_name = self.google_connector.spreadsheet_name

        self.registry = build_block_registry()
        self.spread = cast(Spread, self.google_connector.spread)

        self.pipeline_hash = None
        # to set hash
        self.fetch_pipeline_df()

    # -- sheet access -------------------------------------------------------

    def fetch_pipeline_df(self) -> pd.DataFrame:
        """Read the pipeline definition worksheet as a DataFrame."""
        df = self.google_connector.open_sheet(PIPELINE_SHEET_NAME).dropna(
            subset="block_type"
        )
        self.pipeline_hash = pd.util.hash_pandas_object(df).sum()
        return df

    def fetch_reference_date(self) -> datetime.datetime:
        """Read the global reference date from cell B1 of the Project sheet."""
        df = self.google_connector.open_sheet(PROJECT_SHEET_NAME, header_rows=0)
        if df.empty or df.shape[1] < 2:
            raise ValueError(
                f"Reference date not found in {PROJECT_SHEET_NAME!r} cell B1"
            )
        raw = df.iloc[0, 1]
        if pd.isna(raw):
            raise ValueError(
                f"Reference date not found in {PROJECT_SHEET_NAME!r} cell B1"
            )
        return datetime.datetime.strptime(str(raw), "%d/%m/%Y")

    def fetch_populations(self) -> list[str]:
        """Read population names from row 2 of the Project sheet.

        A2 must be the label ``"Populations"``; B2, C2, … contain one
        population name per cell.
        """
        df = self.google_connector.open_sheet(PROJECT_SHEET_NAME, header_rows=0)
        if df.shape[0] < 2 or df.shape[1] < 2:
            raise ValueError(
                f"Populations row not found in {PROJECT_SHEET_NAME!r} row 2"
            )

        label = df.iloc[1, 0]
        if pd.isna(label) or str(label).strip() != "Populations":
            raise ValueError(
                f"Expected cell A2 of {PROJECT_SHEET_NAME!r} to be 'Populations', "
                f"got {label!r}"
            )

        populations = [
            str(val).strip()
            for val in df.iloc[1, 1:]
            if not pd.isna(val) and str(val).strip()
        ]
        if not populations:
            raise ValueError(
                f"No populations found in {PROJECT_SHEET_NAME!r} row 2 "
                f"(expected at least one value in B2, C2, …)"
            )
        return populations

    # -- block instantiation ------------------------------------------------

    @staticmethod
    def build_score_from_row(
        row: pd.Series,
        name: str,
        score_candidates: dict[str, BaseBlock],
        *,
        require_post_func: bool = False,
        forbidden_blocks: dict[str, BaseBlock] | None = None,
    ) -> Score:
        """Instantiate a :class:`Score` block from a single sheet row."""
        raw_names = parse_block_names(row.get("value"))
        if not raw_names:
            raise ValueError(
                f"Block {name!r}: {SCORE_BLOCK_TYPE} needs block names in 'value' "
                f"(separated by '|' or ',')"
            )

        blocks: list[BaseBlock] = []
        for ref in raw_names:
            if ref in score_candidates:
                blocks.append(score_candidates[ref])
            elif forbidden_blocks and ref in forbidden_blocks:
                raise ValueError(
                    f"Block {name!r}: {ref!r} is an inclusion pipeline step and "
                    f"cannot be used in {SCORE_BLOCK_TYPE} — set "
                    f"parent_step = {DETACHED_PARENT_SENTINEL!r} on {ref!r} to "
                    f"define it as a detached criterion."
                )
            else:
                raise ValueError(
                    f"Block {name!r}: block {ref!r} not found — "
                    f"it must appear earlier in the sheet."
                )

        raw_post = row.get("post_func")
        post_func: str | None = None if _is_empty(raw_post) else str(raw_post).strip()
        if require_post_func and post_func is None:
            raise ValueError(
                f"Block {name!r}: {SCORE_BLOCK_TYPE} requires a boolean 'post_func' "
                f"here (e.g. 'x >= 3')"
            )

        unused = [
            col
            for col in [*COMMON_PARAM_COLUMNS, "supplementary_params"]
            if col not in ("value", "post_func") and not _is_empty(row.get(col))
        ]
        if unused:
            raise ValueError(
                f"Block {name!r}: {SCORE_BLOCK_TYPE} only uses 'value' and 'post_func', "
                f"leave empty: {unused}"
            )

        return Score(blocks=blocks, post_func=post_func, name=name)

    def build_block_from_row(
        self,
        row: pd.Series,
        name: str,
        built_blocks: dict[str, BaseBlock],
        *,
        score_candidates: dict[str, BaseBlock] | None = None,
        require_score_post_func: bool = False,
        forbidden_score_blocks: dict[str, BaseBlock] | None = None,
    ) -> BaseBlock:
        """Instantiate a single block from one sheet row."""
        block_type_name = row.block_type
        if block_type_name == NEGATION_BLOCK_TYPE:
            raise ValueError(
                f"Block {name!r}: {NEGATION_BLOCK_TYPE} can only be used alone, "
                f"in the {PIPELINE_SHEET_NAME!r} sheet."
            )
        if block_type_name == SCORE_BLOCK_TYPE:
            return self.build_score_from_row(
                row,
                name,
                score_candidates if score_candidates is not None else built_blocks,
                require_post_func=require_score_post_func,
                forbidden_blocks=forbidden_score_blocks,
            )
        block_cls = self.registry.get(block_type_name)
        if block_cls is None:
            raise ValueError(
                f"Unknown block type: {block_type_name!r}. "
                f"Available: {sorted([*self.registry, NEGATION_BLOCK_TYPE, SCORE_BLOCK_TYPE])}"
            )

        params_cls = extract_params_type(block_cls)
        if params_cls is None:
            return block_cls(name=name)

        params_dict: dict[str, Any] = {}
        for col in COMMON_PARAM_COLUMNS:
            raw = row.get(col)
            if pd.isna(raw):
                continue
            if col == "reference_date_block":
                ref_block = built_blocks.get(raw)
                if ref_block is None:
                    raise ValueError(
                        f"reference_date_block {raw!r} not found — "
                        f"it must appear earlier in the sheet."
                    )
                params_dict["reference_date_block"] = ref_block
            else:
                params_dict[col] = raw

        supp_raw = row.get("supplementary_params")
        supp = parse_supplementary_params(supp_raw)
        params_dict.update(supp)

        params = params_cls(**params_dict)
        return block_cls(name=name, params=params)

    def build_block_for_group(
        self,
        group: RowGroup | DescriptiveRowGroup,
        built_blocks: dict[str, BaseBlock],
        *,
        expose_date_for_future_references: list[bool] | None = None,
        score_candidates: dict[str, BaseBlock] | None = None,
        require_score_post_func: bool = False,
        forbidden_score_blocks: dict[str, BaseBlock] | None = None,
    ) -> BaseBlock:
        """Build a single :class:`BaseBlock` (possibly :class:`CombinedBlock`) from a row group."""
        if len(group.rows) == 1:
            return self.build_block_from_row(
                group.rows[0],
                group.name,
                built_blocks,
                score_candidates=score_candidates,
                require_score_post_func=require_score_post_func,
                forbidden_score_blocks=forbidden_score_blocks,
            )

        sub_blocks: list[BaseBlock] = []
        for i, row in enumerate(group.rows):
            sub_name = f"{group.name}_{i}"
            sub_blocks.append(
                self.build_block_from_row(
                    row,
                    sub_name,
                    built_blocks,
                    score_candidates=score_candidates,
                    require_score_post_func=True,
                    forbidden_score_blocks=forbidden_score_blocks,
                )
            )

        return CombinedBlock(
            blocks=sub_blocks,
            operator=group.operator,
            name=group.name,
            expose_date_for_future_references=expose_date_for_future_references,
        )

    @staticmethod
    def build_negation(
        group: RowGroup, pipeline: Pipeline
    ) -> tuple[Negation, BaseBlock]:
        """Build a :class:`Negation` step and return it with its parent step.

        The parent is the target step's parent, so both steps split the same
        patients into two branches.
        """
        name = group.name
        if len(group.rows) != 1:
            raise ValueError(f"Block {name!r}: {NEGATION_BLOCK_TYPE} cannot be grouped")

        row = group.rows[0]
        raw_target = row.get("value")
        if _is_empty(raw_target):
            raise ValueError(
                f"Block {name!r}: {NEGATION_BLOCK_TYPE} needs the step to negate in 'value'"
            )
        target_name = str(raw_target).strip()

        if target_name in pipeline.detached_blocks:
            raise ValueError(
                f"Block {name!r}: {target_name!r} is a detached block "
                f"(parent_step = {DETACHED_PARENT_SENTINEL!r}) and cannot be negated"
            )
        target = pipeline.steps_names.get(target_name)
        if target is None:
            raise ValueError(
                f"Block {name!r}: step {target_name!r} not found — "
                f"it must appear earlier in the sheet."
            )
        parent = pipeline.parent_of(target)
        if parent is None:
            raise ValueError(
                f"Block {name!r}: the first step ({target_name!r}) cannot be negated"
            )

        if not _is_empty(group.parent_step):
            raise ValueError(
                f"Block {name!r}: leave 'parent_step' empty, the parent of "
                f"{target_name!r} ({parent.name!r}) is used"
            )
        if not _is_empty(group.excluded_text):
            raise ValueError(
                f"Block {name!r}: 'excluded_text' must be empty for {NEGATION_BLOCK_TYPE}"
            )
        if not _is_empty(pipeline.steps.nodes[target].get("excluded_text")):
            raise ValueError(
                f"Block {name!r}: step {target_name!r} is split into two branches, "
                f"its 'excluded_text' must be empty"
            )

        unused = [
            col
            for col in [*COMMON_PARAM_COLUMNS, "supplementary_params"]
            if col != "value" and not _is_empty(row.get(col))
        ]
        if unused:
            raise ValueError(
                f"Block {name!r}: {NEGATION_BLOCK_TYPE} only uses 'value', "
                f"leave empty: {unused}"
            )

        return Negation(target=target, name=name), parent

    # -- public API ---------------------------------------------------------

    def parse(self) -> list[RowGroup]:
        df = self.fetch_pipeline_df()
        if df.empty:
            raise ValueError("Sheet is empty")

        groups = parse_row_groups(df)
        return groups

    def build(self) -> Pipeline:
        """Fetch the sheet and construct a :class:`Pipeline`."""
        groups = self.parse()
        reference_date = self.fetch_reference_date()
        logger.info("Reference date: %s", reference_date)
        pipeline = Pipeline(reference_date=reference_date)
        built_blocks: dict[str, BaseBlock] = {}

        for group in groups:
            is_detached = (
                not _is_empty(group.parent_step)
                and str(group.parent_step).strip() == DETACHED_PARENT_SENTINEL
            )
            block: BaseBlock
            parent_step: BaseBlock | str | None
            if group.rows[0].block_type == NEGATION_BLOCK_TYPE:
                block, parent_step = self.build_negation(group, pipeline)
            else:
                block = self.build_block_for_group(
                    group,
                    built_blocks,
                    expose_date_for_future_references=group.expose_date_for_future_references,
                    score_candidates=pipeline.detached_blocks,
                    require_score_post_func=True,
                    forbidden_score_blocks=pipeline.steps_names,
                )
                parent_step = (
                    None
                    if _is_empty(group.parent_step)
                    else str(group.parent_step).strip()
                )

            if is_detached:
                if not _is_empty(group.excluded_text):
                    raise ValueError(
                        f"Block {group.name!r}: 'excluded_text' must be empty "
                        f"for detached blocks (parent_step = {DETACHED_PARENT_SENTINEL!r})"
                    )
                pipeline.add_detached_block(block)
                built_blocks[group.name] = block
            else:
                pipeline.add_step(
                    block,
                    text=group.text,
                    excluded_text=group.excluded_text,
                    parent_step=parent_step,
                )
                built_blocks[group.name] = block

        if pipeline.source_step is None:
            raise ValueError(
                f"Pipeline has no inclusion steps (all blocks have "
                f"parent_step = {DETACHED_PARENT_SENTINEL!r})"
            )

        return pipeline

    def build_descriptive(
        self,
        data: Data,
        inclusion_pipeline: Pipeline,
        sheet_name: str = DESCRIPTIVE_PIPELINE_SHEET_NAME,
    ) -> DescriptivePipeline:
        """Fetch the descriptive sheet and construct a :class:`DescriptivePipeline`.

        Parameters
        ----------
        data : Data
            The dataset on which the *inclusion_pipeline* has already been run.
        inclusion_pipeline : Pipeline
            A :class:`Pipeline` whose steps already exist in ``data.all_results``;
            its ``steps_names`` are also exposed for ``reference_date_block`` lookups.
        sheet_name : str
            Name of the worksheet that defines the descriptive rows
            (defaults to :data:`DESCRIPTIVE_PIPELINE_SHEET_NAME`).
        """

        populations = self.fetch_populations()
        logger.info("Populations: %s", populations)

        df = self.google_connector.open_sheet(sheet_name).dropna(subset="block_type")
        if df.empty:
            raise ValueError(f"Descriptive sheet {sheet_name!r} is empty")

        groups = parse_descriptive_row_groups(df)

        descriptive = DescriptivePipeline(
            data=data,
            inclusion_pipeline=inclusion_pipeline,
            populations=populations,
            google_connector=self.google_connector,
        )

        # Seed with inclusion-pipeline blocks so descriptive rows can reference
        # them via ``reference_date_block`` without having to redeclare them.
        built_blocks: dict[str, BaseBlock] = {
            **inclusion_pipeline.steps_names,
            **inclusion_pipeline.detached_blocks,
        }
        score_candidates: dict[str, BaseBlock] = dict(
            inclusion_pipeline.detached_blocks
        )

        for group in groups:
            block = self.build_block_for_group(
                group,
                built_blocks,
                score_candidates=score_candidates,
                require_score_post_func=False,
                forbidden_score_blocks=inclusion_pipeline.steps_names,
            )
            built_blocks[group.name] = block
            score_candidates[group.name] = block
            descriptive.add_row(
                step=block,
                variable_type=group.variable_type,
                display_name=group.description,
                subsets=group.subsets,
            )

        return descriptive
