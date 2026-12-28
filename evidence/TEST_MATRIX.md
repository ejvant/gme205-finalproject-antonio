# Test Matrix

Each test used the default settings in `src/run_project.py` (check date 23 November 2026; threshold 2.0 moths/trap/day; buffer 30 m; CRS EPSG:32651). Temporary changes were undone after each test.

| Test No. | Test case | How it was produced | Expected result | Actual result | Status | Screenshot |
|---|---|---|---|---|---|---|
| 1 | Automated tests | `python -m pytest -v` | All tests pass | 49 passed | Pass | [01_pytest.png](01_pytest.png) |
| 2 | Valid run | Default settings | Five fields ranked | C, A Scout; D, B Watch; E No coverage (`outputs/scouting_table_2026-11-23.csv`) | Pass | [02_valid_run.png](02_valid_run.png) |
| 3 | Repeated run | Same command twice, nothing changed | Identical output | Identical ranking | Pass | [03_repeated_run.png](03_repeated_run.png) |
| 4 | Boundary: buffer | `BUFFER_M = 20` | Fields near the buffer edge change status | Field D: Watch to OK; Field B: stays as Watch | Pass | [04_sensitivity_20m.png](04_sensitivity_20m.png) |
| 5 | Missing input | `counts_simulated.csv` renamed | Clear note, no crash | `NOTE: ... not found, skipped`; 28 counts read; Fields C and D become No coverage | Pass | [05_missing_input.png](05_missing_input.png) |
| 6 | Other CRS | Trap layer exported to EPSG:3123 (PRS92 / Philippines zone 3) | Reprojected; same result | `Read ... (EPSG:3123) -> EPSG:32651`; same ranking | Pass | [06_crs_test.png](06_crs_test.png) |
| 7 | Result map | Open `map_2026-11-23.html` | Colors and buffers match the table | C, A red; D, B yellow; E gray; buffers reach D and B | Pass | [07_folium_map.png](07_folium_map.png) |
| 8 | Result table | Open the CSV | Same as terminal, with reasons and flag | Matches | Pass | [08_scouting_table.png](08_scouting_table.png) |
| 9 | Input inspection | `python src/inspect_data.py` | Every file listed with CRS and columns | One layer per GeoPackage; EPSG:32651; areas 0.45–0.60 ha | Pass | [09a_inspect_gpkg.png](09a_inspect_gpkg.png), [09b_inspect_csv.png](09b_inspect_csv.png) |
| 10 | Invalid input | Duplicate row `Q7,2026-11-23,8` added | Clear error, no traceback, no output | `DATA ERROR: Q7: count on 2026-11-23 is not after 2026-11-23 ...` | Pass | [10_failure_case.png](10_failure_case.png) |
| 11 | Empty selection | `CHECK_DATE` = 1 Nov 2026, before the first count | Valid output, not a crash | All fields No coverage; A, D Pre-emergence; B, C Not planted; files written | Pass | [11_empty_selection.png](11_empty_selection.png) |
| 12 | Independent distance | QGIS Measure, Cartesian, EPSG:32651 | Close to program value | Q1 to Field B: 17.54 m (QGIS) vs 17.5 m (program) | Pass | [12_qgis_distance_check.png](12_qgis_distance_check.png) |