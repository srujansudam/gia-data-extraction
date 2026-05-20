"""Registry of extraction-owned target tables."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import DateTime, Float, Integer

from data_extraction.constants import EXTRACTION_LOAD_ORDER
from data_extraction.models import target_schema


LoadStrategy = Literal["upsert", "insert_only", "snapshot_delete_reload"]


@dataclass(frozen=True)
class TableSpec:
    table_name: str
    model: type
    load_strategy: LoadStrategy
    business_keys: tuple[tuple[str, ...], ...]
    required_columns: tuple[str, ...]
    expected_columns: tuple[str, ...]
    date_columns: tuple[str, ...]
    numeric_columns: tuple[str, ...]
    snapshot_column: str | None = None
    extraction_owned: bool = True


def _columns_for(model: type):
    return tuple(model.__table__.columns)


def _expected_columns(model: type) -> tuple[str, ...]:
    return tuple(column.name for column in _columns_for(model) if column.name != "id")


def _required_columns(model: type) -> tuple[str, ...]:
    required: list[str] = []
    for column in _columns_for(model):
        if column.name == "id":
            continue
        if column.primary_key and column.autoincrement:
            continue
        if not column.nullable and column.default is None and column.server_default is None:
            required.append(column.name)
    return tuple(required)


def _date_columns(model: type) -> tuple[str, ...]:
    return tuple(
        column.name
        for column in _columns_for(model)
        if isinstance(column.type, DateTime)
    )


def _numeric_columns(model: type) -> tuple[str, ...]:
    return tuple(
        column.name
        for column in _columns_for(model)
        if isinstance(column.type, (Float, Integer)) and column.name != "id"
    )


def _spec(
    table_name: str,
    model: type,
    load_strategy: LoadStrategy,
    business_keys: tuple[tuple[str, ...], ...],
    *,
    snapshot_column: str | None = None,
) -> TableSpec:
    return TableSpec(
        table_name=table_name,
        model=model,
        load_strategy=load_strategy,
        business_keys=business_keys,
        required_columns=_required_columns(model),
        expected_columns=_expected_columns(model),
        date_columns=_date_columns(model),
        numeric_columns=_numeric_columns(model),
        snapshot_column=snapshot_column,
    )


EXTRACTION_TABLE_REGISTRY: dict[str, TableSpec] = {
    "customer_data": _spec(
        "customer_data",
        target_schema.CustomerData,
        "upsert",
        (("customer_code",),),
    ),
    "account_data": _spec(
        "account_data",
        target_schema.AccountData,
        "upsert",
        (("account_number",),),
    ),
    "users": _spec(
        "users",
        target_schema.User,
        "upsert",
        (("user_code",),),
    ),
    "office_accounts": _spec(
        "office_accounts",
        target_schema.OfficeAccounts,
        "upsert",
        (("office_account_number",),),
    ),
    "allowed_third_party": _spec(
        "allowed_third_party",
        target_schema.AllowedThirdParty,
        "upsert",
        (("customer_code", "account_code"),),
    ),
    "third_party_access": _spec(
        "third_party_access",
        target_schema.ThirdPartyAccess,
        "upsert",
        (("customer_code", "account_code"),),
    ),
    "related_parties": _spec(
        "related_parties",
        target_schema.RelatedParties,
        "upsert",
        (("user_code", "customer_code"),),
    ),
    "loans": _spec(
        "loans",
        target_schema.Loan,
        "upsert",
        (("account_number",),),
    ),
    "legal_rulings": _spec(
        "legal_rulings",
        target_schema.LegalRulings,
        "upsert",
        (("deceased_customer_code", "deceased_account_number", "ruling_holder_ID"),),
    ),
    "dormant_account": _spec(
        "dormant_account",
        target_schema.DormantAccount,
        "snapshot_delete_reload",
        (("account_number", "date"),),
        snapshot_column="date",
    ),
    "transaction_data": _spec(
        "transaction_data",
        target_schema.TransactionData,
        "upsert",
        (("transaction_reference",), ("transaction_serial_number",)),
    ),
    "credit_cards": _spec(
        "credit_cards",
        target_schema.CreditCards,
        "upsert",
        (("transaction_reference",),),
    ),
    "exchange_rate": _spec(
        "exchange_rate",
        target_schema.ExchangeRate,
        "upsert",
        (("transaction_id",),),
    ),
    "enquiry": _spec(
        "enquiry",
        target_schema.Enquiry,
        "upsert",
        (("user_code", "function_id", "start_time", "terminal_id", "action"),),
    ),
    "eom_book_balance": _spec(
        "eom_book_balance",
        target_schema.EOMBookBalance,
        "upsert",
        (("eom_date", "account_number"),),
    ),
}


if tuple(EXTRACTION_TABLE_REGISTRY) != EXTRACTION_LOAD_ORDER:
    raise RuntimeError("Extraction table registry must match dependency load order.")


def get_table_spec(table_name: str) -> TableSpec:
    try:
        return EXTRACTION_TABLE_REGISTRY[table_name]
    except KeyError as exc:
        raise KeyError(f"Unknown extraction-owned target table: {table_name}") from exc

