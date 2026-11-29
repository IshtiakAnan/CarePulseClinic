# Pull Request Review & Merge Conflict Notes

## 1. Real Merge Conflict & Resolution (`1485af6`)
- **Conflicting Branches:** `fix/slot-overlap-guard` (`3deeafb`) vs `feat/appointment-scheduling` (`89c0334`)
- **Target File:** `app/services/appointment_service.py` inside `validate_slot_rules()`
- **Root Cause:** Both branches edited the exact same rule hook concurrently—one adding clinic operating-hours bounds (`09:00–20:00`) and daily capacity checking, and the other adding active-slot collision detection (`find_active_slot`).
- **Resolution Strategy:** Combined both validations sequentially inside `validate_slot_rules()` rather than overwriting with `--ours` or `--theirs`, re-ran unit tests (24/24 passed), and committed `1485af6`. Full terminal log is preserved in `docs/evidence/merge_conflict_log.txt`.

## 2. Pull Request Review Scenarios (Ready for GitHub)
1. **PR #1 (`feat/invoice-csv-export-draft` -> `main`) — Rejected / Changes Requested:**
   - Adds a basic invoice CSV export helper without formula-injection sanitization (`=`, `+`, `-`, `@` prefixes) and without TDD unit tests or OpenAPI response metadata.
   - Review action: **Request Changes / Close as Rejected**.
2. **PR #2 (`feat/invoice-csv-export` -> `main`) — Approved & Merged:**
   - Implements formula-safe CSV serialization (`_sanitize_csv_cell`), sets `Content-Disposition` attachment headers, documents `text/csv` OpenAPI response, and adds unit + integration tests.
   - Review action: **Approve & Merge** after GitHub Actions CI passes green.
