"""Run in a second CMD window with the local backend already running."""
import json
from time import perf_counter
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

for city, coords in [("Mumbai", "19.0760&lon=72.8777"),
                     ("Mumbai repeat", "19.0760&lon=72.8777"),
                     ("Nagpur", "21.1458&lon=79.0882")]:
    start = perf_counter()
    try:
        with urlopen("http://127.0.0.1:8000/forecast?lat="+coords, timeout=45) as r:
            rows = json.load(r)
        print(city, "HTTP 200", round(perf_counter()-start, 3), "seconds")
        if len(rows) != 11 or not rows[0].get("modeled"):
            print("Unexpected format. Check that the updated server is running.")
            break
        print(rows[0]["source"], rows[0]["time"], rows[0]["timezone"],
              "PM2.5", rows[0]["pm25"], "PM10", rows[0]["pm10"])
        print("Experimental forecasts:",len(rows)-1,rows[1]["date"][:10],"to",rows[-1]["date"][:10])
    except HTTPError as e:
        print(city, e.code, e.read(300).decode(errors="replace"))
        break
    except (URLError, TimeoutError, ValueError) as e:
        print(city, str(e))
        break
