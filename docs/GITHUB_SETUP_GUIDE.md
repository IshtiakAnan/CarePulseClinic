# GitHub Push, Pull Requests & CI Setup Guide

This repository already contains a complete, verified local Git history with:
- Conventional commits (`docs:`, `test(tdd):`, `feat:`, `fix:`)
- Merged feature branches (`feat/domain-and-patterns`, `feat/registry-and-sqlite`, `fix/slot-overlap-guard`, `feat/appointment-scheduling`, `feat/consultation-billing`, `feat/notifications-analytics-api`, `test/selenium-openapi-ci`, `docs/report-and-reflection`)
- A genuine resolved merge conflict (`1485af6` in `app/services/appointment_service.py`)
- GitHub Actions CI workflow (`.github/workflows/ci.yml`)
- **Two ready-to-open Pull Request branches** created off `main`:
  1. `feat/invoice-csv-export-draft` — **PR #1 (Review: Changes Requested / Rejected)**
  2. `feat/invoice-csv-export` — **PR #2 (Review: Approved & Merged, CI Green)**

---

## Step 1: Create an Empty GitHub Repository
1. Go to GitHub (`https://github.com/new`).
2. Create a repository named **`CarePulseClinic`** (leave README/.gitignore unchecked so it is empty).

## Step 2: Push `main` and Feature Branches
Run inside `/home/anan/Projects/CarePulseClinic`:
```bash
git remote add origin https://github.com/IshtiakAnan/CarePulseClinic.git
git push -u origin --all
```
> Wait ~60 seconds and open the **Actions** tab on GitHub to confirm **CarePulse CI** turns green on `main`!

## Step 3: Create & Review Pull Request #1 (Rejected / Revised)
1. On GitHub, open a Pull Request from **`feat/invoice-csv-export-draft` -> `main`**.
2. Title: `feat: initial draft of invoice CSV export endpoint`
3. In the PR review / comments, record a real code review rejection/revision note (e.g., *"Changes Requested / Rejected: Missing CSV formula-injection escaping for patient names starting with =/+/-/@ and missing unit tests for sanitization."*), and close or leave it marked as rejected/revised!

## Step 4: Create, Review & Merge Pull Request #2 (Accepted + CI Green)
1. Open a Pull Request from **`feat/invoice-csv-export` -> `main`**.
2. Title: `feat: add formula-safe invoice CSV export endpoint with TDD unit tests`
3. Wait for the **CarePulse CI** status check (`lint-and-unit-integration` + `selenium-e2e`) to pass green.
4. Approve and **Merge Pull Request** into `main`!

## Step 5: Capture GitHub Screenshots (Optional Polish)
Take screenshots of:
- Repository Commit History & Branches (`Insights -> Network` or branch list)
- PR #1 (Rejected/Changes Requested) & PR #2 (Accepted/Merged)
- Green GitHub Actions CI run
Save them or present them directly during tomorrow's 5-minute demo & viva!
