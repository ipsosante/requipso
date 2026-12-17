"""Form-related event blocks.

These blocks operate on the form and form_answer tables and produce one row per
completed form, which are then aggregated to patient level.
"""

from __future__ import annotations

import polars as pl
from pydantic import Field

from .base import BlockConfig, OutputType, TableBlock
from .context import field, fmt_date, lines
from .params import StringParam, TransformFunc

MAIN_ANSWER_LABEL = "score"


class FormulaireParams(StringParam):
    value: str = Field(
        description="[HELP] Nom du formulaire (e.g. 'PHQ-9', 'GAD-7', 'EPWORTH'...).",
    )
    agg_func: TransformFunc = Field(
        default="LAST(x)", description="Aggregation: take the last completed form."
    )
    post_func: TransformFunc = Field(
        default="x", description="Post-transform: identity (return raw score)."
    )


class Formulaire(TableBlock[FormulaireParams]):
    """Returns the main answer (score) of a patient's form."""

    config = BlockConfig(
        output_type=OutputType.NUMBER,
        block_type="event",
        date_column="form_completed_at",
        description="Retourne la réponse principale (score) du formulaire demandé.",
    )

    def transform(  # type: ignore[override]
        self,
        form: pl.DataFrame,
        form_answer: pl.DataFrame,
        health_professional: pl.DataFrame,
    ) -> pl.DataFrame:
        forms = form.filter(pl.col("form_name") == self.params.value)
        scores = form_answer.filter(
            pl.col("form_answer_label") == MAIN_ANSWER_LABEL
        ).select(
            "form_id",
            "form_answer_value",
        )
        answers = (
            form_answer.filter(pl.col("form_answer_label") != MAIN_ANSWER_LABEL)
            .sort("form_answer_id")
            .group_by("form_id")
            .agg(
                answers=pl.format(
                    "- {} : {}", "form_answer_label", "form_answer_value"
                ).str.join("\n")
            )
        )
        authors = health_professional.select(
            "health_professional_id",
            author=pl.concat_str(
                "health_professional_first_name",
                "health_professional_last_name",
                separator=" ",
            ),
        )

        return (
            forms.join(scores, on="form_id", how="inner")
            .join(answers, on="form_id", how="left")
            .join(authors, on="health_professional_id", how="left")
            .select(
                "patient_id",
                pl.col("form_answer_value").alias(self.name),
                "form_completed_at",
                context=lines(
                    field("Formulaire", "form_name"),
                    field("Rempli le", fmt_date("form_completed_at")),
                    field("Auteur", "author"),
                    field("Score", "form_answer_value"),
                    pl.concat_str(pl.lit("Réponses :\n"), pl.col("answers")),
                ),
            )
        )
