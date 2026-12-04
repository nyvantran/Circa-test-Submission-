"""Checkout calculation CLI for Bài 3 (v2)."""

import json
from pathlib import Path
import sys
from typing import Any

MIN_AMOUNT = 0
MAX_AMOUNT = 1_000_000_000
AUTO_DISCOUNT_THRESHOLD = 440_000
AUTO_DISCOUNT_NUMERATOR = 10
AUTO_DISCOUNT_DENOMINATOR = 100
AUTO_DISCOUNT_CAP = 75_000
FREE_SHIPPING_THRESHOLD = 960_000
ERROR_INVALID_INPUT = "INVALID_INPUT"


def is_valid_amount(value: Any) -> bool:
    """Return True iff value is an exact int (excluding bool) in [0, 1_000_000_000]."""
    return type(value) is int and MIN_AMOUNT <= value <= MAX_AMOUNT


def is_valid_eligible(value: Any, subtotal: int) -> bool:
    """Return True iff value is an exact int (excluding bool) in [0, subtotal]."""
    return type(value) is int and MIN_AMOUNT <= value <= subtotal


def calculate_order(item: Any) -> dict[str, Any]:
    """Validate and calculate checkout amounts for a single v2 order item."""
    if not isinstance(item, dict):
        return {"id": None, "error": ERROR_INVALID_INPUT}

    order_id = item.get("id")
    if not isinstance(order_id, str) or order_id == "":
        return {"id": order_id, "error": ERROR_INVALID_INPUT}

    if "subtotal" not in item or "shipping" not in item or "eligible" not in item:
        return {"id": order_id, "error": ERROR_INVALID_INPUT}

    subtotal = item["subtotal"]
    raw_shipping = item["shipping"]
    eligible = item["eligible"]
    if (
        not is_valid_amount(subtotal)
        or not is_valid_amount(raw_shipping)
        or not is_valid_eligible(eligible, subtotal)
    ):
        return {"id": order_id, "error": ERROR_INVALID_INPUT}

    if eligible > AUTO_DISCOUNT_THRESHOLD:
        automatic_discount = min(
            (eligible * AUTO_DISCOUNT_NUMERATOR) // AUTO_DISCOUNT_DENOMINATOR,
            AUTO_DISCOUNT_CAP,
        )
    else:
        automatic_discount = 0

    voucher_discount = 0
    shipping = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else raw_shipping
    total = subtotal - automatic_discount - voucher_discount + shipping

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": shipping,
        "total": total,
    }


def process_orders(orders: list[Any]) -> list[dict[str, Any]]:
    """Process every element in the input order list without stopping on errors."""
    return [calculate_order(item) for item in orders]


def load_input_json(argv: list[str]) -> list[Any]:
    """Load a JSON array from the given file path argument or from stdin."""
    if argv:
        raw_text = Path(argv[0]).read_text(encoding="utf-8-sig")
    else:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8")
        raw_text = sys.stdin.read().lstrip("\ufeff")

    data = json.loads(raw_text)
    if not isinstance(data, list):
        raise ValueError("Input JSON root must be an array")
    return data


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint: read input JSON array and print calculated JSON array."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = sys.argv[1:] if argv is None else argv
    try:
        orders = load_input_json(args)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error reading input JSON: {exc}", file=sys.stderr)
        return 1

    results = process_orders(orders)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
