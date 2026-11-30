# Software Engineering Assignment #06 — StockCheck Lite

## Context & Constraints
- **Assignment:** Assignment #06 (Software Engineering)
- **Chosen Small, Non-Sensitive Application:** `StockCheck Lite` (Small-Shop Inventory Checker)
- **Core Feature (Identical Across Both Approaches):** **Reorder & Stock Status Evaluation** — validates 5 item inventory inputs (`sku`, `current_stock`, `daily_usage`, `lead_time_days`, `safety_stock`), computes `reorder_point`, `days_of_cover`, stock `status`, and `recommended_order_qty`, and returns deterministic structured output or field-specific validation errors.
- **Data & Safety Rule Compliance:** Uses only fictional sample SKUs and quantities (`ITEM-101`, `SKU-202`, etc.). Zero personal identifiers, student/user records, credentials, API keys, or external scans are included.

---

## 1. Task #01 — Baseline and Requirements

### Project Summary (150–250 Words)
StockCheck Lite is an inventory reorder and stock status evaluator designed for small-shop operators and storeroom coordinators who track low-volume consumables without enterprise ERP software. Manually estimating when to restock items leads to inconsistent reorder points, unexpected stockouts, and avoidable rush orders when supplier lead times are ignored.

The single core feature implemented across both approaches is deterministic Reorder & Stock Status Evaluation. Given five inputs (item SKU, current stock on hand, average daily usage, supplier lead time in days, and safety stock buffer), the feature validates every field against explicit type and range rules, computes the reorder point and days of cover, classifies inventory into one of four statuses (OUT_OF_STOCK, CRITICAL_LOW, REORDER_NOW, or OK), and calculates a recommended seven-day replenishment order quantity. Invalid inputs produce structured, field-specific error feedback rather than silent miscalculations.

The scope is intentionally bounded to single-item, stateless evaluation using fictional sample data, with optional local CSV export in the code-based CLI and formula-based row evaluation in the low-code spreadsheet. Multi-warehouse synchronization, supplier API integration, user authentication, and live database persistence are explicitly excluded.

**Exact word count:** 178 words

### Observable Acceptance Criteria (6 Criteria)
1. **Valid Input Normalization & Classification:** When valid inputs are supplied, `sku` is trimmed and uppercased, `reorder_point` equals `(daily_usage * lead_time_days) + safety_stock`, and `status` is assigned deterministically in precedence order: `OUT_OF_STOCK` (`current_stock == 0`), `CRITICAL_LOW` (`current_stock <= safety_stock`), `REORDER_NOW` (`current_stock <= reorder_point`), otherwise `OK`.
2. **Cross-Platform Rounding Parity:** `days_of_cover` equals `current_stock / daily_usage` rounded to 1 decimal place using half-up rounding (`ROUND_HALF_UP` in Python, `ROUND(..., 1)` in Google Sheets) so ties such as `13 / 4 = 3.25` produce `3.3` in both implementations.
3. **Replenishment Quantity Calculation:** When `status == "OK"`, `recommended_order_qty` is `0`; otherwise, `recommended_order_qty = max(0, (daily_usage * (lead_time_days + 7)) + safety_stock - current_stock)`.
4. **Invalid Input Rejection & Error Feedback:** Missing fields, non-integer numbers (floats, booleans, non-numeric strings), out-of-range integers, or SKUs failing `^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$` are rejected with `INVALID_INPUT: <field errors>` and never produce partial numeric calculations or raw stack traces.
5. **Failure Handling on CLI & Export:** Invalid inputs return a non-zero CLI exit status (`1`), and unwriteable `--export-csv` paths report a clean `ERROR:` message to `stderr` with exit code `2` instead of crashing.
6. **Idempotency:** Repeated evaluations with identical inputs (including case/whitespace variations in `sku`) produce identical outputs without mutating internal calculation state.

### Exact Inputs, Rules, Outputs, and Examples

| Input Field | Type | Validation Rule |
| :--- | :--- | :--- |
| `sku` | String | Required after trim; 3–20 chars; regex `^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$`; normalized to UPPERCASE |
| `current_stock` | Integer | Required; whole integer (no bool/float); `0 <= current_stock <= 100000` |
| `daily_usage` | Integer | Required; whole integer (no bool/float); `1 <= daily_usage <= 10000` |
| `lead_time_days` | Integer | Required; whole integer (no bool/float); `0 <= lead_time_days <= 365` |
| `safety_stock` | Integer | Required; whole integer (no bool/float); `0 <= safety_stock <= 50000` |

**Example Data & Expected Results:**
- **Example A (Normal `REORDER_NOW`):** `sku="SKU-202"`, `current_stock=25`, `daily_usage=5`, `lead_time_days=4`, `safety_stock=10`
  - `reorder_point = (5 * 4) + 10 = 30`, `days_of_cover = 5.0`, `status = "REORDER_NOW"`, `recommended_order_qty = max(0, (5 * 11) + 10 - 25) = 40`
  - Formatted message: `[REORDER_NOW] SKU-202: reorder_point=30, days_of_cover=5.0, order_qty=40`
- **Example B (Invalid Input):** `sku="-123"`, `current_stock=10.5`, `daily_usage=2`, `lead_time_days=1`, `safety_stock=0`
  - `ok = False`
  - Formatted message: `INVALID_INPUT: sku must be 3-20 characters, start with a letter or digit, and use only letters, digits, '-' or '_'; current_stock must be a whole integer`

### Environment & Baseline Evidence
- **OS:** `Linux 7.3.5-zen1-1-zen x86_64 GNU/Linux`
- **Code Runtime / Language:** `Python 3.14.10` (standard library only; zero external dependencies)
- **Version Control:** `git version 2.56.1`
- **Low-Code Tool:** `Google Sheets + Google Forms` (free tier)
- **Browser / Editor:** `[TODO: specify browser and code editor used on your workstation]`
- **Baseline Commit / Screenshot:** `[TODO: attach baseline screenshot/commit hash]` (local workspace baseline commit recorded as `e175a88` prior to Task #05 fixes)

---

## 2. Task #02 — Code-Based Implementation

### Architecture Separation
The module `stockcheck.py` enforces three explicit layers:
1. **Input Validation (`_validate_int_field`, `validate_inputs`):** Validates types, integer bounds, and SKU format, returning either a frozen `ValidatedStockInput` dataclass or a list of error strings.
2. **Core Business Logic (`compute_reorder_status`):** Pure deterministic calculation of `reorder_point`, `days_of_cover`, `status`, and `recommended_order_qty` with no I/O side effects.
3. **User-Facing Output / Formatting (`format_result`, `_sanitize_csv_cell`, `export_csv_row`, `main`):** Formats human-readable CLI lines, JSON objects (`--json`), and formula-safe CSV rows (`--export-csv`).

### Complete Runnable Source Code
- Source module: `stockcheck.py` (patched v2 at commit `3f76ff6`; baseline v1 at `e175a88` is audited in Task #05)
- Unit & regression suite: `test_stockcheck.py`

### Step-by-Step Build & Run Instructions
1. Verify Python 3.10+ is installed (`python3 --version`; verified on `Python 3.14.10`). No `pip install` or virtual environment is required because only the Python standard library is used.
2. Run the unit and regression test suite:
   ```bash
   python3 -m unittest -v test_stockcheck.py
   ```
3. Run a single CLI evaluation (human-readable output):
   ```bash
   python3 stockcheck.py --sku "item-101" --stock 80 --usage 5 --lead-time 4 --safety-stock 10
   ```
4. Run with JSON output and optional CSV export:
   ```bash
   python3 stockcheck.py --sku "SKU-202" --stock 25 --usage 5 --lead-time 4 --safety-stock 10 --json --export-csv sample_runs.csv
   ```

### AI-Use Record (Task #02)
- **Tool:** Antigravity AI coding assistant
- **Date:** `2026-11-30`
- **Prompt Summary:** Requested a layered Python 3 implementation of `StockCheck Lite` separating input validation, deterministic reorder logic, and CLI/CSV formatting, plus `unittest` coverage.
- **Output Used:** Initial dataclass layout, 3-layer function structure, `argparse` CLI wrapper, and baseline `unittest` suite (`e175a88`).
- **Problems Found:** Read-only audit (Task #05) found 4 confirmed defects in the baseline output: (1) `bool` accepted as `int`, (2) `round()` half-to-even mismatch with Google Sheets `ROUND`, (3) leading `-` allowed in SKU regex + unescaped CSV export cells, and (4) CLI always exiting `0` and crashing on `OSError`.
- **Changes Made:** Rejected `bool` explicitly, switched `days_of_cover` to `Decimal(..., ROUND_HALF_UP)`, tightened `SKU_PATTERN` to require an alphanumeric first character, added `_sanitize_csv_cell`, and added explicit exit codes `1` and `2`.
- **Verification Sources:** Direct execution of `python3 -m unittest -v test_stockcheck.py` (13/13 passing) and direct Python CLI invocations on all 10 common test cases.
- **Substantive Manual Decisions for User Verification:** Confirm that `ROUND_HALF_UP` (matching spreadsheets) and the 7-day replenishment horizon (`lead_time_days + 7`) match your assignment expectations, and verify CLI behavior locally.

### Code-Based Evidence Placeholder
`[TODO: attach screenshot/demo evidence of code-based run]`

---

## 3. Task #03 — Low-Code / No-Code Implementation (Google Sheets + Google Forms)

### Platform Choice
**Google Sheets + Google Forms** (free Google account, no paid subscriptions or paid add-ons).

### Step-by-Step Configuration
1. **Create the Google Form (Optional Structured Entry):**
   - Add 5 required Short Answer questions matching the exact field order:
     1. `sku` (Short answer; Response validation: Regular expression -> Matches -> `^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$`)
     2. `current_stock` (Short answer; Response validation: Whole number -> Between `0` and `100000`)
     3. `daily_usage` (Short answer; Response validation: Whole number -> Between `1` and `10000`)
     4. `lead_time_days` (Short answer; Response validation: Whole number -> Between `0` and `365`)
     5. `safety_stock` (Short answer; Response validation: Whole number -> Between `0` and `50000`)
   - Link responses to a Google Sheet. Note: For testing invalid inputs (TC-07, TC-08, TC-10) directly inside the Sheet, enter test rows on a dedicated `TestRunner` tab (columns `A`–`E`) so Form validation does not block invalid-input test cases.
2. **Configure Sheet Columns (`TestRunner` tab, Row 1 headers, Row 2 formulas):**
   - **Input columns:** `A2`=`sku`, `B2`=`current_stock`, `C2`=`daily_usage`, `D2`=`lead_time_days`, `E2`=`safety_stock`.
   - **Column `F2` (`normalized_sku`):**
     ```excel
     =UPPER(TRIM(TO_TEXT(A2)))
     ```
   - **Column `G2` (`validation_errors`):**
     ```excel
     =TEXTJOIN("; ", TRUE,
       IF(LEN(TRIM(TO_TEXT(A2)))=0, "sku is required", IF(NOT(REGEXMATCH(UPPER(TRIM(TO_TEXT(A2))), "^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$")), "sku must be 3-20 characters, start with a letter or digit, and use only letters, digits, '-' or '_'", "")),
       IF(LEN(TRIM(TO_TEXT(B2)))=0, "current_stock is required", IF(OR(NOT(ISNUMBER(B2)), B2<>INT(B2)), "current_stock must be a whole integer", IF(OR(B2<0, B2>100000), "current_stock must be between 0 and 100000", ""))),
       IF(LEN(TRIM(TO_TEXT(C2)))=0, "daily_usage is required", IF(OR(NOT(ISNUMBER(C2)), C2<>INT(C2)), "daily_usage must be a whole integer", IF(OR(C2<1, C2>10000), "daily_usage must be between 1 and 10000", ""))),
       IF(LEN(TRIM(TO_TEXT(D2)))=0, "lead_time_days is required", IF(OR(NOT(ISNUMBER(D2)), D2<>INT(D2)), "lead_time_days must be a whole integer", IF(OR(D2<0, D2>365), "lead_time_days must be between 0 and 365", ""))),
       IF(LEN(TRIM(TO_TEXT(E2)))=0, "safety_stock is required", IF(OR(NOT(ISNUMBER(E2)), E2<>INT(E2)), "safety_stock must be a whole integer", IF(OR(E2<0, E2>50000), "safety_stock must be between 0 and 50000", "")))
     )
     ```
   - **Column `H2` (`reorder_point`):**
     ```excel
     =IF(G2<>"", "", (C2*D2)+E2)
     ```
   - **Column `I2` (`days_of_cover`):**
     ```excel
     =IF(G2<>"", "", ROUND(B2/C2, 1))
     ```
   - **Column `J2` (`status`):**
     ```excel
     =IF(G2<>"", "", IFS(B2=0, "OUT_OF_STOCK", B2<=E2, "CRITICAL_LOW", B2<=H2, "REORDER_NOW", TRUE, "OK"))
     ```
   - **Column `K2` (`recommended_order_qty`):**
     ```excel
     =IF(G2<>"", "", IF(J2="OK", 0, MAX(0, (C2*(D2+7))+E2-B2)))
     ```
   - **Column `L2` (`message`):**
     ```excel
     =IF(G2<>"", "INVALID_INPUT: "&G2, "["&J2&"] "&F2&": reorder_point="&H2&", days_of_cover="&TEXT(I2,"0.0")&", order_qty="&K2)
     ```
3. **Copy formulas `F2:L2` down** to rows `3..11` for all 10 test cases.

### Platform Limitations & Workarounds
1. **Google Form Validation Blocks Invalid-Input Testing:** Google Forms rejects invalid entries at submission time, preventing direct Form submission of TC-07, TC-08, and TC-10. *Workaround:* Use the `TestRunner` sheet tab to test validation formulas directly on invalid rows.
2. **Formula Evaluation on Raw User Strings (`=` / `+` / `-`):** If a user types `-123` or `=1+1` directly into a Sheet cell without a leading apostrophe, Google Sheets evaluates it as a number or formula before `TO_TEXT` sees it. *Workaround:* Set input cells `A2:A11` to **Format -> Number -> Plain text** and apply Data Validation rules on `A:E`.
3. **Text-Formatted Numeric Strings:** Unlike the Python CLI (which parses string integers like `"40"`), Sheets `ISNUMBER("40")` returns `FALSE` if a number cell is formatted as Plain Text. *Workaround:* Keep `B:E` formatted as Automatic/Number.
4. **No Native `ARRAYFORMULA` + `TEXTJOIN` Per-Row Expansion:** `TEXTJOIN` aggregates ranges rather than spilling per row inside `ARRAYFORMULA`. *Workaround:* Drag formulas `F2:L2` down per row (or use `BYROW` with `LAMBDA`).

### Labeling of Mocked / Simulated / Unrun Parts
- **Not Yet Executed in Live Google Workspace:** The Google Forms and Google Sheets configuration above is a complete, ready-to-paste specification, **not** an executed live sheet run. All Low-Code test observations in Task #04 remain marked `[TODO: fill after running]` until executed in your Google account.

### Low-Code Evidence Placeholder
`[TODO: attach screenshot/demo evidence of low-code run]`

---

## 4. Task #04 — Common Test Suite (10 Identical Test Cases)

Code-based observations below were executed directly against patched `stockcheck.py` (commit `3f76ff6`) via `python3` in this workspace (`test_stockcheck.py` + CLI checks). All Low-Code cells remain `[TODO: fill after running]` until executed in Google Sheets.

| ID | Category | Input (`sku, stock, usage, lead, safety`) | Expected Result | Code-Based Observed | Low-Code Observed | Pass/Fail (Code) | Pass/Fail (Low-Code) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| TC-01 | Normal behavior | `" item-101 ", 80, 5, 4, 10` | `[OK] ITEM-101: reorder_point=30, days_of_cover=16.0, order_qty=0` | `ok=True \| [OK] ITEM-101: reorder_point=30, days_of_cover=16.0, order_qty=0` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-02 | Normal behavior | `"SKU-202", 25, 5, 4, 10` | `[REORDER_NOW] SKU-202: reorder_point=30, days_of_cover=5.0, order_qty=40` | `ok=True \| [REORDER_NOW] SKU-202: reorder_point=30, days_of_cover=5.0, order_qty=40` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-03 | Boundary value (`stock == reorder_point`) | `"SKU_02", 30, 5, 4, 10` | `[REORDER_NOW] SKU_02: reorder_point=30, days_of_cover=6.0, order_qty=35` | `ok=True \| [REORDER_NOW] SKU_02: reorder_point=30, days_of_cover=6.0, order_qty=35` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-04 | Boundary value (`stock == safety_stock`) | `"SKU_03", 10, 5, 4, 10` | `[CRITICAL_LOW] SKU_03: reorder_point=30, days_of_cover=2.0, order_qty=55` | `ok=True \| [CRITICAL_LOW] SKU_03: reorder_point=30, days_of_cover=2.0, order_qty=55` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-05 | Boundary value (`stock == 0`) | `"SKU_04", 0, 5, 4, 10` | `[OUT_OF_STOCK] SKU_04: reorder_point=30, days_of_cover=0.0, order_qty=65` | `ok=True \| [OUT_OF_STOCK] SKU_04: reorder_point=30, days_of_cover=0.0, order_qty=65` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-06 | Boundary value (20-char SKU, max lead/safety, half-up tie `13/4`) | `"A1B2C3D4E5F6G7H8I9J0", 13, 4, 365, 50000` | `[CRITICAL_LOW] A1B2C3D4E5F6G7H8I9J0: reorder_point=51460, days_of_cover=3.3, order_qty=51475` | `ok=True \| [CRITICAL_LOW] A1B2C3D4E5F6G7H8I9J0: reorder_point=51460, days_of_cover=3.3, order_qty=51475` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-07 | Invalid input (negative stock & zero usage) | `"SKU-07", -5, 0, 2, 5` | `INVALID_INPUT: current_stock must be between 0 and 100000; daily_usage must be between 1 and 10000` | `ok=False \| INVALID_INPUT: current_stock must be between 0 and 100000; daily_usage must be between 1 and 10000` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-08 | Invalid input (leading `-` SKU & float stock) | `"-123", 10.5, 2, 1, 0` | `INVALID_INPUT: sku must be 3-20 characters, start with a letter or digit, and use only letters, digits, '-' or '_'; current_stock must be a whole integer` | `ok=False \| INVALID_INPUT: sku must be 3-20 characters, start with a letter or digit, and use only letters, digits, '-' or '_'; current_stock must be a whole integer` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-09 | Repeated operations (idempotency & case normalization) | Run `"BOX-09", 40, 5, 3, 10` twice, then `"box-09", "40", "5", "3", "10"` | All 3 calls return identical `[OK] BOX-09: reorder_point=25, days_of_cover=8.0, order_qty=0` | `ok=True \| [OK] BOX-09: reorder_point=25, days_of_cover=8.0, order_qty=0` (all 3 equal in `test_tc09_repeated_idempotent_runs`) | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |
| TC-10 | Error feedback (all fields blank) | `"", "", "", "", ""` | `INVALID_INPUT: sku is required; current_stock is required; daily_usage is required; lead_time_days is required; safety_stock is required` | `ok=False \| INVALID_INPUT: sku is required; current_stock is required; daily_usage is required; lead_time_days is required; safety_stock is required` | `[TODO: fill after running]` | Pass (verified on Python 3.14.10) | `[TODO: fill after running]` |

---

## 5. Task #05 — Agentic Code Review (Read-Only Audit First)

### Read-Only Audit of Baseline Implementation (`stockcheck.py` at commit `e175a88`)

| ID | Category | Classification | Exact Code Location (Baseline `e175a88`) | Finding & Verification Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | Correctness / Validation | **Confirmed** | `stockcheck.py`, `_validate_int_field`, lines 60–61 (`elif isinstance(raw_value, int):`) | In Python, `bool` subclasses `int`, so `True`/`False` passed validation as `1`/`0`, breaking parity with Google Sheets (`ISNUMBER(TRUE) == FALSE`). **Verified:** `evaluate_reorder_status("SKU-1", True, True, False, False)` returned `ok=True, days_of_cover=1.0`. |
| **F-02** | Correctness / Parity | **Confirmed** | `stockcheck.py`, `compute_reorder_status`, line 130 (`round(validated.current_stock / validated.daily_usage, 1)`) | Python `round()` uses half-to-even rounding whereas Google Sheets `ROUND()` uses half-away-from-zero. **Verified:** `evaluate_reorder_status("SKU-1", 13, 4, 1, 0)` returned `days_of_cover=3.2` instead of `3.3`. |
| **F-03** | Security / Validation | **Confirmed** | `stockcheck.py`, `SKU_PATTERN` line 18 (`^[A-Za-z0-9_-]{3,20}$`) & `export_csv_row` lines 241–251 | `SKU_PATTERN` allowed a leading `-`, and `export_csv_row` wrote strings without neutralizing spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`). **Verified:** `evaluate_reorder_status("-123", 10, 2, 1, 0)` returned `ok=True, sku='-123'`. |
| **F-04** | Failure Handling | **Confirmed** | `stockcheck.py`, `main` lines 278–285 (`return 0` unconditionally, no `OSError` catch around `export_csv_row`) | CLI returned exit code `0` even when `result.ok` was `False`, and crashed with an unhandled traceback on unwritable `--export-csv` paths. **Verified:** `python3 stockcheck.py --sku "" ...` printed `INVALID_INPUT` and exited with `0`. |
| **F-05** | Maintainability / Concurrency | **Plausible/Unverified** | `stockcheck.py`, `export_csv_row`, lines 226–251 (`csv_path.exists()` then `open("a")`) | Concurrent CLI processes appending to the same new CSV file could race between `exists()` and `open("a")`, writing duplicate header rows or interleaved lines without `fcntl.flock`. Not observed in single-process test runs. |
| **F-06** | Security / Injection | **Unsupported** | Entire `stockcheck.py` | Candidate hypothesis of SQL injection via `--sku` is unsupported: the codebase imports no database driver and constructs zero SQL statements. |

### Concrete Patch Applied (`git diff e175a88..3f76ff6 -- stockcheck.py`)
Fixes `F-01`, `F-02`, `F-03`, and `F-04`:

```diff
--- a/stockcheck.py
+++ b/stockcheck.py
@@ -11,11 +11,13 @@ import json
 import re
 import sys
 from dataclasses import asdict, dataclass
+from decimal import Decimal, ROUND_HALF_UP
 from pathlib import Path
 from typing import Any
 
-# Baseline regex (audited in Task #05 for leading dash risk)
-SKU_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
+# Enforces alphanumeric start to prevent leading '-' ambiguity/formula triggers
+SKU_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$")
+CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
 
@@ -49,7 +51,7 @@ def _validate_int_field(
     if raw_value is None or raw_value == "":
         return None, f"{field_name} is required"
 
-    if isinstance(raw_value, float):
+    if isinstance(raw_value, (bool, float)):
         return None, f"{field_name} must be a whole integer"
 
@@ -85,7 +87,7 @@ def validate_inputs(
         normalized_sku = sku.strip().upper()
         if not SKU_PATTERN.fullmatch(normalized_sku):
             errors.append(
-                "sku must be 3-20 characters using letters, digits, '-' or '_'"
+                "sku must be 3-20 characters, start with a letter or digit, and use only letters, digits, '-' or '_'"
             )
 
@@ -127,7 +129,11 @@ def validate_inputs(
 def compute_reorder_status(validated: ValidatedStockInput) -> StockEvaluationResult:
     """Layer 2: Deterministic core business logic for reorder evaluation."""
     reorder_point = (validated.daily_usage * validated.lead_time_days) + validated.safety_stock
-    days_of_cover = round(validated.current_stock / validated.daily_usage, 1)
+    days_of_cover = float(
+        (Decimal(validated.current_stock) / Decimal(validated.daily_usage)).quantize(
+            Decimal("0.1"), rounding=ROUND_HALF_UP
+        )
+    )
 
@@ -221,8 +227,16 @@ def evaluate_reorder_status(
     return format_result(computed)
 
 
+def _sanitize_csv_cell(value: Any) -> str:
+    """Neutralize spreadsheet formula triggers in exported CSV cells."""
+    text = str(value)
+    if text.startswith(CSV_FORMULA_PREFIXES):
+        return f"'{text}"
+    return text
+
+
 def export_csv_row(result: StockEvaluationResult, csv_path: Path) -> None:
-    """Append an evaluation result to a CSV file."""
+    """Append an evaluation result to a CSV file safely."""
...
@@ -276,13 +298,17 @@ def main(argv: list[str] | None = None) -> int:
     if args.export_csv is not None:
-        export_csv_row(result, args.export_csv)
+        try:
+            export_csv_row(result, args.export_csv)
+        except OSError as exc:
+            print(f"ERROR: Unable to export CSV to {args.export_csv}: {exc}", file=sys.stderr)
+            return 2
 
     if args.json:
         print(json.dumps(asdict(result), indent=2))
     else:
         print(result.message)
-    return 0
+    return 0 if result.ok else 1
```

### Re-Verification After Patch
Command run: `python3 -m unittest -v test_stockcheck.py`
Observed output: `Ran 13 tests in 0.006s — OK` (includes `test_rejects_boolean_as_integer`, `test_tc06_boundary_max_limits_and_half_up_rounding`, `test_tc08_invalid_formula_like_sku_and_float`, `test_csv_formula_neutralization`, and `test_cli_exit_codes_and_csv_io_error`).

---

## 6. Task #06 — Security Assessment

### Concise Threat Model
- **Assets:** Integrity of reorder calculations, integrity of exported CSV reports, confidentiality of any business inventory counts (if non-sample data were later introduced), and availability of the local CLI / Google Sheet.
- **Trust Boundaries:**
  1. Untrusted user/form input -> Validation layer (`validate_inputs` / Sheet formulas).
  2. Application output -> External spreadsheet consumer (CSV opened in Excel/Sheets).
  3. Local filesystem boundary (`--export-csv` destination path).
  4. Cloud sharing boundary (Google Form/Sheet link permissions).
- **Attack Surfaces:** CLI flags (`--sku`, `--stock`, `--usage`, `--lead-time`, `--safety-stock`, `--export-csv`), Google Form fields, direct Sheet cell edits, and AI development tooling.
- **Likely Misuse Scenarios:**
  1. **CSV / Spreadsheet Formula Injection:** Entering values starting with `=`, `+`, `-`, `@` so downstream spreadsheet software executes formulas on open.
  2. **Over-Permissive Sheet Sharing:** Setting the Google Sheet to "Anyone with the link can edit", allowing unauthorized tampering with formulas or test rows.
  3. **Path Misuse on `--export-csv`:** Passing a path inside a non-existent or protected directory, or writing over an existing sensitive file if a user supplies a privileged target path.
  4. **Type Confusion / Boundary Exhaustion:** Supplying booleans, floats, or extreme integers (`10**100`) to trigger incorrect stock decisions or resource waste.

### Security Control Checks
- **Input/Output Handling:** Strict allowlist regex on `sku` (`^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$`), strict type/range bounds on integers (`bool` and `float` rejected), and deterministic error messages without stack traces.
- **Injection / XSS / Formula Injection Exposure:** No HTML rendering or SQL queries exist (XSS/SQLi not applicable in CLI). CSV formula injection is mitigated via `_sanitize_csv_cell` (`'` prefix on `=`, `+`, `-`, `@`, `\t`, `\r`). In Google Sheets, input column `A` should be formatted as Plain Text to avoid premature formula evaluation.
- **Permissions / Authz & Public Sharing / Data Exposure:** Code-based CLI runs strictly under local user permissions. Google Forms/Sheets must remain restricted to private owner access (disable "Anyone with the link can edit" and avoid publishing Form response summaries publicly).
- **Secrets / Credentials:** Zero API keys, tokens, passwords, or `.env` files exist in the repository.

### SAST, DAST, and SCA Applied to This Project
- **SAST (Static Application Security Testing):** Analyzes source code/AST without executing it to catch dangerous sinks (`eval`, `exec`, shell calls, hardcoded secrets). *Applied:* Ran a Python `ast` call scan across `stockcheck.py` checking for `eval`, `exec`, `compile`, `__import__`, `system`, and `popen`. Result: 1 match (`re.compile` at line 19 — benign regex compilation), 0 dangerous dynamic execution sinks. (`ruff`/`bandit` were checked and not installed in this environment.)
- **DAST (Dynamic Application Security Testing):** Exercises the running program with malformed, boundary, and adversarial inputs to observe runtime behavior. *Applied:* Executed `test_stockcheck.py` (13 tests) and direct CLI runs including negative/zero values, leading-dash SKUs (`-123`), floats, booleans, missing fields, and unwritable `--export-csv` paths; observed safe rejection and exit codes `1` and `2`.
- **SCA (Software Composition Analysis):** Audits third-party libraries/dependencies for known CVEs and license/supply-chain risk. *Applied:* Verified `stockcheck.py` imports exclusively Python 3.14 standard library modules (`argparse`, `csv`, `decimal`, `json`, `re`, `sys`, `dataclasses`, `pathlib`, `typing`), yielding zero third-party PyPI attack surface; the low-code version inherits Google Workspace's managed platform security.

### Agent / Tool Permissions & Prompt-Injection Assessment
- **AI-Assisted Development Workflow:** When an AI coding agent reads repository files or issue text and invokes shell/write tools, untrusted text (e.g., malicious comments in an imported CSV or PR) could attempt indirect prompt injection to run unauthorized commands or exfiltrate secrets. *Mitigation:* Least-privilege sandboxed execution (no network, workspace-scoped writes), read-only audit before patching, and human review of every diff before running or committing.
- **Optional LLM Sub-Feature:** Not used in `StockCheck Lite` runtime. If an LLM explanation helper were added later, untrusted SKU/notes text must never bypass deterministic validation, and the system must fall back to the deterministic `format_result` string whenever the LLM is unavailable, times out, or emits invalid output.

---

## 7. Task #07 — Compare the Approaches

### Measured Effort Log (Fill Actual Minutes)
| Phase | Code-Based (Python) Minutes | Low-Code (Google Sheets + Forms) Minutes |
| :--- | :--- | :--- |
| Setup | `[TODO: fill actual minutes]` | `[TODO: fill actual minutes]` |
| Implementation | `[TODO: fill actual minutes]` | `[TODO: fill actual minutes]` |
| Debugging | `[TODO: fill actual minutes]` | `[TODO: fill actual minutes]` |
| Testing | `[TODO: fill actual minutes]` | `[TODO: fill actual minutes]` |
| **Total** | `[TODO: fill actual minutes]` | `[TODO: fill actual minutes]` |

### Evidence-Based Comparison Matrix
| Criterion | Code-Based (`stockcheck.py` + `unittest`) | Low-Code (`Google Sheets + Forms`) |
| :--- | :--- | :--- |
| **Test Pass Counts** | `13 / 13` unit & regression tests passing (`10 / 10` common suite cases verified) | `0 / 10` verified so far (`[TODO: fill after running]`) |
| **Customization** | High: full control over types (`bool` vs `int`), rounding mode (`ROUND_HALF_UP`), CSV escaping, JSON output, exit codes | Moderate: constrained by spreadsheet cell types and lack of native per-row `ARRAYFORMULA` + `TEXTJOIN` |
| **Maintainability** | High: separated 3-layer functions, dataclasses, automated `unittest` regression guard | Moderate: long nested `TEXTJOIN`/`IF` formulas across columns are harder to diff and refactor |
| **Security Controls** | Explicit type/regex validation, CSV formula neutralization, non-zero exit codes, local file permissions | Relies on Google account ACLs and manual Plain Text formatting; direct sheet edits can overwrite formulas |
| **Portability / Versioning** | Excellent: single zero-dependency Python file tracked cleanly in Git (`e175a88` -> `3f76ff6`) | Limited: tied to Google Workspace account; version history is coarse and not PR-reviewable |
| **Cost** | $0 (Python standard library + Git) | $0 (free Google account; subject to account storage/rate limits) |

### Recommendation
For **StockCheck Lite**, **choose the Code-Based (Python) approach** for production or repeatable team use, backed by three measurable criteria: (1) **100% automated regression verification** (all 13 unit/CLI tests execute in `0.006s` with zero manual clicking), (2) **strict type and security enforcement** (`bool` rejection, `ROUND_HALF_UP` determinism, and automatic CSV formula neutralization cannot be bypassed by accidental cell formatting changes), and (3) **full Git portability** with zero dependency cost. Use the Google Sheets approach only as a lightweight, private non-technical intake front-end if staff require a browser grid without running CLI commands.

---

## 8. Task #08 — Final Engineering Decision & Reflection

### Summary of Defects, Fixes, Limitations, and Residual Risks
- **Confirmed Defects Found & Fixed:** (1) `bool` accepted as `int`, (2) `round()` half-to-even parity mismatch with spreadsheets, (3) leading `-` allowed in SKU regex plus unescaped CSV formula cells, and (4) unconditional `0` exit code and unhandled `OSError` on CSV export. All 4 were patched in commit `3f76ff6` and verified via 13 passing tests.
- **Remaining Limitations:** Concurrent multi-process writes to a brand-new `--export-csv` file remain unprotected by file locking (`F-05`, Plausible/Unverified); low-code Google Sheets tests and user workstation timings/screenshots are not yet executed.
- **Residual Security Risks:** If a user opens an older unpatched CSV, or misconfigures Google Sheet sharing permissions to public edit access, spreadsheet tampering or formula risks remain.

### Release Decision
**`Ready with conditions`**
- **Conditions before final submission/release:**
  1. Execute all 10 common test cases in Google Sheets (`TestRunner` tab) and populate `Low-Code Observed` and `Pass/Fail (Low-Code)` in Task #04.
  2. Run `python3 -m unittest -v test_stockcheck.py` on your own workstation and attach the required screenshots (`Baseline`, `Code-Based`, `Low-Code`).
  3. Record actual measured minutes in Task #07.

### Reflection (150–200 Words)
AI assistance accelerated initial scaffolding by quickly generating the layered Python structure, dataclasses, argument parser, and test boilerplate for StockCheck Lite. It also helped translate the identical validation and status rules into standard Google Sheets formulas without relying on paid add-ons or custom scripts.

However, reviewing the baseline output revealed several subtle defects that naive code generation missed or introduced. First, Python accepted boolean values as integers because bool subclasses int, silently converting True and False into stock quantities. Second, built-in round() used half-to-even rounding rather than half-up rounding, causing a cross-platform mismatch with Google Sheets on inputs such as 13 divided by 4. Third, the baseline SKU pattern permitted a leading hyphen and exported unescaped CSV fields, creating spreadsheet formula-injection risk, while the CLI returned exit code zero even on invalid input.

These findings confirm why human verification is essential: generated code that passes happy-path checks can still violate cross-platform parity, security boundaries, and failure-handling contracts. Independent read-only auditing, boundary testing, and manual re-verification remain non-negotiable before release.

**Exact word count:** 169 words

### Top Priority Improvement for Next Iteration
Add cross-platform file locking (or atomic temporary-file staging / JSONL append) in `export_csv_row` paired with a `--batch-csv` validation mode so concurrent runs cannot duplicate CSV headers or interleave rows.

---

## 9. Submission Readiness Check
- [x] Zero personal identifiers (no name, student ID, or group) included anywhere in files or text.
- [x] Zero API keys, passwords, tokens, or real user/student PII included (fictional sample data only).
- [x] Task #01 summary verified at **178 words** (strictly within 150–250 words).
- [x] Task #08 reflection verified at **169 words** (strictly within 150–200 words).
- [x] All unrun low-code tests, screenshots, and measured timings explicitly marked with `[TODO: ...]`.
- [x] All code-based test results (`13 / 13` unit tests, `10 / 10` common suite checks, AST scan) reflect actual observed executions after final edits.
