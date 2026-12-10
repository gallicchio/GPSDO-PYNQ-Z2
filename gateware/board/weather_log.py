#!/usr/bin/env python3
"""Outdoor weather beside a roof run, for correlating with the units' temperatures and
frequencies: on bell, every 10 min (a loop, or one shot from cron with --once).

    python3 weather_log.py RUN_DIR [--once]

Writes RUN_DIR/weather/:
  live.jsonl          one record per poll: each station's latest observation, Open-Meteo's
                      15-min "current" values (cloud cover, sun on a horizontal surface, wind),
                      and the sun's elevation and azimuth, computed here
  obs_<STATION>.json  every observation of each NWS station, merged (re-fetched every 6 h, so
                      gaps in the polling are filled from the station's own history)
  model_hourly.json   Open-Meteo's hourly series (2 days back), refreshed with the stations

Sources (no keys; a generic User-Agent; the location is rounded to ~1 km):
  NWS api.weather.gov: CMOC1 Claremont (~2.5 km: temperature, wind), KPOC Brackett Field
  (~5 km: METAR with dew point, humidity, pressure, sky), KONT Ontario (~12 km)
  Open-Meteo api.open-meteo.com: modelled radiation, cloud cover, humidity
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.request

LAT, LON = 34.11, -117.71                 # rounded: about 1 km
STATIONS = ("CMOC1", "KPOC", "KONT")
UA = {"User-Agent": "gpsdo-roof-weather/1.0", "Accept": "application/geo+json"}
OM_VARS = ("temperature_2m,relative_humidity_2m,dew_point_2m,cloud_cover,shortwave_radiation,"
           "direct_radiation,diffuse_radiation,wind_speed_10m,wind_direction_10m,wind_gusts_10m,"
           "precipitation,is_day")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def sun(t):
    """Solar elevation and azimuth (degrees) at UTC datetime t, NOAA's approximation (~0.5 deg)."""
    doy = t.timetuple().tm_yday
    hr = t.hour + t.minute / 60 + t.second / 3600
    g = 2 * math.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    ha = math.radians((hr * 60 + eqt + 4 * LON) / 4 - 180)
    la = math.radians(LAT)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha)
    zen = math.acos(max(-1, min(1, cz)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180
    return round(90 - math.degrees(zen), 2), round(az % 360, 2)


def val(p, k):
    v = p.get(k)
    return v.get("value") if isinstance(v, dict) else v


def obs_summary(p):
    return {k: val(p, k) for k in ("timestamp", "temperature", "dewpoint", "relativeHumidity", "windSpeed",
                                   "windDirection", "windGust", "barometricPressure", "textDescription")}


def refresh_history(W):
    for s in STATIONS:
        fn = os.path.join(W, f"obs_{s}.json")
        old = json.load(open(fn)) if os.path.exists(fn) else {}
        try:
            for f in get(f"https://api.weather.gov/stations/{s}/observations?limit=500")["features"]:
                p = f["properties"]
                old[p["timestamp"]] = obs_summary(p)
        except Exception as e:                                  # noqa: BLE001
            print(f"history {s}: {e!r}", file=sys.stderr)
        json.dump(dict(sorted(old.items())), open(fn + ".tmp", "w"), indent=0)
        os.replace(fn + ".tmp", fn)
    try:
        m = get(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&hourly={OM_VARS}"
                f"&past_days=2&forecast_days=1&timezone=UTC")
        json.dump(m, open(os.path.join(W, "model_hourly.json"), "w"))
    except Exception as e:                                      # noqa: BLE001
        print(f"history open-meteo: {e!r}", file=sys.stderr)


def poll(W):
    t = dt.datetime.now(dt.timezone.utc)
    rec = {"t": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "sun_elev_az": sun(t)}
    for s in STATIONS:
        try:
            rec[s] = obs_summary(get(f"https://api.weather.gov/stations/{s}/observations/latest")["properties"])
        except Exception as e:                                  # noqa: BLE001
            rec[s] = {"error": repr(e)}
    try:
        rec["model"] = get(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
                           f"&current={OM_VARS}&timezone=UTC")["current"]
    except Exception as e:                                      # noqa: BLE001
        rec["model"] = {"error": repr(e)}
    with open(os.path.join(W, "live.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def main():
    W = os.path.join(sys.argv[1], "weather")
    os.makedirs(W, exist_ok=True)
    stamp = os.path.join(W, ".history_refreshed")
    while True:
        if not os.path.exists(stamp) or time.time() - os.path.getmtime(stamp) > 6 * 3600:
            refresh_history(W)
            open(stamp, "w").close()
        r = poll(W)
        m, k = r.get("model", {}), r.get("KPOC", {})
        print(f"{r['t']} sun {r['sun_elev_az']}; KPOC {k.get('temperature')} C dew {k.get('dewpoint')} "
              f"{k.get('textDescription')}; model {m.get('temperature_2m')} C RH {m.get('relative_humidity_2m')}% "
              f"cloud {m.get('cloud_cover')}% sun {m.get('shortwave_radiation')} W/m2 wind {m.get('wind_speed_10m')} km/h",
              flush=True)
        if "--once" in sys.argv:
            break
        time.sleep(600)


if __name__ == "__main__":
    main()
