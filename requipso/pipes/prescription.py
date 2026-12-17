"""Prescription-related blocks.

These blocks operate on the drug_prescription table.
"""

from __future__ import annotations

import polars as pl
from pydantic import Field, field_validator

from .base import BlockConfig, OutputType, TableBlock
from .context import field, lines, period, yes_no
from .params import MultiStringParam, TransformFunc
from .processors import RegexParams, RegexProcessor

POSOLOGY_COLUMNS = [
    "drug_prescription_id",
    "drug_posology_start_date",
    "drug_posology_end_date",
    "drug_posology_mean_quantity_per_day",
    "drug_posology_galenic_take_label",
    "drug_posology_route_of_administration_label",
]


def prescription_context(drug: pl.Expr) -> pl.Expr:
    """Drug line followed by the ATC code, the posology and the ongoing-treatment flag."""
    return lines(
        field("Médicament", drug),
        field("ATC", "drug_prescription_atc"),
        field("Période", period("drug_posology_start_date", "drug_posology_end_date")),
        field(
            "Quantité moyenne par jour",
            pl.concat_str(
                pl.col("drug_posology_mean_quantity_per_day").cast(pl.String),
                pl.col("drug_posology_galenic_take_label").fill_null(""),
                separator=" ",
            ),
        ),
        field("Voie", "drug_posology_route_of_administration_label"),
        field("Traitement de fond", yes_no("drug_prescription_is_ongoing_treatment")),
    )


# =============================================================================
# Parameter Classes
# =============================================================================


class PrescriptionATCParams(MultiStringParam):
    """Parameters for PrescriptionATC block."""

    value: list[str] = Field(
        default=[],
        description="[HELP] ATC / ATCs séparés de '|' / Liste de ATCs.",
    )
    agg_func: TransformFunc = Field(
        default="COUNT(x)", description="Aggregation function."
    )
    post_func: TransformFunc = Field(
        default="x>=1", description="Post-transform: True if at least one match."
    )


# =============================================================================
# PrescriptionATC
# =============================================================================


class PrescriptionATC(TableBlock[PrescriptionATCParams]):
    """Returns a boolean indicating if there's a prescription matching an ATC code."""

    config = BlockConfig(
        output_type=OutputType.BOOLEAN,
        block_type="event",
        date_column=("drug_posology_start_date", "drug_posology_end_date"),
        description="Retourne un booléen indiquant si on a un match de la recherche dans les prescription sur le code ATC.",
    )

    def __init__(self, params: PrescriptionATCParams, name: str | None = None):
        super().__init__(name=name, params=params)

    def transform(  # type: ignore[override]
        self,
        drug_prescription: pl.DataFrame,
        drug_posology: pl.DataFrame,
    ) -> pl.DataFrame:
        codes = self.params.get_regex(case=True, prefix=True)

        df = drug_posology.select(POSOLOGY_COLUMNS).join(
            drug_prescription.filter(
                pl.col("drug_prescription_atc").str.contains(codes)
            ).select(
                "patient_id",
                "drug_prescription_id",
                pl.col("drug_prescription_atc").alias(self.name),
                "drug_prescription_atc",
                "drug_prescription_is_ongoing_treatment",
                drug=pl.concat_str(
                    pl.col("drug_prescription_name"),
                    pl.format("({})", "drug_prescription_common_name"),
                    separator=" ",
                    ignore_nulls=True,
                ),
            ),
            on="drug_prescription_id",
            how="inner",
        )
        return df.with_columns(context=prescription_context(pl.col("drug")))


class RegexPrescriptionParams(RegexParams):
    """Parameters for regex-based patient observation blocks."""

    pass


class RegexPrescription(TableBlock[RegexPrescriptionParams]):
    """Returns a boolean indicating if there's a regex match on the patient's medical history."""

    config = BlockConfig(
        output_type=OutputType.BOOLEAN,
        block_type="event",
        date_column=("drug_posology_start_date", "drug_posology_end_date"),
        description="Retourne un booléen indiquant si on a un match de la recherche dans les prescriptions (nom commercial ou dénomination officielle).",
    )

    def __init__(
        self,
        params: RegexPrescriptionParams,
        name: str | None = None,
    ):
        super().__init__(name=name, params=params)
        processor_params = params.get_regex_and_pipe()
        self.processor = RegexProcessor(
            pattern=processor_params["pattern"],
            qualifiers=params.qualifiers,
            pipes=processor_params["pipes"],
        )

    def transform(  # type: ignore[override]
        self,
        drug_prescription: pl.DataFrame,
        drug_posology: pl.DataFrame,
    ) -> pl.DataFrame:
        notes = drug_prescription.select(
            "patient_id",
            "drug_prescription_id",
            "drug_prescription_atc",
            "drug_prescription_is_ongoing_treatment",
            drug_prescription_text=(
                pl.col("drug_prescription_name").fill_null("")
                + pl.lit("   ")
                + pl.col("drug_prescription_common_name").fill_null("")
            ),
        )

        posology = drug_posology.select(POSOLOGY_COLUMNS)

        result = self.processor.process(
            notes,
            id_column="drug_prescription_id",
            text_column="drug_prescription_text",
            output_column_name=self.name,
        )
        return (
            result.join(
                notes.select(
                    "drug_prescription_id",
                    "drug_prescription_atc",
                    "drug_prescription_is_ongoing_treatment",
                ),
                on="drug_prescription_id",
                how="left",
            )
            .join(posology, on="drug_prescription_id", how="inner")
            .with_columns(context=prescription_context(pl.col("context")))
        )
