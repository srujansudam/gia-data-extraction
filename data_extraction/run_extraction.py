"""CLI skeleton for extraction runs."""

from __future__ import annotations

import argparse
from datetime import date
import os
from typing import Sequence

from data_extraction.config.logging_config import setup_logging
from data_extraction.config.settings import load_config
from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.loaders import load_table
from data_extraction.loaders.manual_file_ingestion import run_manual_file_ingestion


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
    return parser


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)
    _validate_args(parser, args)
    args.tables = () if args.mode == "manual-files" else _parse_tables(parser, args.tables)
    return args


def main(argv: Sequence[str] | None = None) -> int:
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


def _parse_iso_date(
    parser: argparse.ArgumentParser,
    value: str,
    argument_name: str,
) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        parser.error(f"{argument_name} must use YYYY-MM-DD format.")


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
