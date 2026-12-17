"""Helpers to build the ``context`` column shown to human annotators.

A block's ``transform`` may return a ``context`` column: a short multi-line text
that explains each row (the source data behind ``x``). ``TableBlock.execute``
stores it in ``data.all_results[name]["events"]``.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Sequence

import polars as pl

HIGHLIGHT_OPEN = "<<<"
HIGHLIGHT_CLOSE = ">>>"
N_SENTENCES = 2
"""Number of sentences kept before and after a text match."""

_SENTENCE_BREAK = re.compile(r"(?<=[.!?;])\s+|\n+")


def sentence_starts(text: str) -> list[int]:
    """Character offsets where sentences start, using a simple punctuation/newline split."""
    return [0, *(m.end() for m in _SENTENCE_BREAK.finditer(text))]


def highlight(
    text: str,
    start: int,
    end: int,
    starts: Sequence[int] | None = None,
    n_sentences: int = N_SENTENCES,
) -> str:
    """Return the sentences around ``text[start:end]``, with the match between ``<<<`` and ``>>>``.

    ``starts`` are the sentence start offsets (sorted); they default to ``sentence_starts(text)``.
    """
    if starts is None:
        starts = sentence_starts(text)
    first = max(bisect.bisect_right(starts, start) - 1 - n_sentences, 0)
    last = bisect.bisect_right(starts, max(end - 1, start)) + n_sentences
    lo = starts[first]
    hi = starts[last] if last < len(starts) else len(text)
    return (
        text[lo:start]
        + HIGHLIGHT_OPEN
        + text[start:end]
        + HIGHLIGHT_CLOSE
        + text[end:hi].rstrip()
    ).strip()


def highlight_expr(text: str, start: str, end: str) -> pl.Expr:
    """Polars version of :func:`highlight` on three columns (null if any is null)."""
    return pl.struct(text, start, end).map_elements(
        lambda row: (
            None
            if row[text] is None or row[start] is None or row[end] is None
            else highlight(row[text], row[start], row[end])
        ),
        return_dtype=pl.String,
    )


def fmt_date(column: str | pl.Expr) -> pl.Expr:
    expr = pl.col(column) if isinstance(column, str) else column
    return expr.dt.strftime("%Y-%m-%d")


def period(start: str, end: str) -> pl.Expr:
    """``start → end``, with ``?`` for an unknown start and ``en cours`` for an open end."""
    return pl.concat_str(
        fmt_date(start).fill_null("?"),
        pl.lit(" → "),
        fmt_date(end).fill_null("en cours"),
    )


def yes_no(column: str | pl.Expr) -> pl.Expr:
    expr = pl.col(column) if isinstance(column, str) else column
    return pl.when(expr).then(pl.lit("oui")).when(~expr).then(pl.lit("non"))


def field(label: str, value: str | pl.Expr) -> pl.Expr:
    """``label : value``, or null when the value is null (so :func:`lines` skips it)."""
    expr = pl.col(value) if isinstance(value, str) else value
    return pl.concat_str(pl.lit(f"{label} : "), expr.cast(pl.String))


def lines(*parts: pl.Expr) -> pl.Expr:
    """Join non-null parts with newlines."""
    return pl.concat_str(parts, separator="\n", ignore_nulls=True)


def merge_contexts(
    df: pl.DataFrame, keys: list[str], column: str = "context"
) -> pl.DataFrame:
    """Deduplicate ``df`` on ``keys`` like ``unique()``, joining the contexts of merged rows."""
    return df.group_by(keys, maintain_order=True).agg(
        pl.col(column).unique(maintain_order=True).drop_nulls().str.join("\n\n---\n\n")
    )
