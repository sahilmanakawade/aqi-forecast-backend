"""Offline tests for the Open-Meteo backend. No network or saved models."""
import time
import unittest
from unittest.mock import Mock, patch
import pandas as pd
from utils import data_fetch as api
from utils.forecast import forecast_10_day
from utils.aqi_calc import compute_today_aqi


class Tests(unittest.TestCase):
    def setUp(self):
        now = pd.Timestamp(time.time() + 19800, unit="s")
        self.today = now.normalize()
        times = pd.date_range(self.today - pd.Timedelta(days=30), periods=744, freq="h")
        self.data = dict(current=dict(time=now.isoformat(), pm2_5=12, pm10=80),
                         utc_offset_seconds=19800, timezone="Asia/Kolkata",
                         hourly=dict(time=times.strftime("%Y-%m-%dT%H:%M").tolist(),
                                     pm2_5=[10]*720+[900]*24, pm10=[80]*744))
        p = patch.object(api.requests, "get")
        self.get = p.start()
        self.addCleanup(p.stop)
        self.r = self.get.return_value
        self.r.status_code = 200
        self.r.json.return_value = self.data

    def error(self, code=502):
        with self.assertRaises(api.HTTPException) as ctx:
            api.fetch_inputs(19, 72)
        self.assertEqual(ctx.exception.status_code, code)

    def test_history_and_forecast(self):
        df, pair, *_ = api.fetch_inputs(19, 72)
        self.assertEqual(len(df), 30)
        self.assertEqual(compute_today_aqi(*pair)["AQI"], 80)
        a = Mock(feature_names_in_=["pm2.5lag1", "pm2.5roll7"])
        b = Mock(feature_names_in_=["pm10lagP1"])
        a.predict.return_value = [11]
        b.predict.return_value = [80]
        days = forecast_10_day(df, b, a)
        self.assertEqual(a.predict.call_args_list[0].args[0].values.tolist(), [[10,10]])
        self.assertEqual(a.predict.call_args_list[1].args[0].iloc[0,0], 11)
        self.assertEqual(len(days), 10)
        self.assertEqual(days[0]["AQI"], 80)
        for i, day in enumerate(days, 1):
            self.assertEqual(pd.Timestamp(day["date"]), self.today + pd.Timedelta(days=i))

    def test_gap(self):
        self.data["hourly"]["pm10"][718] = None
        self.error()

    def test_no_current(self):
        self.data["current"]["pm10"] = None
        self.error()

    def test_json(self):
        self.r.json.side_effect = ValueError()
        self.error()

    def test_timeout(self):
        self.get.side_effect = api.requests.Timeout()
        self.error(504)

    def test_quota(self):
        self.r.status_code = 429
        self.error(503)


if __name__ == "__main__":
    unittest.main()
