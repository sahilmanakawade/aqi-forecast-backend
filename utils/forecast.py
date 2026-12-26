import pandas as pd
from utils.aqi_calc import aqi25, aqi10, aqi_data
from utils.data_fetch import fail

def forecast_10_day(df, rf_10, rf_25):
    # First target is today. Roll forward once before returning tomorrow.
    history = {k: df[k].astype(float).tolist() for k in ("pm2_5", "pm10")}
    results = []
    for step in range(1, 12):
        features = {}
        for col, prefix, lag in [("pm2_5", "pm2.5", "pm2.5lag"),
                                 ("pm10", "pm10", "pm10lagP")]:
            vals = history[col]
            for i in range(1, 25):
                features[lag + str(i)] = vals[-i]
            for n in (7, 14, 21):
                features[prefix + "roll" + str(n)] = sum(vals[-n:]) / n
        row = pd.DataFrame([features])
        values = []
        for col, model in [("pm2_5", rf_25), ("pm10", rf_10)]:
            value = float(model.predict(row.loc[:, list(model.feature_names_in_)])[0])
            if not 0 <= value <= 1000:
                fail("Forecast outside supported PM range")
            history[col].append(value)
            values.append(value)
        if step == 1:
            continue
        day = df["date"].iloc[-1] + pd.Timedelta(days=step)
        fine, coarse = values
        index = max(aqi25(fine, aqi_data), aqi10(coarse, aqi_data))
        results.append(dict(date=day.strftime("%Y-%m-%dT00:00:00"), pm2_5=fine,
                            pm10=coarse, AQI=float(index), type="forecast",
                            source="Experimental Random Forest"))
    return results
