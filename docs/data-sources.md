# Apna Mistri Lahore data sources and provenance

## Area coordinates

The Lahore representative area coordinates are recorded in
`server/data/seed/lahore_areas.csv`. Their source metadata is in
`server/data/seed/lahore_areas_sources.csv`, including the Mapcarta links and
coordinate verification notes. The listed Mapcarta entries present
OpenStreetMap, GeoNames and Wikidata geodata. These are authoritative geodata
references for representative area locations, but they are **not** Government
of Pakistan official boundary data.

Area names such as Gulberg, Model Town and Garden Town are represented by
centroid-style reference points. Mall Road and Raiwind Road are roads, so their
coordinates are `representative_point` values, not verified area centroids.
The source audit distinguishes these cases.

## Operational adjacency

`neighbor_area_ids` remains the operational adjacency list used by service-area
search expansion. Values are pipe-separated area IDs. These links are
operational search relationships, not official administrative boundaries.
They must be reviewed as service coverage decisions and must not be inferred
from coordinate distance alone.

## Survey-price authenticity

A `survey_rates.csv` row with `source_type=survey` must come from a real,
collected service quote and include provenance notes sufficient to understand
where the observation came from. Do not make market-price or real-world model
training claims from unverified values.

Rows marked `source_type=synthetic_dev` are development examples only. They
may be used to test data pipelines, but must never be described as real market
survey results or as verified pricing evidence.

## Updating and validating sources

1. Update the coordinate values in `lahore_areas.csv` only when supported by a
   traceable source.
2. Update the matching row in `lahore_areas_sources.csv` with the same area ID,
   name and coordinates, a source URL, source type, verification status and
   explanatory notes.
3. Keep both CSV headers unchanged. The source audit must cover every area ID
   exactly and its coordinates must match `lahore_areas.csv` within 0.002
   degrees.
4. Run `python tools/validate_seed_data.py --seed-dir server/data/seed`.
5. Resolve validation errors before seeding or making final data claims. If
   the source audit file is absent, validation warns that area coordinates are
   not source-audited; absence alone does not fail validation.

The source audit is provenance metadata only. The existing database seeder
ignores `lahore_areas_sources.csv`, so this file does not alter database
seeding behavior.
