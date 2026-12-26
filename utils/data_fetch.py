"""Open-Meteo / CAMS modeled PM, local days, no key."""
import time
from fastapi import HTTPException
import pandas as pd
import requests
import numpy as np

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
PM = ["pm2_5", "pm10"]


def fail(detail, status=502):
    raise HTTPException(status_code=status, detail=detail) from None


def fetch_inputs(lat, lon):
    params = dict(latitude=lat, longitude=lon, current="pm2_5,pm10",
                  hourly="pm2_5,pm10", past_days=30, forecast_days=1, timezone="auto")
    try:
        r = requests.get(URL, params=params, timeout=(3, 10))
    except requests.Timeout:
        fail("Open-Meteo timed out", 504)
    except requests.RequestException:
        fail("Open-Meteo connection failed")
    if r.status_code != 200:
        fail(f"Open-Meteo HTTP {r.status_code}", 503 if r.status_code == 429 else 502)
    try:
        data = r.json()
        current = data["current"]
        offset = int(data["utc_offset_seconds"])
        now = pd.Timestamp(time.time() + offset, unit="s")
        stamp = pd.Timestamp(current["time"])
        if pd.isna(stamp) or abs(now - stamp) > pd.Timedelta(hours=2):
            fail("Open-Meteo current reading is missing or stale")
        pair = np.array([current[k] for k in PM], dtype=float)
        if pair.shape != (2,) or not np.isfinite(pair).all() or (pair < 0).any():
            fail("Missing current PM values")
        frame = pd.DataFrame(data["hourly"])
        frame.index = pd.to_datetime(frame["time"])
        if not frame.index.is_unique:
            fail("Duplicate hourly timestamps")
        # Only completed local dates. Never include today's remaining forecast hours.
        hours = pd.date_range(end=now.normalize(), periods=721, freq="h")[:-1]
        values = frame[PM].reindex(hours).astype(float)
        valid = np.isfinite(values) & (values >= 0)
        complete = valid.all(axis=1).resample("D").sum().eq(24)
        if not complete.tail(25).all():
            fail("Need 25 consecutive complete local days of PM data")
        daily = values.resample("D").mean().loc[complete].rename_axis("date").reset_index()
        return daily, pair, stamp.isoformat(), data["timezone"], offset
    except (ValueError, TypeError, KeyError, OverflowError, IndexError):
        fail("Invalid Open-Meteo response")
