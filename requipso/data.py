from collections import defaultdict
from pathlib import Path
from typing import Any

import polars as pl

from requipso.io import S3IO, BaseIO, LocalIO


def make_io(data_path: Path | str) -> BaseIO:
    if isinstance(data_path, str) and data_path.startswith("s3://"):
        return S3IO(data_path)
    return LocalIO(data_path)


class Data:
    def __init__(
        self,
        data_path: Path | str,
        empty: bool = False,
        patient_ids: pl.Series | float | None = None,
    ):
        self.data_path = data_path
        self.empty = empty
        self.io: BaseIO
        self.data: dict[str, pl.DataFrame] = {}
        self._known_tables: set[str] | None = None

        self.io = make_io(data_path)

        self.all_results: defaultdict[str, dict[str, Any]] = defaultdict(dict)
        self.setup_patient_ids(patient_ids)

    def setup_patient_ids(self, patient_ids: pl.Series | int | None) -> None:
        if patient_ids is None:
            self.patient_ids = None
            return
        elif isinstance(patient_ids, pl.Series):
            self.patient_ids = patient_ids
        elif isinstance(patient_ids, float):
            if (patient_ids > 1) or (patient_ids < 0):
                raise ValueError(
                    "If provided as a number,patient_ids must be a positive number between 0 and 1"
                )
            self.patient_ids = (
                self.io.read_table("patient")
                .get_column("patient_id")
                .sample(fraction=patient_ids, seed=42)
            )

    def _table_names(self) -> set[str]:
        if self._known_tables is None:
            self._known_tables = set(self.io.list_tables())
        return self._known_tables

    def _read_table(self, table_name: str) -> pl.DataFrame:
        n_rows = 0 if self.empty else None
        df = self.io.read_table(table_name, n_rows=n_rows)
        if self.patient_ids is not None and "patient_id" in df.columns:
            df = df.filter(pl.col("patient_id").is_in(self.patient_ids))
        return df

    def __getitem__(self, table_name: str) -> pl.DataFrame:
        return self.get_table(table_name)

    def __setitem__(self, table_name: str, table: pl.DataFrame) -> None:
        self.data[table_name] = table

    def __getattr__(self, name: str) -> pl.DataFrame:
        try:
            return self.get_table(name)
        except KeyError:
            raise AttributeError(
                f"'{type(self).__name__}' has no attribute '{name}'"
            ) from None

    def __dir__(self) -> list[str]:
        default = list(super().__dir__())
        return list(set(default) | self._table_names() | set(self.data))

    def get_table(self, table_name: str) -> pl.DataFrame:
        if table_name not in self.data:
            if table_name not in self._table_names():
                raise KeyError(table_name)
            self.data[table_name] = self._read_table(table_name)
        return self.data[table_name]

    def set_table(self, table_name: str, table: pl.DataFrame) -> None:
        self.data[table_name] = table

    @property
    def results(self) -> pl.DataFrame:
        return self.get_table("patient").select("patient_id")

    def reset(self) -> None:
        self.all_results = defaultdict(dict)

    def save_cohort(self, path: Path | str, step_name: str) -> None:
        """Write every table, restricted to the patients passing ``step_name``, to ``path``.

        Tables without a ``patient_id`` column are written whole.
        """
        if "post" not in self.all_results.get(step_name, {}):
            raise ValueError(f"step_name {step_name} not found in data.all_results")

        if isinstance(path, str) and path.startswith("s3://"):
            raise ValueError("A cohort can only be saved to a local path")

        out_io = LocalIO(path)
        if (
            isinstance(self.io, LocalIO)
            and out_io.data_path.resolve() == self.io.data_path.resolve()
        ):
            raise ValueError("Cannot save a cohort over the source data")

        cohort_ids = (
            self.all_results[step_name]["post"]
            .filter(pl.col(step_name))
            .get_column("patient_id")
        )

        for table_name in sorted(self._table_names() | set(self.data)):
            if table_name in self.data:
                table = self.data[table_name]
            else:
                table = self._read_table(table_name)
            if "patient_id" in table.columns:
                table = table.filter(pl.col("patient_id").is_in(cohort_ids))
            out_io.write_table(table_name, table)
