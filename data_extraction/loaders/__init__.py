"""Loader helpers for target database access."""

from data_extraction.loaders.db_connection import connect_to_target_db
from data_extraction.loaders.result import LoadResult
from data_extraction.loaders.table_loader import load_table

__all__ = ["LoadResult", "connect_to_target_db", "load_table"]

