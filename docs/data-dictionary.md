# Apna Mistri seed-data dictionary

All seed CSV files are UTF-8 (a UTF-8 BOM is accepted). Keep the established
filenames and column names; do not add pricing categories outside the seven
supported service IDs.

## `job_categories.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `category_id` | text | Yes | Stable category key: `electrician`, `plumber`, `ac_technician`, `motor_mechanic`, `carpenter`, `painter`, or `general_technician` |
| `category_name` | text | Yes | Non-empty display name |
| `is_active` | integer 0/1 | Yes | Whether the category can be selected |

Category IDs must be unique and exactly match the supported seven-category
set. Category names must be non-empty.

## `lahore_areas.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `area_id` | text | Yes | Unique stable area key |
| `area_name` | text | Yes | Unique non-empty display name |
| `latitude` | decimal | Yes | Latitude from -90 to 90 |
| `longitude` | decimal | Yes | Longitude from -180 to 180 |
| `neighbor_area_ids` | text | Yes | Pipe-separated IDs of reviewed adjacent areas; empty means no declared neighbors |
| `is_active` | integer 0/1 | Yes | Whether the area is active |

Neighbor references must exist, cannot repeat, and cannot point to the same
area. Adjacency is an operational relationship that must be reviewed; it must
not be inferred from geographic distance alone.

## `survey_rates.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `survey_id` | integer/text | No | Optional sheet-side reference; the seeder ignores this extra column |
| `category_id` | text/FK | Yes | One of the seven supported category IDs |
| `area_id` | text/FK | No | Existing area ID, or empty for a Lahore-wide observation |
| `service_description` | text | Yes | Non-empty description of the quoted service |
| `quoted_price_pkr` | numeric | Yes | Positive quoted price in PKR |
| `survey_date` | ISO date | Yes | `YYYY-MM-DD` |
| `source_type` | text | Yes | `survey` or `synthetic_dev` |
| `notes` | text | No | Provenance or review notes |

The database schema may provide a default `source_type=survey`, but prepared
CSV rows should explicitly identify their source. `synthetic_dev` rows are
synthetic development examples, never real market survey results. Keep their
provenance explicit in notes and reports. The seeder replaces existing
`synthetic_dev` records before inserting the current CSV's rows of that type.

## Price-model training

The pricing feature vector contains seven category indicators plus latitude
and longitude. Training requires at least 35 usable positive-price observations
and coverage of all seven categories. Synthetic rows can support development
and pipeline testing but must not be represented as collected market evidence.


## `lahore_areas_sources.csv`

This optional provenance file audits the coordinates in `lahore_areas.csv`.
When present, it must contain exactly these columns:

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `area_id` | text/FK | Yes | Area ID; source coverage must match all area IDs exactly |
| `area_name` | text | Yes | Matching area display name |
| `latitude` | decimal | Yes | Source-recorded latitude; must match the seed area within 0.002 degrees |
| `longitude` | decimal | Yes | Source-recorded longitude; must match the seed area within 0.002 degrees |
| `source_name` | text | Yes | Geodata source label |
| `source_url` | URL | Yes | Non-empty HTTP or HTTPS source link |
| `source_type` | text | Yes | Non-empty provenance type, e.g. `authoritative_geodata` |
| `verification_status` | enum | Yes | `verified_centroid` or `representative_point` |
| `notes` | text | Yes | Coordinate interpretation and verification note |

The supplied Lahore area coordinate references use Mapcarta, which presents
OpenStreetMap, GeoNames and Wikidata geodata. These are geodata sources, not
Government of Pakistan official boundary datasets. Mall Road and Raiwind Road
are roads and therefore use `representative_point`, not `verified_centroid`.
Area neighbor lists are operational adjacency used for search expansion; they
are not official administrative boundaries.

## Data-authenticity gate

Unverified coordinates or prices must not be presented as verified. Run the
seed validator and retain the area-source audit before making final coordinate
claims. Real pricing claims and model-performance claims based on market data
require `source_type=survey` observations collected from actual quotes with
provenance notes. `synthetic_dev` rows are development examples only and must
never be represented as real market survey results.
