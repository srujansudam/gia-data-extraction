"""CLI skeleton for extraction runs."""

from __future__ import annotations

import argparse
from datetime import date
import os
from typing import Sequence

from data_extraction.config.logging_config import setup_logging
from data_extraction.config.settings import load_config
from data_extraction.constants import EXTRACTION_LOAD_ORDER


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run GIA data extraction.")
    parser.add_argument("--config", help="Optional JSON config path.")
    parser.add_argument(
        "--mode",
        choices=("backfill", "daily"),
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
    args.tables = _parse_tables(parser, args.tables)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(args.config)
    logger = setup_logging(config.log_level, config.log_file)

    encryption_key_available = bool(os.environ.get(config.db_key_env_var))
    logger.info("Starting %s extraction run.", args.mode)
    logger.info("Target database path configured: %s", config.db_path)
    logger.info("SQLCipher key environment variable present: %s", encryption_key_available)
    logger.info("Tables selected: %s", ", ".join(args.tables))

    if args.dry_run:
        logger.info("Dry-run mode enabled. No source extraction or target load will run.")
    else:
        logger.info("Phase 1 skeleton only. Real source queries and loads are not implemented.")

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


if __name__ == "__main__":
    raise SystemExit(main())
