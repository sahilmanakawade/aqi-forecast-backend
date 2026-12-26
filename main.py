from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import joblib
from functools import lru_cache
import time
from fastapi import Query

from utils.data_fetch import fetch_inputs
from utils.aqi_calc import compute_today_aqi
from utils.forecast import forecast_10_day

app = FastAPI(title="AQI Forecast API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# load models
rf_pm25 = joblib.load(os.path.join(BASE_DIR, "model", "rf_25.pkl"))
rf_pm10 = joblib.load(os.path.join(BASE_DIR, "model", "rf_10.pkl"))


@app.get("/")
def home():
    return {"status": "AQI Forecast API running"}


@lru_cache(maxsize=128)
def cached_forecast(lat, lon, quarter):
    history, pair, stamp, zone, offset = fetch_inputs(lat, lon)
    current = compute_today_aqi(*pair)
    # "observed" is retained solely for the Step 1 frontend schema.
    current.update(source="Open-Meteo / CAMS", modeled=True, time=stamp,
                   timezone=zone, utc_offset_seconds=offset,
                   method="Experimental PM-only estimate, not official AQI")
    return [current] + forecast_10_day(history, rf_pm10, rf_pm25)


@app.get("/forecast")
def forecast(lat: float = Query(..., ge=-90, le=90),
             lon: float = Query(..., ge=-180, le=180)):
    return cached_forecast(lat, lon, int(time.time()) // 900)
