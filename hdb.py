import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
DATA_FILE = "ResaleFlatPricesBasedonRegistrationDateFromJan2015toDec2016.csv"
CACHE_FILE = "coordinates.csv"
ONEMAP_URL = "https://www.onemap.gov.sg/api/common/elastic/search"
KEY = ["block", "street_name"]


@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(DATA_FILE, parse_dates=["month"], dtype={"block": str})


def load_coord_cache() -> pd.DataFrame:
    if os.path.exists(CACHE_FILE):
        return pd.read_csv(CACHE_FILE, dtype={"block": str, "street_name": str})
    return pd.DataFrame(columns=[*KEY, "longitude", "latitude"])


class RateLimited(Exception):
    pass


def geocode(session: requests.Session, block: str, street: str):
    r = session.get(
        ONEMAP_URL,
        params={"searchVal": f"{block} {street}", "returnGeom": "Y",
                "getAddrDetails": "Y", "pageNum": 1},
        timeout=10,
    )
    if r.status_code == 429:
        raise RateLimited
    r.raise_for_status()
    data = r.json()
    if not data.get("found"):
        return None, None  # cache the miss as NaN
    res = data["results"][0]
    return float(res["LONGITUDE"]), float(res["LATITUDE"])


def fetch_missing(pairs: pd.DataFrame, cache: pd.DataFrame) -> pd.DataFrame:
    """Geocode only pairs not already in cache; write cache once at the end."""
    todo = pairs.merge(cache[KEY], on=KEY, how="left", indicator=True)
    todo = todo[todo["_merge"] == "left_only"][KEY]
    if todo.empty:
        return cache

    new_rows, bar = [], st.progress(0.0, "Geocoding addresses…")
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {os.getenv('ONEMAP_API_KEY')}"
    try:
        for i, (block, street) in enumerate(todo.itertuples(index=False), 1):
            lon, lat = geocode(session, block, street)
            new_rows.append({"block": block, "street_name": street,
                             "longitude": lon, "latitude": lat})
            bar.progress(i / len(todo))
    except RateLimited:
        st.warning("OneMap rate limit hit. Progress saved; try again shortly.")
    except requests.RequestException as e:
        st.error(f"Geocoding failed: {e}")
    finally:
        bar.empty()
        if new_rows:
            cache = pd.concat([cache, pd.DataFrame(new_rows)], ignore_index=True)
            cache.to_csv(CACHE_FILE, index=False)
    return cache


# ---------- filters ----------
df = load_data()
months = df["month"].drop_duplicates().sort_values().tolist()

towns = st.multiselect("Choose towns", sorted(df["town"].unique()))
price_range = st.slider("Price range", df["resale_price"].min(), df["resale_price"].max(), (df["resale_price"].min(), df["resale_price"].max()),format="dollar", step=1000.0)
street = st.text_input("Street name")
# flat_type = st.multiselect("Choose flat type", sorted(df["flat_type"].unique()))
# flat_model = st.multiselect("Choose flat model", sorted(df["flat_model"].unique()))
month_range = st.select_slider(
    "Select month range", options=months, value=(months[0], months[-1]),
    format_func=lambda d: d.strftime("%b %Y"),
)

query = ['month >= @month_range[0] and month <= @month_range[1]', 'resale_price >= @price_range[0] and resale_price <= @price_range[1]']
if towns:
    query.append('town in @towns')
# if flat_type:
#     query.append('flat_type in @flat_type')
# if flat_model:
#     query.append('flat_model in @flat_model')
if street:
    query.append('street_name.str.contains(@street, case=False, regex=False, na=False)')
df = df.query(" and ".join(query))

if df.empty:
    st.warning("No transactions match these filters.")
    st.stop()

tab1, tab2, tab3 = st.tabs(["Table", "Chart", "Map"])

with tab1:
    st.dataframe(df, column_config={
        "month": st.column_config.DatetimeColumn("month", format="MMM YYYY")})

with tab2:
    color_by = st.selectbox("Color by", [None, "town", "flat_type", "flat_model"])
    group_cols = ["month"] + ([color_by] if color_by else [])
    gdf = df.groupby(group_cols, as_index=False)["resale_price"].mean()
    st.line_chart(gdf, x="month", y="resale_price", color=color_by)

with tab3:
    cache = load_coord_cache()
    pairs = df[KEY].drop_duplicates()
    n_missing = len(pairs.merge(cache[KEY], on=KEY, how="left", indicator=True)
                    .query("_merge == 'left_only'"))
    if n_missing:
        cache = fetch_missing(pairs, cache)

    # One column per block: mean price, instead of one per transaction
    mdf = (df.groupby(KEY, as_index=False)["resale_price"].mean()
             .merge(cache, on=KEY, how="inner")
             .dropna(subset=["longitude", "latitude"]))

    if mdf.empty:
        st.info("No coordinates available yet for the current selection.")
    else:
        lo, hi = mdf["resale_price"].min(), mdf["resale_price"].max()
        t = (mdf["resale_price"] - lo) / max(hi - lo, 1)
        mdf["color"] = [[int(255 * x), int(255 * (1 - x)), 80, 200] for x in t]

        layer = pdk.Layer(
            "ColumnLayer", data=mdf,
            get_position="[longitude, latitude]",
            get_elevation="resale_price", elevation_scale=0.01,
            radius=50, get_fill_color="color", pickable=True,
        )
        view = pdk.data_utils.compute_view(mdf[["longitude", "latitude"]])
        view.pitch = 60
        st.pydeck_chart(pdk.Deck(
            layers=[layer], initial_view_state=view, map_style="light",
            tooltip={"text": "{block} {street_name}\nAvg: ${resale_price}"},
        ))
