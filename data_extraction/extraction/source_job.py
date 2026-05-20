"""Generic source extraction job abstraction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from data_extraction.loaders import LoadResult, load_table
from data_extraction.sql import bind_sql_template, load_sql_template


TransformFn = Callable[[Any], Any]
LoadTableFn = Callable[..., LoadResult]


@dataclass(frozen=True)
class SourceJobResult:
    target_table: str
    extracted_count: int
    load_result: LoadResult | None
    dry_run: bool


@dataclass(frozen=True)
class SourceExtractionJob:
    target_table: str
    source_connector: Any
    sql_template_path: str
    parameters: dict[str, Any]
    transform: TransformFn | None = None

    def run(
        self,
        db_session,
        run_context: dict[str, Any] | None = None,
        *,
        dry_run: bool = False,
        load_table_fn: LoadTableFn = load_table,
    ) -> SourceJobResult:
        sql = load_sql_template(self.sql_template_path)
        bound_sql, bound_parameters = bind_sql_template(sql, self.parameters)
        query_result = self.source_connector.execute_query(
            bound_sql,
            bound_parameters,
            as_dataframe=False,
        )
        records = query_result.records
        transformed_records = self.transform(records) if self.transform else records
        load_result = load_table_fn(
            self.target_table,
            transformed_records,
            db_session,
            run_context=run_context,
            dry_run=dry_run,
        )
        return SourceJobResult(
            target_table=self.target_table,
            extracted_count=len(records),
            load_result=load_result,
            dry_run=dry_run,
        )

