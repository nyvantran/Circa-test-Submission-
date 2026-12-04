"""Order filtering and revenue reporting pipeline for Bài 1 (A02)."""

from pathlib import Path
from typing import Callable
import json
import pandas as pd

USD_TO_VND = 24_200
VALID_STATUS = "COMPLETED"
CURRENCY_RATES: dict[str, int] = {
    "VND": 1,
    "USD": USD_TO_VND,
}
ALLOWED_REASONS: tuple[str, ...] = (
    "DUPLICATE",
    "STATUS",
    "MISSING_AMOUNT",
    "NEGATIVE_AMOUNT",
    "CURRENCY",
)
STRING_COLUMNS: tuple[str, ...] = (
    "order_id",
    "customer_id",
    "status",
    "amount",
    "currency",
)

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "A02" / "orders.csv"
CLEAN_CSV = BASE_DIR / "clean.csv"
EXCLUDED_CSV = BASE_DIR / "excluded.csv"
SUMMARY_JSON = BASE_DIR / "summary.json"


def read_orders_csv(file_path: Path | str) -> pd.DataFrame:
    """Read raw orders CSV as strings, normalize whitespace, and add 1-based CSV row numbers."""
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    missing_cols = [col for col in STRING_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in input CSV: {missing_cols}")

    for col in STRING_COLUMNS:
        df[col] = df[col].str.strip()

    df["row"] = (df.index + 2).astype("int64")
    return df


def write_csv(df: pd.DataFrame, file_path: Path | str) -> None:
    """Write a DataFrame to UTF-8 CSV without index."""
    output_path = Path(file_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8", lineterminator="\n")


def read_generated_csvs(
    clean_path: Path | str,
    excluded_path: Path | str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Re-read generated clean.csv and excluded.csv with explicit schemas."""
    clean_df = pd.read_csv(
        clean_path,
        dtype={"order_id": str, "customer_id": str, "revenue_vnd": "int64"},
        keep_default_na=False,
    )
    excluded_df = pd.read_csv(
        excluded_path,
        dtype={"row": "int64", "order_id": str, "reason": str},
        keep_default_na=False,
    )
    return clean_df, excluded_df


def write_summary_json(summary: dict[str, object], file_path: Path | str) -> None:
    """Write summary dictionary to UTF-8 formatted JSON."""
    output_path = Path(file_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    output_path.write_text(content, encoding="utf-8")


def check_duplicate(df: pd.DataFrame) -> pd.Series:
    """Return True for duplicate order_id rows after the first occurrence."""
    return df["order_id"].duplicated(keep="first").astype(bool)


def check_invalid_status(df: pd.DataFrame) -> pd.Series:
    """Return True for rows whose status is not COMPLETED."""
    return (df["status"] != VALID_STATUS).astype(bool)


def check_missing_amount(df: pd.DataFrame) -> pd.Series:
    """Return True for rows with missing or empty amount (preserving '0')."""
    return (df["amount"].isna() | (df["amount"] == "")).astype(bool)


def check_negative_amount(df: pd.DataFrame) -> pd.Series:
    """Return True for rows with negative integer amount (preserving '0')."""
    is_int = df["amount"].str.fullmatch(r"[+-]?\d+").fillna(False).astype(bool)
    numeric = pd.to_numeric(df["amount"].where(is_int), errors="coerce")
    return (is_int & (numeric < 0)).fillna(False).astype(bool)


def check_unsupported_currency(df: pd.DataFrame) -> pd.Series:
    """Return True for rows whose currency is not in CURRENCY_RATES."""
    return (~df["currency"].isin(CURRENCY_RATES)).astype(bool)


FILTER_RULES: tuple[tuple[str, Callable[[pd.DataFrame], pd.Series]], ...] = (
    ("DUPLICATE", check_duplicate),
    ("STATUS", check_invalid_status),
    ("MISSING_AMOUNT", check_missing_amount),
    ("NEGATIVE_AMOUNT", check_negative_amount),
    ("CURRENCY", check_unsupported_currency),
)


def calculate_revenue_vnd(df: pd.DataFrame) -> pd.Series:
    """Convert non-negative integer amounts in supported currencies to VND."""
    if df.empty:
        return pd.Series([], index=df.index, dtype="int64")

    invalid_amounts = ~df["amount"].str.fullmatch(r"\+?\d+").fillna(False).astype(bool)
    if invalid_amounts.any():
        bad_values = df.loc[invalid_amounts, "amount"].tolist()
        raise ValueError(f"Non-integer or invalid amount values in valid rows: {bad_values}")

    amounts = df["amount"].astype("int64")
    rates = df["currency"].map(CURRENCY_RATES)
    if rates.isna().any():
        bad_currencies = df.loc[rates.isna(), "currency"].tolist()
        raise ValueError(f"Unsupported currencies in valid rows: {bad_currencies}")

    return (amounts * rates.astype("int64")).astype("int64")


def filter_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Filter orders according to priority rules and return (clean_df, excluded_df)."""
    reasons = pd.Series(pd.NA, index=df.index, dtype="string")

    for reason_code, rule_fn in FILTER_RULES:
        matched = rule_fn(df)
        mask = reasons.isna() & matched
        reasons = reasons.mask(mask, reason_code)

    excluded_mask = reasons.notna()
    excluded_df = pd.DataFrame(
        {
            "row": df.loc[excluded_mask, "row"].astype("int64"),
            "order_id": df.loc[excluded_mask, "order_id"],
            "reason": reasons.loc[excluded_mask],
        }
    ).reset_index(drop=True)

    valid_df = df.loc[~excluded_mask].copy()
    clean_df = pd.DataFrame(
        {
            "order_id": valid_df["order_id"],
            "customer_id": valid_df["customer_id"],
            "revenue_vnd": calculate_revenue_vnd(valid_df),
        }
    ).reset_index(drop=True)

    return clean_df, excluded_df


def build_summary(
    clean_df: pd.DataFrame,
    excluded_df: pd.DataFrame,
    expected_total_rows: int | None = None,
) -> dict[str, object]:
    """Cross-check re-read clean and excluded DataFrames and compute summary metrics."""
    if clean_df["order_id"].duplicated().any():
        dup_ids = clean_df.loc[clean_df["order_id"].duplicated(), "order_id"].tolist()
        raise ValueError(f"Duplicate order_id found in clean.csv: {dup_ids}")

    if excluded_df["row"].duplicated().any():
        dup_rows = excluded_df.loc[excluded_df["row"].duplicated(), "row"].tolist()
        raise ValueError(f"Duplicate row found in excluded.csv: {dup_rows}")

    invalid_reasons = ~excluded_df["reason"].isin(ALLOWED_REASONS)
    if invalid_reasons.any():
        bad_reasons = excluded_df.loc[invalid_reasons, "reason"].tolist()
        raise ValueError(f"Invalid reason codes found in excluded.csv: {bad_reasons}")

    if expected_total_rows is not None:
        actual_total = len(clean_df) + len(excluded_df)
        if actual_total != expected_total_rows:
            raise ValueError(
                f"Row count mismatch: clean ({len(clean_df)}) + excluded ({len(excluded_df)}) "
                f"!= expected ({expected_total_rows})"
            )

    revenue_by_customer = {
        str(customer_id): int(revenue)
        for customer_id, revenue in clean_df.groupby("customer_id", sort=True)["revenue_vnd"]
        .sum()
        .items()
    }

    return {
        "valid_orders": int(len(clean_df)),
        "revenue_vnd": int(clean_df["revenue_vnd"].sum()),
        "revenue_by_customer": revenue_by_customer,
    }


def main() -> None:
    """Run the Bài 1 filtering pipeline and generate CSV/JSON outputs."""
    orders_df = read_orders_csv(INPUT_CSV)
    clean_df, excluded_df = filter_orders(orders_df)

    write_csv(clean_df, CLEAN_CSV)
    write_csv(excluded_df, EXCLUDED_CSV)

    reread_clean_df, reread_excluded_df = read_generated_csvs(CLEAN_CSV, EXCLUDED_CSV)
    summary = build_summary(
        reread_clean_df,
        reread_excluded_df,
        expected_total_rows=len(orders_df),
    )
    write_summary_json(summary, SUMMARY_JSON)

    print(
        f"Processed {len(orders_df)} rows -> "
        f"valid_orders={summary['valid_orders']}, "
        f"excluded={len(reread_excluded_df)}, "
        f"revenue_vnd={summary['revenue_vnd']}"
    )


if __name__ == "__main__":
    main()
