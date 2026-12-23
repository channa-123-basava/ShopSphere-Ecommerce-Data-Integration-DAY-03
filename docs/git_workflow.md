# GitHub workflow (five people, one shared build)

## First setup — team lead
```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ShopSphere-Ecommerce-Data-Integration
git checkout -b day03/member1-profiling   # use your own assigned branch
```

The team lead should create the repository, upload the starter pack once, and add all five members as collaborators. Everyone else clones the same repository; do not upload separate dataset copies.

## Branch names
```text
main
day03/member1-profiling
day03/member2-integration
day03/member3-cleaning
day03/member4-database
day03/member5-bi-reconciliation
```

## Daily workflow for each member
```bash
git checkout main
git pull origin main
git checkout -b day03/memberN-<work>   # create once; afterwards use existing branch
# edit only your assigned folders
git add <your-owned-files>
git commit -m "feat(scope): describe the change"
git push -u origin day03/memberN-<work>
```

Open a Pull Request to `main`. Before requesting review, pull/rebase the latest `main` into your branch using the team's chosen safe workflow. Never force-push shared branches.

## Commit examples
```text
feat(profiling): add six-source profiling report
feat(integration): map website and mobile orders
feat(cleaning): standardise dates and payment statuses
feat(database): add schema and idempotent loaders
feat(reconciliation): detect orphan payments and amount mismatches
feat(dashboard): add monthly revenue and source filters
docs: add member contribution evidence
```

## Conflict prevention
- M1 edits `src/profiling/` and `reports/profiling/` only.
- M2 edits `src/integration/`, `docs/data_mapping.md`, and `data/processed/unified_orders.csv` only.
- M3 edits `src/cleaning/`, `data/processed/` (except M2's unified file), `data/quarantine/`, and `reports/data_quality/` only.
- M4 edits `sql/schema_contract.sql`, `sql/load/`, `sql/analytics/core_kpis.sql`, `src/database/`, and `docs/database_design.md` only.
- M5 edits `sql/analytics/product_payment_delivery.sql`, `sql/reconciliation/`, `src/analytics/`, `src/reconciliation/`, `dashboard/`, and business/reconciliation reports only.
- Only the team lead changes shared contracts, raw/reference datasets, README, dependencies or docker configuration, and only after team agreement.
