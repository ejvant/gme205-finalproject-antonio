import os
import geopandas as gpd
import pandas as pd
import sys
from datetime import date
from spatial import Field, Trap, Inspection, LureChange
from rules import HighCatchRule, NeighborBufferRule, TrapCoverageRule, StagePolicy
from assessment import ScoutingPlan
from map_output import make_map

# Settings
FIELDS_PATH = "data/fields_utm.gpkg"
FIELDS_LAYER = "fields_utm__field_boundary__field_boundary"
TRAPS_PATH = "data/traps_utm.gpkg"
TRAPS_LAYER = "traps_utm__traps__traps"
COUNTS_PATHS = ["data/counts.csv", "data/counts_simulated.csv"]
LURES_PATHS = ["data/lure_changes.csv", "data/lure_changes_simulated.csv"]
CRS = "EPSG:32651"

CHECK_DATE = None     # None = latest date
THRESHOLD = 2.0       # moths/trap/day 
BUFFER_M = 30         # meters
STAGE_WINDOWS = [     # Reference: DA Bicol FAW protocol (days after planting)
    (7, 14, "Critical"),
    (15, 30, "High"),
    (31, float("inf"), "Moderate"),
]
OUTPUT_DIR = "outputs"


# Read Map (from QGIS)
def read_layer(path, layer):
    gdf = gpd.read_file(path, layer=layer)
    if gdf.crs is None:
        raise ValueError(f"{path} has no CRS")
    print(f"Read {path} ({gdf.crs.to_string()}) -> {CRS}")
    return gdf.to_crs(CRS)


def load_fields():
    gdf = read_layer(FIELDS_PATH, FIELDS_LAYER)
    fields = {}
    for _, row in gdf.iterrows():
        plant = pd.to_datetime(row["plant_date"]).date()
        f = Field(row["field_id"], row.geometry, plant, row["simulated"])
        fields[f.field_id] = f
    return fields


def load_traps(fields):
    gdf = read_layer(TRAPS_PATH, TRAPS_LAYER)
    traps = {}
    for _, row in gdf.iterrows():
        t = Trap(row["trap_id"], row.geometry, row["field_id"], row["lure"], row["simulated"])
        traps[t.trap_id] = t
        if t.field_id not in fields:
            raise ValueError(f"trap {t.trap_id} has field_id {t.field_id}, "
                             f"which is not in the field layer")
        field = fields[t.field_id]
        field.add_trap(t)
        if not field.contains(t):
            print(f"WARNING: {t.trap_id} says field {t.field_id} but is outside it")
    return traps


# Read CSV
def read_tables(paths):
    frames = []
    for p in paths:
        if not os.path.exists(p):
            print(f"NOTE: {p} not found, skipped")
            continue
        frames.append(pd.read_csv(p))
    if not frames:
        raise FileNotFoundError(f"none of these files exist: {paths}")
    return pd.concat(frames, ignore_index=True)

def latest_count_date():
    df = read_tables(COUNTS_PATHS)
    return pd.to_datetime(df["date"]).max().date()


def load_counts(traps):
    df = read_tables(COUNTS_PATHS)
    for _, row in df.iterrows():
        tid = row["trap_id"]
        if tid not in traps:
            print(f"WARNING: count for unknown trap {tid}, skipped")
            continue
        d = pd.to_datetime(row["date"]).date()
        traps[tid].add_inspection(Inspection(tid, d, row["moth_count"]))
    return len(df)


def load_lure_changes(traps):
    df = read_tables(LURES_PATHS)
    for _, row in df.iterrows():
        tid = row["trap_id"]
        if tid not in traps:
            print(f"WARNING: lure change for unknown trap {tid}, skipped")
            continue
        d = pd.to_datetime(row["date"]).date()
        traps[tid].add_lure_change(LureChange(tid, d, row["lure"]))
    return len(df)


# Rules and Output
def build_rules(traps):
    return [
        HighCatchRule(THRESHOLD),
        NeighborBufferRule(list(traps.values()), BUFFER_M, THRESHOLD),
        TrapCoverageRule(),
    ]


def make_table(plan):
    rows = []
    for i, fa in enumerate(plan.ranked(), start=1):
        rate = fa.catch_rate
        rows.append({
            "priority": i,
            "field_id": fa.field.field_id,
            "status": fa.status,
            "dap": fa.dap,
            "stage_risk": fa.stage_risk,
            "catch_rate": "no data" if rate is None else round(rate, 2),
            "reasons": "; ".join(fa.reasons) if fa.reasons
                else "all passed: " + "; ".join(r.message for r in fa.results),
            "simulated": fa.field.simulated,
        })
    return pd.DataFrame(rows)


# Run
def main():
    check_date = CHECK_DATE or latest_count_date()
    fields = load_fields()
    traps = load_traps(fields)
    n_counts = load_counts(traps)
    n_lures = load_lure_changes(traps)
    print("Fields:", len(fields), "| Traps:", len(traps),
          "| Counts:", n_counts, "| Lure changes:", n_lures)
    print("Check date:", check_date, "| Threshold:", THRESHOLD, "| Buffer:", BUFFER_M, "m")
    sim_fields = [f.field_id for f in fields.values() if f.simulated]
    if sim_fields:
        print("NOTE: simulated fields in this run:", ", ".join(sim_fields))
    else:
        print("All fields are real data.")
    print()

    rules = build_rules(traps)
    plan = ScoutingPlan(list(fields.values()), rules, check_date, StagePolicy(STAGE_WINDOWS))
    table = make_table(plan)
    print(table.drop(columns=["reasons"]).to_string(index=False))
    print()
    print("Reasons:")
    for _, row in table.iterrows():
        print(f"  {row['field_id']}: {row['reasons']}")
    print()
    print("Summary:", plan.count_by_status())

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = f"{OUTPUT_DIR}/scouting_table_{check_date}.csv"
    table.to_csv(out_path, index=False)
    print("Saved:", out_path)

    map_path = f"{OUTPUT_DIR}/map_{check_date}.html"
    make_map(plan, traps, check_date, THRESHOLD, BUFFER_M, CRS, map_path)
    print("Saved:", map_path)


try:
    main()
except (ValueError, FileNotFoundError) as e:
    print(f"DATA ERROR: {e}")
    sys.exit(1)