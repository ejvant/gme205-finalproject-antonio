from pathlib import Path
import pyogrio
import geopandas as gpd
import pandas as pd

DATA_DIR = Path("data")

# GeoPackages
for path in sorted(DATA_DIR.glob("*.gpkg")):
    print("=====", path, "=====")
    for layer, geom_type in pyogrio.list_layers(path):
        gdf = gpd.read_file(path, layer=layer)
        print(f"Layer: {layer} ({geom_type}) | CRS: {gdf.crs} | Features: {len(gdf)}")
        print("Columns:", [c for c in gdf.columns if c != "geometry"])
        print(gdf.drop(columns="geometry").to_string())
        if geom_type in ("Polygon", "MultiPolygon"):
            areas = gdf.to_crs("EPSG:32651").geometry.area / 10_000
            print("Area in EPSG:32651 (ha):", [round(a, 3) for a in areas])
    print()

# CSV files: columns, rows, traps, dates
for path in sorted(DATA_DIR.glob("*.csv")):
    df = pd.read_csv(path)
    print("=====", path, "=====")
    print("Columns:", list(df.columns), "| Rows:", len(df))
    print("Traps:", sorted(df["trap_id"].unique()))
    print("Dates:", df["date"].min(), "to", df["date"].max())
    print()

print("===== UTM layers =====")
f = gpd.read_file("data/fields_utm.gpkg", layer="fields_utm__field_boundary__field_boundary")
t = gpd.read_file("data/traps_utm.gpkg", layer="traps_utm__traps__traps")
print("Fields CRS:", f.crs)
print("Traps CRS:", t.crs)
print("Field A area (m2) in this layer:", round(f.geometry.iloc[0].area, 1))