import os
import time

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

DATA_FILE = "ResaleFlatPricesBasedonRegistrationDateFromJan2015toDec2016.csv"
CACHE_FILE = "coordinates.csv"
ONEMAP_URL = "https://www.onemap.gov.sg/api/common/elastic/search"
RETRY_DELAY = 60
KEY = ["block", "street_name"]
COLUMNS = KEY + ["longitude", "latitude"]


def load_coord_cache():
    if os.path.exists(CACHE_FILE):
        return pd.read_csv(CACHE_FILE, dtype=str)
    return pd.DataFrame(columns=COLUMNS)


def geocode(session, block, street):
    response = session.get(
        ONEMAP_URL,
        params={
            "searchVal": f"{block} {street}",
            "returnGeom": "Y",
            "getAddrDetails": "Y",
            "pageNum": 1,
        },
        timeout=10,
    )
    response.raise_for_status()  # Includes HTTP 429 (rate limit)
    data = response.json()

    if int(data["found"]) == 0:
        return None, None  # Cache addresses that have no results

    result = data["results"][0]
    return float(result["LONGITUDE"]), float(result["LATITUDE"])


def fetch_missing(session, pairs, cache):
    todo = pairs.merge(cache[KEY], on=KEY, how="left", indicator=True)
    todo = todo.loc[todo["_merge"] == "left_only", KEY]

    if todo.empty:
        return True

    print(f"Fetching {len(todo)} missing addresses...", flush=True)
    new_rows = []

    try:
        for i, (block, street) in enumerate(todo.itertuples(index=False), 1):
            lon, lat = geocode(session, block, street)
            new_rows.append({
                "block": block,
                "street_name": street,
                "longitude": lon,
                "latitude": lat,
            })
            print(f"[{i}/{len(todo)}] {block} {street}", flush=True)

    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:
        print(f"Geocoding error: {e}", flush=True)
        return False

    finally:
        if new_rows:
            updated = pd.concat([cache, pd.DataFrame(new_rows)], ignore_index=True)
            # Replace atomically so an interrupted write won't corrupt the cache.
            updated.to_csv(CACHE_FILE + ".tmp", index=False)
            os.replace(CACHE_FILE + ".tmp", CACHE_FILE)
            print(f"Saved {len(new_rows)} new addresses.", flush=True)

    return True


def main():
    api_key = os.getenv("ONEMAP_API_KEY")
    if not api_key:
        raise SystemExit("ONEMAP_API_KEY is missing from your .env file.")

    pairs = pd.read_csv(DATA_FILE, usecols=KEY, dtype=str)
    pairs = pairs.dropna(subset=KEY).drop_duplicates(subset=KEY)

    with requests.Session() as session:
        session.headers["Authorization"] = f"Bearer {api_key}"

        while True:
            cache = load_coord_cache()

            if fetch_missing(session, pairs, cache):
                print("All addresses have been processed!", flush=True)
                break

            print(f"Retrying in {RETRY_DELAY} seconds...", flush=True)
            time.sleep(RETRY_DELAY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")
