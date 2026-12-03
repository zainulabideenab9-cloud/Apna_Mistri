# Apna Mistri Google Sheets data-preparation workflow

1. Create two Google Sheets workbooks by importing `lahore_areas_template.csv`
   and `survey_rates_template.csv` from this folder.
2. Review spelling, duplicate IDs/names, coordinates, and neighbor relationships.
   Do not infer adjacency from distance alone: neighbor IDs represent reviewed
   service-area relationships and must be confirmed by the project team.
3. Keep the exact template column names. `neighbor_area_ids` is pipe-separated
   (`area_a|area_b`), not comma-separated.
4. Export each reviewed workbook as a UTF-8 CSV file.
5. Save the exports with these exact names:
   - `server/data/seed/lahore_areas.csv`
   - `server/data/seed/survey_rates.csv`
   Keep the existing `server/data/seed/job_categories.csv` unchanged unless
   category data has been formally reviewed.
6. Run the CSV validator from the repository root:
   `python tools/validate_seed_data.py`
7. If validation succeeds, initialize and seed the database using the project's
   existing `initialize_schema` and `seed_database` functions.
8. Once sufficient reviewed survey data exists, retrain the price model using
   the existing model-training workflow.

## Synthetic-data provenance

Rows marked `source_type=synthetic_dev` are development examples only. They
must never be described, reported, or interpreted as real market survey results.
Replace or clearly segregate these rows when reviewed field-survey data becomes
available. The seed routine replaces existing `synthetic_dev` rows on reseeding;
it does not make synthetic examples into verified market observations.
