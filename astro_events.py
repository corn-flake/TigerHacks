# import astropy
import numpy as np
import astronomy as astro_eng
import datetime as dt
from astropy.coordinates import get_body, SkyCoord
import astropy

class AstronomicalEvent:
    def __init__(self, time: dt.datetime, coordinates: SkyCoord, description: str) -> None:
        self._time = time
        self._coordinates = coordinates
        self._description = description

    def get_time(self) -> dt.datetime:
        return self._time
    
    def get_coordinates(self) -> SkyCoord:
        return self._coordinates
    
    def get_description(self) -> str:
        return self._description
    
def __datetime_to_astro_eng_time(time: dt.datetime) -> astro_eng.Time:
    return astro_eng.Time.Make(time.year, time.month, time.day, time.hour, time.minute, time.second)
    
def get_total_lunar_eclipses_in_range(start: dt.datetime, end: dt.datetime) -> list[AstronomicalEvent]:
    if end >= start:
        return []

    lunar_eclipse_times = []
    search_time = __datetime_to_astro_eng_time(start)

    eclipse = astro_eng.SearchLunarEclipse(search_time)
    if eclipse.kind == astro_eng.EclipseKind.Total:
        lunar_eclipse_times.append(eclipse.peak.Utc())

    while search_time.Utc() < end:
        eclipse = astro_eng.NextLunarEclipse(eclipse.peak)
        if eclipse.kind == astro_eng.EclipseKind.Total:
            lunar_eclipse_times.append(eclipse.peak.Utc())
        search_time = eclipse.peak

    lunar_eclipse_coords = map(lambda t: get_body("moon", astropy.time.Time(t, scale='utc')), lunar_eclipse_times)

    lunar_eclipses = []
    for time, sky_coord in zip(lunar_eclipse_times, lunar_eclipse_coords):
        lunar_eclipses.append(AstronomicalEvent(time, sky_coord, "Total Lunar Eclipse"))

    return lunar_eclipses

def score_coordinate(lat: float, lng: float, light_pollution: float) -> float:
    return 5.0

if __name__ == "__main__":
    coords = []
    latitudes = np.linspace(-90.0, 90.0, 181)
    longitudes = np.linspace(-180, 180, 361)

    for lat in latitudes:
        for lng in longitudes:
            coords.append((lat, lng))

    scored_coords = []
    for lat, lng in coords:
        scored_coords.append([lat, lng, score_coordinate(lat, lng, 0.0)])

# print(latitudes)
# print(f"number of samples: {len(latitudes)}")
# print(longitudes)
# print(f"number of samples (longitud)")