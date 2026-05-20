"""Planning for orchestrated extraction jobs."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

from data_extraction.config.extraction_jobs import ExtractionJobConfig
from data_extraction.constants import EXTRACTION_LOAD_ORDER


@dataclass(frozen=True)
class ExecutionPlan:
    jobs: tuple[ExtractionJobConfig, ...]
    grouped_jobs: dict[str, tuple[ExtractionJobConfig, ...]]
    skipped_jobs: tuple[str, ...]


def build_execution_plan(
    jobs: tuple[ExtractionJobConfig, ...],
    *,
    mode: str,
    selected_tables: tuple[str, ...] = (),
    selected_sources: tuple[str, ...] = (),
) -> ExecutionPlan:
    selected_table_set = set(selected_tables)
    selected_source_set = set(selected_sources)
    planned: list[ExtractionJobConfig] = []
    skipped: list[str] = []

    for job in jobs:
        if not job.enabled:
            skipped.append(job.job_name)
            continue
        if mode == "daily" and not job.allow_daily:
            skipped.append(job.job_name)
            continue
        if mode == "backfill" and not job.allow_backfill:
            skipped.append(job.job_name)
            continue
        if selected_table_set and job.target_table not in selected_table_set:
            skipped.append(job.job_name)
            continue
        if selected_source_set and (
            job.source_group not in selected_source_set
            and job.source_name not in selected_source_set
        ):
            skipped.append(job.job_name)
            continue
        planned.append(job)

    planned = _sort_jobs(planned)
    return ExecutionPlan(
        jobs=tuple(planned),
        grouped_jobs=_group_jobs(planned),
        skipped_jobs=tuple(skipped),
    )


def _sort_jobs(jobs: list[ExtractionJobConfig]) -> list[ExtractionJobConfig]:
    load_order = {table: index for index, table in enumerate(EXTRACTION_LOAD_ORDER)}
    by_name = {job.job_name: job for job in jobs}
    sorted_jobs = sorted(
        jobs,
        key=lambda job: (
            load_order.get(job.target_table, len(load_order)),
            job.source_group,
            job.job_name,
        ),
    )

    emitted: list[ExtractionJobConfig] = []
    emitted_names: set[str] = set()
    remaining = list(sorted_jobs)
    while remaining:
        progressed = False
        for job in tuple(remaining):
            dependencies = [name for name in job.depends_on if name in by_name]
            if all(name in emitted_names for name in dependencies):
                emitted.append(job)
                emitted_names.add(job.job_name)
                remaining.remove(job)
                progressed = True
        if not progressed:
            unresolved = ", ".join(job.job_name for job in remaining)
            raise ValueError(f"Unresolved or circular job dependencies: {unresolved}")
    return emitted


def _group_jobs(jobs: list[ExtractionJobConfig]) -> dict[str, tuple[ExtractionJobConfig, ...]]:
    grouped: OrderedDict[str, list[ExtractionJobConfig]] = OrderedDict()
    for job in jobs:
        grouped.setdefault(job.source_group, []).append(job)
    return {group: tuple(group_jobs) for group, group_jobs in grouped.items()}

