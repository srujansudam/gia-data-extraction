"""CLI skeleton for extraction runs."""

from __future__ import annotations

import argparse
from datetime import date
import json
import os
import sys
from typing import Sequence

from data_extraction.config.logging_config import setup_logging
from data_extraction.config.extraction_jobs import load_extraction_jobs_config
from data_extraction.config.settings import load_config
from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.admin import export_logs
from data_extraction.credentials.factory import build_credential_provider
from data_extraction.extraction import RunContext, run_orchestrated_jobs
from data_extraction.loaders import load_table
from data_extraction.loaders.manual_file_ingestion import run_manual_file_ingestion
from data_extraction.retention import apply_retention_policy, load_retention_policy_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run GIA data extraction.")
    parser.add_argument("--config", help="Optional JSON config path.")
    parser.add_argument(
        "--mode",
        choices=("backfill", "daily", "manual-files"),
        required=True,
        help="Extraction mode.",
    )
    parser.add_argument("--from-date", dest="from_date", help="Backfill start date.")
    parser.add_argument("--to-date", dest="to_date", help="Backfill end date.")
    parser.add_argument("--run-date", dest="run_date", help="Daily extraction date.")
    parser.add_argument(
        "--tables",
        help="Comma-separated target tables to extract. Defaults to dependency load order.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Plan without loading data.")
    parser.add_argument("--jobs-config", help="Optional extraction jobs JSON config path.")
    parser.add_argument("--retention-config", help="Optional retention policy JSON config path.")
    parser.add_argument(
        "--sources",
        help="Comma-separated source groups or source names to run.",
    )
    parser.add_argument(
        "--fail-fast",
        choices=("true", "false"),
        default="true",
        help="Stop on first failed job. Defaults to true.",
    )
    return parser


def build_admin_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GIA extraction admin commands.")
    parser.add_argument("--config", help="Optional JSON config path.")
    subparsers = parser.add_subparsers(dest="admin_command", required=True)
    export_parser = subparsers.add_parser("export-logs")
    export_parser.add_argument("--config", help="Optional JSON config path.")
    export_parser.add_argument("--from-date", required=True)
    export_parser.add_argument("--to-date", required=True)
    export_parser.add_argument("--output", required=True)
    export_parser.add_argument("--format", choices=("csv", "jsonl"))
    retention_parser = subparsers.add_parser("apply-retention")
    retention_parser.add_argument("--config", help="Optional JSON config path.")
    retention_parser.add_argument("--retention-config", required=True)
    retention_parser.add_argument("--as-of-date", required=True)
    retention_parser.add_argument("--dry-run", action="store_true")
    return parser


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)
    _validate_args(parser, args)
    args.tables = () if args.mode == "manual-files" else _parse_tables(parser, args.tables)
    args.sources = _parse_sources(args.sources)
    args.fail_fast = args.fail_fast == "true"
    return args


def main(argv: Sequence[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and len(argv) > 0 and argv[0] == "admin":
        return _main_admin(argv[1:])

    args = parse_args(argv)
    config = load_config(None if args.mode == "manual-files" else args.config)
    logger = setup_logging(config.log_level, config.log_file)

    encryption_key_available = bool(os.environ.get(config.db_key_env_var))
    logger.info("Starting %s extraction run.", args.mode)
    logger.info("Target database path configured: %s", config.db_path)
    logger.info("SQLCipher key environment variable present: %s", encryption_key_available)
    if args.tables:
        logger.info("Tables selected: %s", ", ".join(args.tables))

    if args.mode == "manual-files":
        results = run_manual_file_ingestion(
            args.config,
            config,
            dry_run=args.dry_run,
        )
        for result in results:
            logger.info(
                "Manual file result for %s: attempted=%s valid=%s inserted=%s "
                "updated=%s rejected=%s dry_run=%s",
                result.table_name,
                result.attempted_count,
                result.valid_count,
                result.inserted_count,
                result.updated_count,
                result.rejected_count,
                result.dry_run,
            )
        return 0

    if args.jobs_config:
        jobs_config = load_extraction_jobs_config(args.jobs_config)
        context = _build_run_context(args, config)
        retention_policy = (
            load_retention_policy_config(args.retention_config)
            if args.retention_config
            else None
        )
        credential_provider = build_credential_provider(config)
        summary = run_orchestrated_jobs(
            jobs_config.jobs,
            context,
            retention_policy=retention_policy,
            app_config=config,
            credential_provider=credential_provider,
        )
        logger.info(
            "Run summary written to %s: planned=%s succeeded=%s failed=%s "
            "attempted=%s inserted=%s updated=%s rejected=%s",
            context.summary_path,
            summary.jobs_planned,
            summary.jobs_succeeded,
            summary.jobs_failed,
            summary.rows_attempted,
            summary.rows_inserted,
            summary.rows_updated,
            summary.rows_rejected,
        )
        return 1 if summary.jobs_failed else 0

    if args.dry_run:
        logger.info("Dry-run mode enabled. Running loader validation with sample records.")
        run_context = {"config": config}
        for table_name in args.tables:
            result = load_table(
                table_name,
                _sample_records_for_dry_run(table_name),
                db_session=None,
                run_context=run_context,
                dry_run=True,
            )
            logger.info(
                "Dry-run result for %s: attempted=%s valid=%s rejected=%s",
                table_name,
                result.attempted_count,
                result.valid_count,
                result.rejected_count,
            )
    else:
        logger.info("Real source extraction and target loading are not implemented yet.")

    return 0


def _validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.mode == "backfill":
        if not args.from_date or not args.to_date:
            parser.error("--mode backfill requires --from-date and --to-date.")
        _parse_iso_date(parser, args.from_date, "--from-date")
        _parse_iso_date(parser, args.to_date, "--to-date")
        if args.run_date:
            parser.error("--run-date is only valid with --mode daily.")

    if args.mode == "daily":
        if not args.run_date:
            parser.error("--mode daily requires --run-date.")
        _parse_iso_date(parser, args.run_date, "--run-date")
        if args.from_date or args.to_date:
            parser.error("--from-date and --to-date are only valid with --mode backfill.")

    if args.mode == "manual-files":
        if not args.config:
            parser.error("--mode manual-files requires --config.")
        if args.jobs_config:
            parser.error("--jobs-config is not valid with --mode manual-files.")
        if args.run_date or args.from_date or args.to_date:
            parser.error("Date arguments are not valid with --mode manual-files.")
        if args.tables:
            parser.error("--tables is not valid with --mode manual-files.")


def _parse_tables(
    parser: argparse.ArgumentParser,
    raw_tables: str | None,
) -> tuple[str, ...]:
    if not raw_tables:
        return EXTRACTION_LOAD_ORDER

    tables = tuple(table.strip() for table in raw_tables.split(",") if table.strip())
    unknown_tables = set(tables) - set(EXTRACTION_LOAD_ORDER)
    if unknown_tables:
        unknown = ", ".join(sorted(unknown_tables))
        parser.error(f"Unknown target table(s): {unknown}")
    return tables


def _parse_sources(raw_sources: str | None) -> tuple[str, ...]:
    if not raw_sources:
        return ()
    return tuple(source.strip() for source in raw_sources.split(",") if source.strip())


def _parse_iso_date(
    parser: argparse.ArgumentParser,
    value: str,
    argument_name: str,
) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        parser.error(f"{argument_name} must use YYYY-MM-DD format.")


def _build_run_context(args: argparse.Namespace, config) -> RunContext:
    return RunContext(
        mode=args.mode,
        dry_run=args.dry_run,
        run_date=date.fromisoformat(args.run_date) if args.run_date else None,
        from_date=date.fromisoformat(args.from_date) if args.from_date else None,
        to_date=date.fromisoformat(args.to_date) if args.to_date else None,
        selected_tables=args.tables,
        selected_sources=args.sources,
        config_paths=tuple(
            path for path in (args.config, args.jobs_config, args.retention_config) if path
        ),
        rejected_records_dir=config.rejected_records_dir,
        run_summary_dir=config.run_summary_dir,
        target_db_path=config.db_path,
        credential_provider_type=config.credential_provider_type,
        db_encryption_configured=config.db_encryption_enabled,
        log_file_path=config.log_file,
        db_logging_enabled=config.db_logging_enabled,
        fail_fast=args.fail_fast,
    )


def _main_admin(argv: Sequence[str] | None = None) -> int:
    parser = build_admin_parser()
    args = parser.parse_args(argv)
    config = load_config(args.config)
    credential_provider = build_credential_provider(config)
    if args.admin_command == "export-logs":
        export_logs(
            config,
            credential_provider,
            from_date=args.from_date,
            to_date=args.to_date,
            output_path=args.output,
            output_format=args.format,
        )
        return 0
    if args.admin_command == "apply-retention":
        retention_policy = load_retention_policy_config(args.retention_config)
        result = apply_retention_policy(
            retention_policy,
            config,
            credential_provider,
            as_of_date=date.fromisoformat(args.as_of_date),
            dry_run=args.dry_run,
        )
        print(json.dumps(result.to_dict(), indent=2))
        return 1 if result.errors else 0
    parser.error(f"Unknown admin command: {args.admin_command}")


def _sample_records_for_dry_run(table_name: str) -> list[dict[str, object]]:
    """Return one in-memory record for exercising dry-run validation only."""

    samples: dict[str, list[dict[str, object]]] = {
        "customer_data": [{"customer_code": "CUST001"}],
        "account_data": [{"account_number": "ACC001", "customer_code": "CUST001"}],
        "users": [{"user_code": "USR001"}],
        "office_accounts": [{"office_account_number": "OFF001"}],
        "allowed_third_party": [
            {"customer_code": "CUST001", "account_code": "ACC001"}
        ],
        "third_party_access": [
            {"customer_code": "CUST001", "account_code": "ACC001"}
        ],
        "related_parties": [{"user_code": "USR001", "customer_code": "CUST001"}],
        "loans": [{"account_number": "ACC001", "customer_code": "CUST001"}],
        "legal_rulings": [
            {
                "deceased_customer_code": "CUST001",
                "deceased_account_number": "ACC001",
                "ruling_holder_ID": "CUST002",
            }
        ],
        "dormant_account": [
            {"account_number": "ACC001", "date": "2026-05-20", "dormant": True}
        ],
        "transaction_data": [{"transaction_reference": "TXN001"}],
        "credit_cards": [
            {
                "transaction_reference": "CARD001",
                "user_code": "USR001",
                "date": "2026-05-20",
            }
        ],
        "exchange_rate": [
            {
                "transaction_id": 1,
                "customer_code": "CUST001",
                "base_currency": "EUR",
                "transaction_type": "buy",
                "amount": 100.0,
                "transaction_currency": "USD",
                "exchange_rate": 1.1,
            }
        ],
        "enquiry": [
            {
                "user_code": "USR001",
                "function_id": "FUNC001",
                "start_time": "2026-05-20T09:00:00",
                "terminal_id": "TERM001",
                "action": "VIEW",
            }
        ],
        "eom_book_balance": [
            {
                "eom_date": "2026-05-20",
                "customer_code": "CUST001",
                "account_number": "ACC001",
                "book_balance": 1000.0,
            }
        ],
    }
    return samples[table_name]


if __name__ == "__main__":
    raise SystemExit(main())
