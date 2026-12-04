"""Automated unit and CLI integration tests for v1 checkout calculator."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import v1  # noqa: E402

SAMPLE_V1_PATH = ROOT_DIR / "A02" / "sample_v1.json"
V1_SCRIPT_PATH = ROOT_DIR / "v1.py"


class TestV1Checkout(unittest.TestCase):
    """Test suite covering Bài 2 (v1) business rules, validation, and CLI."""

    def test_sample_v1_file_cases(self) -> None:
        """Verify expected calculation results for A02/sample_v1.json."""
        sample_rows = json.loads(SAMPLE_V1_PATH.read_text(encoding="utf-8"))
        expected = [
            {
                "id": "S1",
                "automatic_discount": 0,
                "voucher_discount": 0,
                "shipping": 30000,
                "total": 30000,
            },
            {
                "id": "S2",
                "automatic_discount": 0,
                "voucher_discount": 0,
                "shipping": 30000,
                "total": 30001,
            },
            {
                "id": "S3",
                "automatic_discount": 0,
                "voucher_discount": 0,
                "shipping": 30000,
                "total": 469999,
            },
        ]
        self.assertEqual(v1.process_orders(sample_rows), expected)

    def test_automatic_discount_threshold_and_floor_rounding(self) -> None:
        """Automatic 10% discount applies strictly for subtotal > 440,000, floored, excluding shipping."""
        cases = [
            ("at_threshold", 440_000, 30_000, 0, 470_000),
            ("at_threshold_high_shipping", 440_000, 100_000, 0, 540_000),
            ("just_above_floor_1", 440_001, 30_000, 44_000, 426_001),
            ("floor_9", 440_009, 30_000, 44_000, 426_009),
            ("exact_10", 440_010, 30_000, 44_001, 426_009),
            ("no_discount_on_shipping", 500_000, 50_000, 50_000, 500_000),
        ]
        for order_id, subtotal, shipping, expected_auto, expected_total in cases:
            with self.subTest(order_id=order_id):
                result = v1.calculate_order(
                    {"id": order_id, "subtotal": subtotal, "shipping": shipping}
                )
                self.assertEqual(
                    result,
                    {
                        "id": order_id,
                        "automatic_discount": expected_auto,
                        "voucher_discount": 0,
                        "shipping": shipping,
                        "total": expected_total,
                    },
                )

    def test_automatic_discount_cap(self) -> None:
        """Automatic discount is capped at 75,000 VND."""
        cases = [
            ("below_cap", 749_999, 25_000, 74_999, 700_000),
            ("exact_cap", 750_000, 25_000, 75_000, 700_000),
            ("just_above_cap", 750_010, 25_000, 75_000, 700_010),
            ("above_cap", 900_000, 25_000, 75_000, 850_000),
        ]
        for order_id, subtotal, shipping, expected_auto, expected_total in cases:
            with self.subTest(order_id=order_id):
                result = v1.calculate_order(
                    {"id": order_id, "subtotal": subtotal, "shipping": shipping}
                )
                self.assertEqual(
                    result,
                    {
                        "id": order_id,
                        "automatic_discount": expected_auto,
                        "voucher_discount": 0,
                        "shipping": shipping,
                        "total": expected_total,
                    },
                )

    def test_free_shipping_threshold_pre_discount(self) -> None:
        """Shipping becomes 0 when pre-discount subtotal >= 960,000."""
        cases = [
            ("just_below", 959_999, 35_000, 35_000, 919_999),
            ("at_threshold", 960_000, 35_000, 0, 885_000),
            ("at_threshold_zero_ship", 960_000, 0, 0, 885_000),
        ]
        for order_id, subtotal, raw_shipping, expected_shipping, expected_total in cases:
            with self.subTest(order_id=order_id):
                result = v1.calculate_order(
                    {"id": order_id, "subtotal": subtotal, "shipping": raw_shipping}
                )
                self.assertEqual(
                    result,
                    {
                        "id": order_id,
                        "automatic_discount": 75_000,
                        "voucher_discount": 0,
                        "shipping": expected_shipping,
                        "total": expected_total,
                    },
                )

    def test_amount_range_boundaries(self) -> None:
        """Accept boundary integers 0 and 1,000,000,000 for subtotal and shipping."""
        cases = [
            ("min_both", 0, 0, 0, 0, 0),
            ("max_both", 1_000_000_000, 1_000_000_000, 75_000, 0, 999_925_000),
            ("min_sub_max_ship", 0, 1_000_000_000, 0, 1_000_000_000, 1_000_000_000),
        ]
        for order_id, subtotal, raw_shipping, expected_auto, expected_ship, expected_total in cases:
            with self.subTest(order_id=order_id):
                result = v1.calculate_order(
                    {"id": order_id, "subtotal": subtotal, "shipping": raw_shipping}
                )
                self.assertEqual(
                    result,
                    {
                        "id": order_id,
                        "automatic_discount": expected_auto,
                        "voucher_discount": 0,
                        "shipping": expected_ship,
                        "total": expected_total,
                    },
                )

    def test_extra_fields_ignored_and_voucher_always_zero(self) -> None:
        """Ignore unknown fields and always output voucher_discount = 0."""
        result = v1.calculate_order(
            {
                "id": "EXTRA1",
                "subtotal": 500_000,
                "shipping": 20_000,
                "voucher": "SAVE50",
                "voucher_discount": 50_000,
                "eligible": 100_000,
                "note": "ignored",
            }
        )
        self.assertEqual(
            result,
            {
                "id": "EXTRA1",
                "automatic_discount": 50_000,
                "voucher_discount": 0,
                "shipping": 20_000,
                "total": 470_000,
            },
        )

    def test_invalid_subtotal_and_shipping_values(self) -> None:
        """Reject negatives, >1B, booleans, strings, nulls, floats, containers, and missing keys."""
        invalid_values = [
            ("negative", -1),
            ("above_max", 1_000_000_001),
            ("bool_true", True),
            ("bool_false", False),
            ("str_num", "500000"),
            ("str_zero", "0"),
            ("str_empty", ""),
            ("null", None),
            ("float_frac", 500000.5),
            ("float_whole", 500000.0),
            ("float_zero", 0.0),
            ("list_val", []),
            ("dict_val", {}),
        ]
        for label, bad_val in invalid_values:
            for field in ("subtotal", "shipping"):
                with self.subTest(field=field, case=label):
                    payload = {"id": f"bad_{field}_{label}", "subtotal": 100_000, "shipping": 20_000}
                    payload[field] = bad_val
                    result = v1.calculate_order(payload)
                    self.assertEqual(set(result.keys()), {"id", "error"})
                    self.assertEqual(
                        result,
                        {"id": payload["id"], "error": "INVALID_INPUT"},
                    )

        for missing_field in ("subtotal", "shipping"):
            with self.subTest(missing=missing_field):
                payload = {"id": f"missing_{missing_field}", "subtotal": 100_000, "shipping": 20_000}
                del payload[missing_field]
                result = v1.calculate_order(payload)
                self.assertEqual(set(result.keys()), {"id", "error"})
                self.assertEqual(result, {"id": payload["id"], "error": "INVALID_INPUT"})

    def test_invalid_id_and_non_dict_items(self) -> None:
        """Return id and INVALID_INPUT for invalid ids or non-object items."""
        cases = [
            ("missing_id", {"subtotal": 100_000, "shipping": 20_000}, None),
            ("numeric_id", {"id": 123, "subtotal": 100_000, "shipping": 20_000}, 123),
            ("bool_id", {"id": True, "subtotal": 100_000, "shipping": 20_000}, True),
            ("empty_id", {"id": "", "subtotal": 100_000, "shipping": 20_000}, ""),
            ("null_id", {"id": None, "subtotal": 100_000, "shipping": 20_000}, None),
            ("none_item", None, None),
            ("list_item", [1, 2], None),
            ("int_item", 42, None),
            ("str_item", "bad", None),
        ]
        for label, item, expected_id in cases:
            with self.subTest(case=label):
                result = v1.calculate_order(item)
                self.assertEqual(set(result.keys()), {"id", "error"})
                self.assertEqual(result, {"id": expected_id, "error": "INVALID_INPUT"})

    def test_mixed_batch_continues_and_empty_array(self) -> None:
        """Invalid orders do not stop processing of subsequent elements; empty array yields []."""
        self.assertEqual(v1.process_orders([]), [])

        batch = [
            {"id": "O1", "subtotal": 500_000, "shipping": 30_000},
            {"id": "O2", "subtotal": "500000", "shipping": 30_000},
            None,
            {"id": "O3", "subtotal": 960_000, "shipping": 40_000},
            {"id": "O4", "subtotal": 100_000, "shipping": True},
        ]
        expected = [
            {
                "id": "O1",
                "automatic_discount": 50_000,
                "voucher_discount": 0,
                "shipping": 30_000,
                "total": 480_000,
            },
            {"id": "O2", "error": "INVALID_INPUT"},
            {"id": None, "error": "INVALID_INPUT"},
            {
                "id": "O3",
                "automatic_discount": 75_000,
                "voucher_discount": 0,
                "shipping": 0,
                "total": 885_000,
            },
            {"id": "O4", "error": "INVALID_INPUT"},
        ]
        self.assertEqual(v1.process_orders(batch), expected)

    def test_cli_file_and_stdin_integration(self) -> None:
        """Verify CLI execution with file argument, stdin (including BOM), and error exit codes."""
        file_proc = subprocess.run(
            [sys.executable, str(V1_SCRIPT_PATH), str(SAMPLE_V1_PATH)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(file_proc.returncode, 0, msg=file_proc.stderr)
        file_output = json.loads(file_proc.stdout)
        self.assertEqual([row["id"] for row in file_output], ["S1", "S2", "S3"])
        self.assertEqual([row["total"] for row in file_output], [30000, 30001, 469999])

        sample_raw = SAMPLE_V1_PATH.read_text(encoding="utf-8")
        stdin_proc = subprocess.run(
            [sys.executable, str(V1_SCRIPT_PATH)],
            input=sample_raw,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(stdin_proc.returncode, 0, msg=stdin_proc.stderr)
        self.assertEqual(json.loads(stdin_proc.stdout), file_output)

        bom_payload = '\ufeff[{"id": "ĐƠN-1", "subtotal": 500000, "shipping": 20000}]'
        bom_proc = subprocess.run(
            [sys.executable, str(V1_SCRIPT_PATH)],
            input=bom_payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(bom_proc.returncode, 0, msg=bom_proc.stderr)
        self.assertEqual(
            json.loads(bom_proc.stdout),
            [
                {
                    "id": "ĐƠN-1",
                    "automatic_discount": 50000,
                    "voucher_discount": 0,
                    "shipping": 20000,
                    "total": 470000,
                }
            ],
        )

        for label, bad_stdin in [("non_array_root", "{}"), ("malformed_json", "[{]")]:
            with self.subTest(case=label):
                err_proc = subprocess.run(
                    [sys.executable, str(V1_SCRIPT_PATH)],
                    input=bad_stdin,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(err_proc.returncode, 1)
                self.assertTrue(err_proc.stderr.strip())

        missing_proc = subprocess.run(
            [sys.executable, str(V1_SCRIPT_PATH), str(ROOT_DIR / "does_not_exist.json")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(missing_proc.returncode, 1)
        self.assertTrue(missing_proc.stderr.strip())


if __name__ == "__main__":
    unittest.main()
