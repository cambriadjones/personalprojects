"""Small helpers shared by the download scripts."""
import time

import pandas as pd
import requests

from config import CKAN_API

HEADERS = {"User-Agent": "lindamar-health-research/0.1 (python-requests)"}


def get(url, params=None, retries=4, timeout=120, stream=False):
    """GET with simple exponential back-off. Raises on a final failure."""
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout, stream=stream)
            if r.status_code == 404:
                return r                       # caller decides what a 404 means
            r.raise_for_status()
            return r
        except requests.RequestException as err:
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt * 3
            print(f"  retry {attempt + 1} after error: {err} (waiting {wait}s)")
            time.sleep(wait)


def ckan_sql(sql, page_size=32000):
    """Run a SQL query against the data.ca.gov datastore, paging through all rows.

    The query must not contain LIMIT/OFFSET; they are added here.
    """
    frames, offset = [], 0
    while True:
        q = f"{sql} LIMIT {page_size} OFFSET {offset}"
        r = get(f"{CKAN_API}/datastore_search_sql", params={"sql": q})
        body = r.json()
        if not body.get("success"):
            raise RuntimeError(f"CKAN query failed: {body.get('error')}")
        recs = body["result"]["records"]
        if not recs:
            break
        frames.append(pd.DataFrame.from_records(recs))
        print(f"  fetched {offset + len(recs):,} rows")
        if len(recs) < page_size:
            break
        offset += page_size
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def save_raw(df, path):
    """Write a raw extract as gzipped CSV and report its size."""
    df.to_csv(path, index=False, compression="gzip")
    print(f"  saved {len(df):,} rows -> {path.name} ({path.stat().st_size / 1e6:.1f} MB)")
