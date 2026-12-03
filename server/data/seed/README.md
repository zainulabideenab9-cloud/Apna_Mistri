# Apna Mistri seed directory

This directory contains the project's canonical CSV seed inputs:

- `job_categories.csv` — the seven fixed service categories.
- `lahore_areas.csv` — Lahore service areas and reviewed pipe-separated neighbor IDs.
- `survey_rates.csv` — optional service-price observations; it is not required
  for basic category/area seeding.

Keep the filenames and established column headers unchanged. Export Google
Sheets as UTF-8 CSV and save the area and survey exports as
`lahore_areas.csv` and `survey_rates.csv` in this directory. Neighbor IDs use
the pipe character (`|`) as the separator.

From the repository root, validate before seeding:

```bash
python tools/validate_seed_data.py --seed-dir server/data/seed
```

Then use the existing database setup and seed functions from the server
environment:

```bash
python -c "from app.database.connection import initialize_schema; from app.database.seed_db import seed_database; initialize_schema(); seed_database()"
```

When `survey_rates.csv` is present, `seed_database` removes prior rows whose
`source_type` is `synthetic_dev` before inserting the current CSV rows. This
makes development-data reseeding idempotent. Do not label synthetic development
rows as real market survey results.
