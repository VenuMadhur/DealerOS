# DealerOS – Architecture & Technical Decisions

This document details the core technical and business-rule decisions implemented in the DealerOS Disagreement Reconciliation Platform. These decisions ensure financial precision, multi-tenant security, clean data normalization, and explainability for technical evaluation.

---

### 1. Why `total_value` is Used for Financial Comparison
- **Decision**: In System A records, `total_value` is used as the authoritative comparison benchmark against System B entries, rather than `base_value`.
- **Rationale**: In real-world dealership operations, `base_value` represents the initial quote or pre-tax amount, whereas `adjustment` represents taxes, discounts, or service fees. The `total_value` (`base_value + adjustment`) represents the final settled financial transaction. System B records the final settled ledger amount. Comparing against `total_value` ensures the financial reconciliation checks the actual final monetary impact.

---

### 2. Why `Decimal` is Used Instead of `float`
- **Decision**: All monetary storage and computations use Python's `Decimal` class (`decimal.Decimal`) and Django's `DecimalField(max_digits=12, decimal_places=2)`. Floating-point types (`float`, `FloatField`) are strictly prohibited.
- **Rationale**: Standard IEEE 754 floating-point arithmetic introduces binary rounding errors (e.g., `0.1 + 0.2 = 0.30000000000000004`). In financial accounting and reconciliation systems, binary rounding errors can trigger false discrepancies, fail exact sum comparisons, and violate audit compliance. `Decimal` guarantees exact base-10 precision.

---

### 3. How Transaction References are Normalized
- **Decision**: Raw reference values are cleaned using `clean_reference()` in `reconcile/cleaning.py` to standardize variations like `rec1034`, ` REC - 1070 `, and `1112` into canonical `REC-XXXX` strings.
- **Rationale**: System B receives transaction references entered by different human operators and automated third-party systems. Inconsistencies include lowercasing, erratic spacing around hyphens, and missing `REC-` prefixes.
  - Both `record_ref_raw` (original input) and `record_ref` (normalized canonical format) are preserved in the database to maintain a full audit trail.
  - System A records are compared against System B entries via the normalized `record_ref`.

---

### 4. Why Blank Values are Stored as `null` / `None`
- **Decision**: Blank, empty string (`""`), and whitespace-only monetary values in CSV records are stored as `None` (database `NULL`), never coerced to `Decimal("0.00")`.
- **Rationale**: In financial audits, a blank value represents *missing or unrecorded data*, whereas `0.00` is a specific monetary amount indicating a free service, full waiver, or zero transaction.
  - Converting blank to `0.00` would corrupt audit records and falsely mark missing entries as zero-dollar transactions.
  - When rendered in the user interface, missing monetary values display as `"N/A"`, while legitimate zero balances display as `"₹0.00"`.

---

### 5. How Legitimate Split Entries are Handled
- **Decision**: When multiple System B entries reference a single System A record (e.g., `REC-1055`), their amounts are summed. If the sum exactly equals System A's `total_value`, and all individual entries have matching dates and locations, the record is recognized as a valid split transaction and excluded from `DUPLICATE_IN_B`.
- **Rationale**: Businesses frequently split a single transaction across multiple payment methods (e.g., card + cash, or multiple milestone installments).
  - For `REC-1055`: System A has a total of `179,877.32`. System B has two entries: `ENT/2026/4055` (`71,950.93`) and `ENT/2026/4903` (`107,926.39`). The sum is exactly `179,877.32`.
  - Conversely, `REC-1042` has two entries of `112,837.06` each (sum `225,674.12` $\neq$ `112,837.06`), which is correctly flagged as `DUPLICATE_IN_B`.
  - Missing amounts in split entries are never treated as zero; only complete and valid sums equal to A's total qualify as legitimate splits.

---

### 6. How `VOIDED` Records are Treated
- **Decision**: If a System A record has state `VOIDED` and active System B entries exist referencing it (e.g., `REC-1019`), it is flagged under the dedicated reason `VOIDED_RECORD`.
- **Rationale**: When an invoice or record is voided in the primary system (System A), no active charges or entries should remain in the secondary ledger (System B). Active B entries referencing voided records represent erroneous billing or uncancelled ledger entries requiring immediate audit investigation.

---

### 7. Whether Date and Location Differences Count
- **Decision**: Yes. Dates and dealership locations are verified independently for every transaction entry, including individual entries that form part of valid split transactions.
- **Rationale**: Even if monetary amounts match perfectly, discrepancies in recording dates (`DATE_MISMATCH`, e.g., `REC-1009`) or location allocations (`LOCATION_MISMATCH`, e.g., `REC-1077`) affect accounting period closing, tax jurisdiction reporting, and dealership location performance metrics.

---

### 8. How Cross-Organization Location Mismatches are Handled
- **Decision**: Cross-tenant records (specifically `REC-1077`, where System A is owned by `ORG-A` at `LOC-102` and System B is entered under `ORG-B` at `LOC-201`) are visible to both organizations as a `LOCATION_MISMATCH`. However, each organization only sees its own location ID; the opposing organization's location ID is masked as `[EXTERNAL_LOCATION]`.
- **Rationale**:
  - `ORG-A` needs to know that its transaction was misdirected or recorded externally, but must not learn the internal location structure of `ORG-B`.
  - `ORG-B` needs to know that it recorded an entry belonging to an external organization, but must not learn the internal location structure of `ORG-A`.
  - Strict backend query scoping and response serialization enforce that opposing location IDs never appear in any response field.

---

### 9. Why SQLite is Used
- **Decision**: SQLite (`db.sqlite3`) is used as the relational database engine.
- **Rationale**:
  - **Zero Configuration**: Allows any evaluator or recruiter to clone and run the project immediately with `python manage.py migrate` without needing to install, configure, or start background database services (e.g., PostgreSQL, MySQL).
  - **Full ACID Compliance**: Supports atomic transactions (`transaction.atomic()`) for safe rollback during CSV import.
  - **Portability**: Perfect for a self-contained assessment project and fast automated test runs (~2.3 seconds for 45 tests).
  - **Clean Migration Path**: Django's ORM abstraction ensures the application can switch to PostgreSQL in production simply by updating `DATABASES` settings without altering business logic.
