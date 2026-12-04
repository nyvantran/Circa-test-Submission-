"""Automated unit, parity, and CLI integration tests for v2 checkout calculator."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import v1  # noqa: E402
import v2  # noqa: E402

SAMPLE_V2_PATH = ROOT_DIR / "A02" / "sample_v2.json"
V2_SCRIPT_PATH = ROOT_DIR / "v2.py"


class TestV2Checkout(unittest.TestCase):
    """Test suite covering Bài 3 (v2) eligible discount rules, parity, validation, and CLI."""

    def test_sample_v2_file_cases(self) -> None:
        """Verify expected calculation results for A02/sample_v2.json."""
        sample_rows = json.loads(SAMPLE_V2_PATH.read_text(encoding="utf-8"))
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
        self.assertEqual(v2.process_orders(sample_rows), expected)

    def test_v1_v2_parity_when_eligible_equals_subtotal(self) -> None:
        """Verify v2 preserves exact v1 behavior across all thresholds when eligible == subtotal."""
        subtotals = [
            0,
            1,
            439_999,
            440_000,
            440_001,
            440_009,
            440_010,
            500_000,
            749_999,
            750_000,
            750_010,
            959_999,
            960_000,
            1_000_000_000,
        ]
        shippings = [0, 30_000, 1_000_000_000]
        for subtotal in subtotals:
            for shipping in shippings:
                order_id = f"P_{subtotal}_{shipping}"
                with self.subTest(subtotal=subtotal, shipping=shipping):
                    v1_order = {"id": order_id, "subtotal": subtotal, "shipping": shipping}
                    v2_order = {**v1_order, "eligible": subtotal}
                    self.assertEqual(v2.calculate_order(v2_order), v1.calculate_order(v1_order))

    def test_partial_eligible_discount_floor_and_cap(self) -> None:
        """Discount threshold, 10% floor rounding, and 75k cap depend strictly on eligible."""
        cases = [
            ("eligible_at_440k", 600_000, 440_000, 30_000, 0, 30_000, 630_000),
            ("eligible_440001_floor", 1_000_000, 440_001, 30_000, 44_000, 0, 956_000),
            ("eligible_440009_floor", 1_000_000, 440_009, 30_000, 44_000, 0, 956_000),
            ("eligible_440010_exact", 1_000_000, 440_010, 30_000, 44_001, 0, 955_999),
            ("eligible_500k_no_cap", 900_000, 500_000, 30_000, 50_000, 30_000, 880_000),
            ("eligible_below_cap", 900_000, 749_999, 25_000, 74_999, 25_000, 850_001),
            ("eligible_exact_cap", 900_000, 750_000, 25_000, 75_000, 25_000, 850_000),
            ("eligible_above_cap", 900_000, 750_010, 25_000, 75_000, 25_000, 850_000),
        ]
        for (
            order_id,
            subtotal,
            eligible,
            raw_shipping,
            expected_auto,
            expected_ship,
            expected_total,
        ) in cases:
            with self.subTest(order_id=order_id):
                result = v2.calculate_order(
                    {
                        "id": order_id,
                        "subtotal": subtotal,
                        "eligible": eligible,
                        "shipping": raw_shipping,
                    }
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

    def test_free_shipping_and_total_use_full_subtotal(self) -> None:
        """Free shipping (>= 960,000) and total continue using full pre-discount subtotal."""
        cases = [
            ("ship_free_eligible_0", 960_000, 0, 35_000, 0, 0, 960_000),
            ("ship_free_eligible_440k", 960_000, 440_000, 35_000, 0, 0, 960_000),
            ("ship_free_eligible_500k", 960_000, 500_000, 35_000, 50_000, 0, 910_000),
            ("ship_paid_just_below", 959_999, 959_999, 35_000, 75_000, 35_000, 919_999),
        ]
        for (
            order_id,
            subtotal,
            eligible,
            raw_shipping,
            expected_auto,
            expected_ship,
            expected_total,
        ) in cases:
            with self.subTest(order_id=order_id):
                result = v2.calculate_order(
                    {
                        "id": order_id,
                        "subtotal": subtotal,
                        "eligible": eligible,
                        "shipping": raw_shipping,
                    }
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

    def test_amount_and_eligible_range_boundaries(self) -> None:
        """Verify 0 and 1,000,000,000 boundaries with eligible in [0, subtotal]."""
        cases = [
            ("all_zero", 0, 0, 0, 0, 0, 0),
            ("max_sub_zero_eligible", 1_000_000_000, 0, 1_000_000_000, 0, 0, 1_000_000_000),
            (
                "all_max",
                1_000_000_000,
                1_000_000_000,
                1_000_000_000,
                75_000,
                0,
                999_925_000,
            ),
        ]
        for (
            order_id,
            subtotal,
            eligible,
            raw_shipping,
            expected_auto,
            expected_ship,
            expected_total,
        ) in cases:
            with self.subTest(order_id=order_id):
                result = v2.calculate_order(
                    {
                        "id": order_id,
                        "subtotal": subtotal,
                        "eligible": eligible,
                        "shipping": raw_shipping,
                    }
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

    def test_strict_eligible_validation(self) -> None:
        """Reject missing, negative, > subtotal, boolean, string, null, float, and container eligible."""
        missing_res = v2.calculate_order(
            {"id": "missing_eligible", "subtotal": 500_000, "shipping": 20_000}
        )
        self.assertEqual(set(missing_res.keys()), {"id", "error"})
        self.assertEqual(missing_res, {"id": "missing_eligible", "error": "INVALID_INPUT"})

        gt_zero_res = v2.calculate_order(
            {"id": "gt_zero_sub", "subtotal": 0, "eligible": 1, "shipping": 20_000}
        )
        self.assertEqual(set(gt_zero_res.keys()), {"id", "error"})
        self.assertEqual(gt_zero_res, {"id": "gt_zero_sub", "error": "INVALID_INPUT"})

        bad_eligibles = [
            ("negative", -1),
            ("gt_subtotal", 500_001),
            ("bool_true", True),
            ("bool_false", False),
            ("str_zero", "0"),
            ("str_num", "500000"),
            ("str_empty", ""),
            ("null", None),
            ("float_zero", 0.0),
            ("float_frac", 450000.5),
            ("list_val", []),
            ("dict_val", {}),
        ]
        for label, bad_val in bad_eligibles:
            with self.subTest(case=label):
                order_id = f"bad_eligible_{label}"
                result = v2.calculate_order(
                    {
                        "id": order_id,
                        "subtotal": 500_000,
                        "eligible": bad_val,
                        "shipping": 20_000,
                    }
                )
                self.assertEqual(set(result.keys()), {"id", "error"})
                self.assertEqual(result, {"id": order_id, "error": "INVALID_INPUT"})

    def test_inherited_invalid_fields_and_extra_fields_ignored(self) -> None:
        """Preserve strict validation on subtotal, shipping, id, non-dict items, and ignore extras."""
        valid_with_extras = v2.calculate_order(
            {
                "id": "EXTRA2",
                "subtotal": 800_000,
                "eligible": 500_000,
                "shipping": 20_000,
                "voucher": "PROMO",
                "voucher_discount": 99_000,
                "extra": {"nested": True},
            }
        )
        self.assertEqual(
            valid_with_extras,
            {
                "id": "EXTRA2",
                "automatic_discount": 50_000,
                "voucher_discount": 0,
                "shipping": 20_000,
                "total": 770_000,
            },
        )

        invalid_values = [-1, 1_000_000_001, True, False, "100", None, 100.5, 100.0, [], {}]
        for field in ("subtotal", "shipping"):
            for bad_val in invalid_values:
                with self.subTest(field=field, value=repr(bad_val)):
                    payload = {
                        "id": f"bad_{field}",
                        "subtotal": 500_000,
                        "eligible": 0,
                        "shipping": 20_000,
                    }
                    payload[field] = bad_val
                    result = v2.calculate_order(payload)
                    self.assertEqual(set(result.keys()), {"id", "error"})
                    self.assertEqual(result, {"id": payload["id"], "error": "INVALID_INPUT"})

        for missing_field in ("subtotal", "shipping"):
            with self.subTest(missing=missing_field):
                payload = {
                    "id": f"missing_{missing_field}",
                    "subtotal": 500_000,
                    "eligible": 100_000,
                    "shipping": 20_000,
                }
                del payload[missing_field]
                result = v2.calculate_order(payload)
                self.assertEqual(set(result.keys()), {"id", "error"})
                self.assertEqual(result, {"id": payload["id"], "error": "INVALID_INPUT"})

        non_dict_or_bad_id = [
            ({"subtotal": 100_000, "eligible": 100_000, "shipping": 20_000}, None),
            ({"id": 123, "subtotal": 100_000, "eligible": 100_000, "shipping": 20_000}, 123),
            ({"id": "", "subtotal": 100_000, "eligible": 100_000, "shipping": 20_000}, ""),
            ({"id": None, "subtotal": 100_000, "eligible": 100_000, "shipping": 20_000}, None),
            (None, None),
            ([1, 2], None),
            ("bad", None),
        ]
        for item, expected_id in non_dict_or_bad_id:
            with self.subTest(item=repr(item)):
                result = v2.calculate_order(item)
                self.assertEqual(set(result.keys()), {"id", "error"})
                self.assertEqual(result, {"id": expected_id, "error": "INVALID_INPUT"})

    def test_mixed_batch_continues_and_cli_integration(self) -> None:
        """Verify batch resilience, empty array, and CLI via file, stdin, BOM, and invalid roots."""
        self.assertEqual(v2.process_orders([]), [])

        batch = [
            {"id": "V1", "subtotal": 960_000, "eligible": 500_000, "shipping": 35_000},
            {"id": "V2", "subtotal": 500_000, "eligible": 500_001, "shipping": 30_000},
            None,
            {"id": "V3", "subtotal": 500_000, "shipping": 30_000},
            {"id": "V4", "subtotal": 800_000, "eligible": 800_000, "shipping": 20_000},
        ]
        expected_batch = [
            {
                "id": "V1",
                "automatic_discount": 50_000,
                "voucher_discount": 0,
                "shipping": 0,
                "total": 910_000,
            },
            {"id": "V2", "error": "INVALID_INPUT"},
            {"id": None, "error": "INVALID_INPUT"},
            {"id": "V3", "error": "INVALID_INPUT"},
            {
                "id": "V4",
                "automatic_discount": 75_000,
                "voucher_discount": 0,
                "shipping": 20_000,
                "total": 745_000,
            },
        ]
        self.assertEqual(v2.process_orders(batch), expected_batch)

        file_proc = subprocess.run(
            [sys.executable, str(V2_SCRIPT_PATH), str(SAMPLE_V2_PATH)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(file_proc.returncode, 0, msg=file_proc.stderr)
        file_output = json.loads(file_proc.stdout)
        self.assertEqual([row["id"] for row in file_output], ["S1", "S2", "S3"])
        self.assertEqual([row["total"] for row in file_output], [30000, 30001, 469999])

        sample_raw = SAMPLE_V2_PATH.read_text(encoding="utf-8")
        stdin_proc = subprocess.run(
            [sys.executable, str(V2_SCRIPT_PATH)],
            input=sample_raw,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(stdin_proc.returncode, 0, msg=stdin_proc.stderr)
        self.assertEqual(json.loads(stdin_proc.stdout), file_output)

        bom_payload = '\ufeff[{"id": "ĐƠN-2", "subtotal": 960000, "eligible": 500000, "shipping": 35000}]'
        bom_proc = subprocess.run(
            [sys.executable, str(V2_SCRIPT_PATH)],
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
                    "id": "ĐƠN-2",
                    "automatic_discount": 50000,
                    "voucher_discount": 0,
                    "shipping": 0,
                    "total": 910000,
                }
            ],
        )

        for label, bad_stdin in [("non_array_root", "{}"), ("malformed_json", "[{]")]:
            with self.subTest(case=label):
                err_proc = subprocess.run(
                    [sys.executable, str(V2_SCRIPT_PATH)],
                    input=bad_stdin,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(err_proc.returncode, 1)
                self.assertTrue(err_proc.stderr.strip())

        missing_proc = subprocess.run(
            [sys.executable, str(V2_SCRIPT_PATH), str(ROOT_DIR / "does_not_exist_v2.json")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(missing_proc.returncode, 1)
        self.assertTrue(missing_proc.stderr.strip())


if __name__ == "__main__":
    unittest.main()
