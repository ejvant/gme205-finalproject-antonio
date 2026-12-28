# GmE 205: Final Project
**From Trap Counts to Scouting Priorities: An Object-Oriented Geospatial Framework for Fall Armyworm Monitoring in Corn Fields**

## Overview
*The fall armyworm (FAW), Spodoptera frugiperda, is a destructive and invasive pest threatening food security in the Philippines by causing significant yield losses in corn and other crops. The feeding activity of the late larval instars can be observed as large irregular shaped holes and window panes on corn leaves. Young corn is the most vulnerable, where seedlings at 4-15 days after planting (DAP) can be consumed immediately, and whorl feeding up to about 30 DAP can destroy the growing point. The use of pheromones is ideal for insect monitoring strategies due to its functional specificity and minimal impact in the environment. Pheromone traps are widely used to monitor male moth activity, but trap counts are usually kept in notebooks or spreadsheets, unlinked to field locations or crop age.*

*This project develops an object-oriented Python application that ranks corn fields for fall armyworm scouting. It combines pheromone trap catches, distance to high-catch traps in neighboring fields, and crop age from days after planting, using transparent rules and file-based GIS data. The result is a ranked scouting table and an interactive map.*

## Research Question and Approach
How can trap catch rate, trap-field distance and crop age be combined in an object-oriented Python application to rank corn fields for fall armyworm scouting?

**Decision rule:** high catch + nearby + young corn = scout first.

| Status | Meaning |
|---|---|
| **Scout** | The field's own baited traps average at or above the catch threshold |
| **Watch** | A high-catch baited trap from another field is within the buffer distance |
| **No coverage** | The field has no baited trap with counts |
| **OK** | The field has counts, all rules pass |

Fields are ranked by status, then by stage risk from days after planting, then by catch rate.

- **Users:** researchers, agricultural technicians, and extension workers who monitor fall armyworm.
- **Output:** a ranked scouting table (CSV) and an interactive map (HTML).

## Objectives

**Main objective:** To develop an object-oriented geospatial system that prioritizes scouting corn fields for fall armyworm using pheromone trap catches, proximity to high-catch traps, and crop age.

**Specific objectives:**

1.	To compute daily catch rates of baited traps and fields from trap counts;
2.	To measure the distance between high-catch traps and other fields; 
3.	To classify crop stage from days after planting (DAP); and, 
4.	To produce a ranked scouting table and map.

## Requirements

**Software**

- Python 3.11 or later (tested on Python 3.14, Windows)
- Python packages in `requirements.txt`: GeoPandas, Shapely, pandas, pyogrio, pyproj, Folium, pytest
- QGIS (optional, to prepare or view the layers)

**Input data** (in `data/`)

| File | Contents |
|---|---|
| `fields_utm.gpkg` | Field polygons: `field_id`, `plant_date`, `area_ha`, `simulated` |
| `traps_utm.gpkg` | Trap points: `trap_id`, `lure`, `field_id`, `trap_type`, `simulated` |
| `counts.csv` | Real trap counts: `trap_id, date, moth_count` |
| `counts_simulated.csv` | Simulated trap counts (same columns) |
| `lure_changes.csv` | Real lure installations: `trap_id, date, lure` |
| `lure_changes_simulated.csv` | Simulated lure installations (same columns) |

**Spatial reference:** layers can be in any defined CRS; the program converts them to EPSG:32651 (WGS 84 / UTM zone 51N, meters).

**Real and simulated data:** Field A and traps Q1–Q4 are real (counts from November 03-23, 2026). Fields B–E and traps Q5–Q7 are simulated, kept in separate files, and flagged in every output.

## Major features

- Reads field polygons and trap points from GeoPackage, and trap counts and lure changes from CSV
- Reprojects any defined CRS to EPSG:32651 for distance work in meters
- Computes catch per day, trap and field catch rates (control traps excluded)
- Checks three scouting rules per field: high catch, nearby high-catch trap, trap coverage
- Classifies crop stage from days after planting (DAP)
- Ranks fields and writes a dated CSV table and an interactive map
- Stops with a clear `DATA ERROR` on invalid data

## Folder structure and module responsibilities

```
gme205-finalproject-antonio/
├── src/
│   ├── spatial.py        domain classes (fields, traps, counts, lure changes)
│   ├── rules.py          scouting rules and stage policy
│   ├── assessment.py     field status and ranking
│   ├── run_project.py    main program: settings, data loading, outputs
│   ├── map_output.py     result map
│   └── inspect_data.py   lists the contents and CRS of the input files
├── tests/
│   ├── test_spatial.py
│   ├── test_rules.py
│   └── test_assessment.py
├── data/
│   ├── fields_utm.gpkg
│   ├── traps_utm.gpkg
│   ├── traps_prs92.gpkg          (copy in EPSG:3123, used only for the CRS test)
│   ├── counts.csv
│   ├── counts_simulated.csv
│   ├── lure_changes.csv
│   └── lure_changes_simulated.csv
├── outputs/
│   ├── scouting_table_2026-11-23.csv
│   └── map_2026-11-23.html
├── evidence/
│   ├── TEST_MATRIX.md                 (test cases and results)
│   └── 01_ ... 12_ screenshots
├── docs/
│   ├── uml_class_diagram.png
│   ├── workflow_diagram.png
│   └── architecture_diagram.png
├── requirements.txt
├── .gitignore
└── README.md
```

| Module | Main classes or functions | Responsibility |
|---|---|---|
| `spatial.py` | `SpatialObject`, `Field`, `Trap`, `Inspection`, `LureChange` | Stores the facts and computes values from them: area, days after planting, catch per day, catch rates, lure age, distance |
| `rules.py` | `ScoutingRule` (abstract), `HighCatchRule`, `NeighborBufferRule`, `TrapCoverageRule`, `RuleResult`, `StagePolicy` | Applies the scouting rules and labels the crop stage |
| `assessment.py` | `FieldAssessment`, `ScoutingPlan` | Combines rule results into one status per field and ranks the fields |
| `run_project.py` | `load_fields`, `load_traps`, `load_counts`, `main` | Reads the data, runs the plan, prints the results, and writes the table and map |
| `map_output.py` | `make_map` | Draws the map with status colors, traps, buffers, legend, and scale bar |

## Limitations

- Only Field A and traps Q1–Q4 are real; Fields B–E and traps Q5–Q7 are simulated.
- The threshold (2.0 moths/trap/day) and buffer (30 m) are provisional, not validated.
- Trap positions come from phone GPS (a few meters of error).

## Data Acquisition

Field boundaries were digitized in QGIS from satellite imagery, while trap locations were recorded with phone GPS. Additionally, trap counts and lure changes come from the author's lure evaluation trial (November 2026). To use new data, replace the files in `data/` with the same column names.

## Installation and Environment Setup

1. Open Visual Studio Code and select **File → Open Folder → `gme205-finalproject-antonio`**.
2. Under the **Terminal** tab, select **New Terminal**.
3. In the terminal, create and activate a virtual environment:

   `py -m venv .venv`

   `.\.venv\Scripts\activate`

4. When successful, the terminal prompt shows `(.venv)`.
5. Install the required packages:

   `python -m pip install -r requirements.txt`

6. Check the installation:

   `python -m pytest -q`

   Expected result: `49 passed`.

**Database:** not required. All data are read from files in `data/`.

## Configuration

All settings are at the top of `src/run_project.py`, in the **Settings** block. Edit the values there, save the file, and run the program again.

| Setting | Default | Meaning |
|---|---|---|
| `FIELDS_PATH`, `FIELDS_LAYER` | `data/fields_utm.gpkg` | Field polygon layer |
| `TRAPS_PATH`, `TRAPS_LAYER` | `data/traps_utm.gpkg` | Trap point layer |
| `COUNTS_PATHS` | `counts.csv`, `counts_simulated.csv` | Trap count files |
| `LURES_PATHS` | `lure_changes.csv`, `lure_changes_simulated.csv` | Lure change files |
| `CRS` | `EPSG:32651` | CRS used for all computations (meters) |
| `CHECK_DATE` | `None` | Date to assess; `None` uses the latest count date |
| `THRESHOLD` | `2.0` | Catch threshold, moths per trap per day (provisional) |
| `BUFFER_M` | `30` | Buffer distance in meters (provisional) |
| `STAGE_WINDOWS` | 7–14 Critical, 15–30 High, 31+ Moderate | Crop stage windows in days after planting (DA Bicol FAW protocol) |
| `OUTPUT_DIR` | `outputs` | Folder for the table and map |

**Common changes**

- **New counts:** add rows to `data/counts.csv` (for example `Q1,2026-11-27,12`); no setting needs to change.
- **A past date:** set `CHECK_DATE = date(YYYY, M, D)`, for example `CHECK_DATE = date(2026, 11, 16)` for 16 November 2026.
- **Real data only:** remove the simulated files from `COUNTS_PATHS` and `LURES_PATHS`.

## How to Run

```
python src/run_project.py
```

With the sample data in `data/`, the program prints:

| Priority | Field | Status | DAP | Stage | Catch rate |
|---|---|---|---|---|---|
| 1 | C | Scout | 13 | Critical | 2.58 |
| 2 | A | Scout | 28 | High | 2.73 |
| 3 | D | Watch | 23 | High | 0.52 |
| 4 | B | Watch | 15 | High | no data |
| 5 | E | No coverage | 43 | Moderate | no data |

and writes `outputs/scouting_table_2026-11-23.csv` and `outputs/map_2026-11-23.html`.

Open `outputs/map_<date>.html` in a web browser. An internet connection is needed to load the satellite basemap.

## Tests and Checks

**Unit tests**

Run the automated tests from the project folder:

```
python -m pytest -v
```

Expected result: `49 passed` (18 in `test_spatial.py`, 20 in `test_rules.py`, 11 in `test_assessment.py`).

**Application Tests**

See the [test matrix](evidence/TEST_MATRIX.md) for the application tests, their results and screenshots.

## Technology stack
Python, GeoPandas, Shapely, pyproj, pandas, Folium, pytest; GeoPackage and CSV files (no database)

## Author
Enoch Joshua V. Antonio  
MS Geomatics Engineering

## References

*Antonio, E. J. V., Burgonio, G. A. S., Candano, R. N., & Manuben, J. J. P. (2025). Field evaluation of commercial sex pheromone lures and home-made traps for monitoring of male fall armyworm in Los Baños, Laguna, the Philippines. Philippine Journal of Science, 154(1), 149–158.*

*Cruz, I., Figueiredo, M. L. C. de, Silva, R. B. da, Silva, I. F. da, Paula, C. de S., & Foster, J. E. (2012). Using sex pheromone traps in the decision-making process for pesticide application against fall armyworm (Spodoptera frugiperda [Smith] [Lepidoptera: Noctuidae]) larvae in maize. International Journal of Pest Management, 58(1), 83–90.*

*Department of Agriculture Regional Field Office 5 (DA Bicol). (2020). Fall armyworm surveillance and management protocol.*

*FAO and CABI. 2019. Community-Based Fall Armyworm (Spodoptera frugiperda)  Monitoring, Early warning and Management, Training of Trainers Manual, First Edition. 112 pp. Licence: CC BY-NC-SA 3.0 IGO.*

*Food and Agriculture Organization of the United Nations. (n.d.). FAMEWS mobile app. Global Action for Fall Armyworm Control.*

*Navasero, M. V., Navasero, M. M., Burgonio, G. A. S., Ardez, K. P., Ebuenga, M. D., Beltran, M. J. B., Bato, M. B., Gonzales, P. G., Magsino, G. L., Caoili, B. L., Barrion-Dupo, A. L. A., & Aquino, M. F. G. M. (2019). Detection of the fall armyworm, Spodoptera frugiperda (J.E. Smith) (Lepidoptera: Noctuidae) using larval morphological characters, and observations on its current local distribution in the Philippines. The Philippine Entomologist, 33(2), 171–184.*

## Declaration

This project was developed with the assistance of AI tool, which was used as a coding assistant to explain object-oriented design, suggest code structure, help with debugging, and draft documentations. The project concept, the scouting decision rule, the field data, the choice of threshold, buffer and stage windows, and the overall design are from the author. All code was reviewed, run and tested by the author, and the results were checked against hand calculations and an independent QGIS measurement.

Edited on GitHub web interface and VS Code