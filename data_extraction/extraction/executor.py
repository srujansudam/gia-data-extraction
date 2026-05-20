"""Execution for orchestrated extraction plans."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.config.extraction_jobs import ExtractionJobConfig
from data_extraction.connectors import MockSourceConnector
from data_extraction.extraction.date_windows import build_date_window_parameters
from data_extraction.extraction.planner import ExecutionPlan, build_execution_plan
from data_extraction.extraction.run_context import RunContext
from data_extraction.extraction.source_job import SourceExtractionJob
from data_extraction.extraction.summary import (
    JobRunSummary,
    RunSummary,
    build_run_summary,
    write_run_summary,
)
from data_extraction.config.settings import ExtractionConfig
from data_extraction.loaders import load_table
from data_extraction.loaders.manual_file_ingestion import run_manual_file_ingestion
from data_extraction.models import target_schema
from data_extraction.retention import RetentionPolicyConfig, apply_retention_policy
from data_extraction.credentials import CredentialProvider


ConnectorFactory = Callable[[ExtractionJobConfig], Any]


def execute_plan(
    plan: ExecutionPlan,
    context: RunContext,
    *,
    db_session=None,
    connector_factory: ConnectorFactory | None = None,
    load_table_fn=load_table,
    retention_policy: RetentionPolicyConfig | None = None,
    app_config: ExtractionConfig | None = None,
    credential_provider: CredentialProvider | None = None,
) -> RunSummary:
    owns_session = db_session is None and not context.dry_run
    session = db_session
    engine = None
    if owns_session:
        engine = create_engine(f"sqlite:///{context.target_db_path}")
        target_schema.Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)()

    job_summaries: list[JobRunSummary] = []
    try:
        for job_config in plan.jobs:
            try:
                job_summary = execute_job(
                    job_config,
                    context,
                    db_session=session,
                    connector_factory=connector_factory,
                    load_table_fn=load_table_fn,
                )
                job_summaries.append(job_summary)
            except Exception as exc:
                job_summaries.append(
                    JobRunSummary(
                        job_name=job_config.job_name,
                        target_table=job_config.target_table,
                        source_group=job_config.source_group,
                        status="failed",
                        error=str(exc),
                    )
                )
                if context.fail_fast:
                    break
    finally:
        if owns_session and session is not None:
            session.close()
        if engine is not None:
            engine.dispose()

    retention_result = None
    if retention_policy and retention_policy.enabled and retention_policy.run_after_successful_extraction:
        if any(summary.status == "failed" for summary in job_summaries):
            retention_result = {
                "enabled": True,
                "skipped_reason": "extraction failed",
            }
        elif (context.run_date or context.to_date) and app_config and credential_provider:
            retention_result = apply_retention_policy(
                retention_policy,
                app_config,
                credential_provider,
                as_of_date=context.run_date or context.to_date,
                dry_run=context.dry_run,
            ).to_dict()
        else:
            retention_result = {
                "enabled": True,
                "skipped_reason": "missing as-of date or retention dependencies",
            }

    summary = build_run_summary(
        context,
        job_summaries,
        plan.skipped_jobs,
        jobs_planned=len(plan.jobs),
        retention_result=retention_result,
    )
    write_run_summary(summary, context.summary_path)
    return summary


def execute_job(
    job_config: ExtractionJobConfig,
    context: RunContext,
    *,
    db_session=None,
    connector_factory: ConnectorFactory | None = None,
    load_table_fn=load_table,
) -> JobRunSummary:
    if job_config.source_type == "manual_file":
        return _execute_manual_file_job(
            job_config,
            context,
            db_session=db_session,
        )
    if job_config.source_type not in {"mock", "oracle"}:
        raise NotImplementedError(f"Unsupported source type: {job_config.source_type}")

    connector = (
        connector_factory(job_config)
        if connector_factory
        else MockSourceConnector(job_config.mock_records)
    )
    parameters = build_job_parameters(job_config, context)
    sql_template_path = job_config.sql_template_path or _default_mock_sql_path()
    source_job = SourceExtractionJob(
        target_table=job_config.target_table,
        source_connector=connector,
        sql_template_path=sql_template_path,
        parameters=parameters,
    )
    source_result = source_job.run(
        db_session,
        run_context={
            "rejected_records_dir": context.rejected_records_dir,
            "run_id": context.run_id,
        },
        dry_run=context.dry_run,
        load_table_fn=load_table_fn,
    )
    load_result = source_result.load_result
    return JobRunSummary(
        job_name=job_config.job_name,
        target_table=job_config.target_table,
        source_group=job_config.source_group,
        status="succeeded",
        rows_attempted=load_result.attempted_count if load_result else 0,
        rows_inserted=load_result.inserted_count if load_result else 0,
        rows_updated=load_result.updated_count if load_result else 0,
        rows_rejected=load_result.rejected_count if load_result else 0,
    )


def _execute_manual_file_job(
    job_config: ExtractionJobConfig,
    context: RunContext,
    *,
    db_session=None,
) -> JobRunSummary:
    config_path = (job_config.parameters or {}).get("manual_sources_config_path")
    if not config_path:
        raise ValueError(
            f"Manual file job requires parameters.manual_sources_config_path: "
            f"{job_config.job_name}"
        )

    results = run_manual_file_ingestion(
        config_path,
        ExtractionConfig(
            db_path=context.target_db_path,
            rejected_records_dir=context.rejected_records_dir,
            run_summary_dir=context.run_summary_dir,
        ),
        dry_run=context.dry_run,
        db_session=db_session,
        selected_source_names=(
            (job_config.manual_source_name,) if job_config.manual_source_name else ()
        ),
    )
    load_result = results[0] if results else None
    return JobRunSummary(
        job_name=job_config.job_name,
        target_table=job_config.target_table,
        source_group=job_config.source_group,
        status="succeeded",
        rows_attempted=load_result.attempted_count if load_result else 0,
        rows_inserted=load_result.inserted_count if load_result else 0,
        rows_updated=load_result.updated_count if load_result else 0,
        rows_rejected=load_result.rejected_count if load_result else 0,
    )


def build_job_parameters(
    job_config: ExtractionJobConfig,
    context: RunContext,
) -> dict[str, Any]:
    parameters = dict(job_config.parameters or {})
    if context.mode in {"daily", "backfill"}:
        date_parameters = build_date_window_parameters(
            mode=context.mode,
            run_date=context.run_date,
            from_date=context.from_date,
            to_date=context.to_date,
        )
        if job_config.date_parameter_mapping:
            for target_name, source_name in job_config.date_parameter_mapping.items():
                parameters[target_name] = date_parameters[source_name]
        else:
            parameters.update(date_parameters)
    return parameters


def run_orchestrated_jobs(
    jobs: tuple[ExtractionJobConfig, ...],
    context: RunContext,
    *,
    db_session=None,
    connector_factory: ConnectorFactory | None = None,
    load_table_fn=load_table,
    retention_policy: RetentionPolicyConfig | None = None,
    app_config: ExtractionConfig | None = None,
    credential_provider: CredentialProvider | None = None,
) -> RunSummary:
    plan = build_execution_plan(
        jobs,
        mode=context.mode,
        selected_tables=context.selected_tables,
        selected_sources=context.selected_sources,
    )
    return execute_plan(
        plan,
        context,
        db_session=db_session,
        connector_factory=connector_factory,
        load_table_fn=load_table_fn,
        retention_policy=retention_policy,
        app_config=app_config,
        credential_provider=credential_provider,
    )


def _default_mock_sql_path() -> str:
    path = Path(__file__).resolve().parents[1] / "sql" / "mock_job.sql"
    return str(path)
