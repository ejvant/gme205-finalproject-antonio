import folium
import geopandas as gpd

STATUS_COLORS = {
    "Scout": "#d7301f",        # red
    "Watch": "#ffd60a",        # yellow
    "No coverage": "#969696",  # gray
    "OK": "#1a9850",           # green
}
SATELLITE = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def legend_html(threshold, buffer_m):
    def square(color, label):
        return (f'<div><span style="display:inline-block;width:14px;height:14px;'
                f'background:{color};opacity:0.75;border:1px solid #555;'
                f'vertical-align:middle;margin-right:6px;"></span>{label}</div>')

    def dot(color, label):
        return (f'<div><span style="display:inline-block;width:12px;height:12px;'
                f'border-radius:50%;background:{color};border:1px solid #000;'
                f'vertical-align:middle;margin:0 7px 0 1px;"></span>{label}</div>')

    rows = "".join(square(c, s) for s, c in STATUS_COLORS.items())
    return f"""
    <div style="position:fixed; top:70px; right:10px; z-index:9999; background:white;
                padding:10px 12px; border:1px solid #999; border-radius:6px;
                font-family:Arial, sans-serif; font-size:13px; line-height:1.7;
                box-shadow:0 1px 4px rgba(0,0,0,0.3);">
      <b>Field status</b>
      {rows}
      <b>Traps</b>
      {dot("purple", "Baited (Blend 19)")}
      {dot("white", "Control (hexane)")}
      <div><span style="display:inline-block;width:14px;height:14px;border-radius:50%;
                  border:2px dashed red;vertical-align:middle;margin-right:5px;"></span>
           {buffer_m:.0f} m buffer (catch &ge; {threshold}/day)</div>
      <div style="color:#555;font-size:11px;margin-top:4px;">
           Analysis CRS: EPSG:32651 &middot; North is up</div>
    </div>"""


def title_html(check_date):
    return f"""
    <div style="position:fixed; top:12px; left:50%; transform:translateX(-50%); z-index:9999;
                background:white; padding:6px 14px; border:1px solid #999; border-radius:6px;
                font-family:Arial, sans-serif; font-size:15px;
                box-shadow:0 1px 4px rgba(0,0,0,0.3);">
      <b>FAW scouting priority</b> &middot; check date {check_date}
    </div>"""


def make_map(plan, traps, check_date, threshold, buffer_m, crs, path):
    # Fields: polygons colored by status
    rows = []
    for i, fa in enumerate(plan.ranked(), start=1):
        rate = fa.catch_rate
        rows.append({
            "priority": i,
            "field_id": fa.field.field_id,
            "status": fa.status,
            "dap": fa.dap,
            "catch_rate": "no data" if rate is None else round(rate, 2),
            "color": STATUS_COLORS[fa.status],
            "geometry": fa.field.geometry,
        })
    fields = gpd.GeoDataFrame(rows, geometry="geometry", crs=crs).to_crs("EPSG:4326")

    center = fields.geometry.union_all().centroid
    m = folium.Map(location=[center.y, center.x], zoom_start=18, control_scale=True)
    folium.TileLayer(tiles=SATELLITE, attr="Esri World Imagery", name="Satellite").add_to(m)

    folium.GeoJson(
        fields,
        name="Fields",
        style_function=lambda f: {
            "fillColor": f["properties"]["color"],
            "color": "white",
            "weight": 2,
            "fillOpacity": 0.5,
        },
        tooltip=folium.GeoJsonTooltip(fields=["priority", "field_id", "status", "dap", "catch_rate"]),
    ).add_to(m)

    # Traps: points, plus a buffer circle for high-catch traps
    for t in traps.values():
        p = gpd.GeoSeries([t.geometry], crs=crs).to_crs("EPSG:4326").iloc[0]
        rate = t.catch_rate(check_date)
        rate_text = "no data" if rate is None else f"{rate:.2f}"
        fill = "white" if t.is_control else "purple"
        folium.CircleMarker(
            [p.y, p.x], radius=6, color="black", weight=1,
            fill=True, fill_color=fill, fill_opacity=1,
            tooltip=f"{t.trap_id} ({t.lure}): {rate_text} moths/day",
        ).add_to(m)
        if not t.is_control and rate is not None and rate >= threshold:
            folium.Circle(
                [p.y, p.x], radius=buffer_m, color="red", weight=2,
                dash_array="6", fill=False,
                tooltip=f"{buffer_m} m buffer of {t.trap_id}",
            ).add_to(m)

    # Title, legend, and layer control
    m.get_root().html.add_child(folium.Element(title_html(check_date)))
    m.get_root().html.add_child(folium.Element(legend_html(threshold, buffer_m)))
    folium.LayerControl().add_to(m)
    m.save(path)