# import astropy
import numpy as np
import astronomy as astro
import datetime as dt

"""
Need to know: 
altitude (degrees) 0 => horizon
time
right ascension
declination
Name
"""

class AstronomicalEvent:
    def __init__(self, time: dt.datetime, right_ascension: float, declination: float, description: str) -> None:
        self._time = time
        self._right_ascension = right_ascension
        self._declination = declination
        self._description = description

    def get_time(self) -> dt.datetime:
        return self._time
    
    def get_right_ascension(self) -> float:
        return self._right_ascension
    
    def get_declination(self) -> float:
        return self._declination
    
    def get_description(self) -> str:
        return self._description
    
def __datetime_to_astronomy_time(time: dt.datetime) -> astro.Time:
    return astro.Time.Make(time.year, time.month, time.day, time.hour, time.minute, time.second)

def __total_lunar_eclipse_to_astronomical_event(time: astro.Time, observer: astro.Observer) -> AstronomicalEvent:
    equatorial = astro.Equator(astro.Body.Moon, time, observer=observer, ofdate=False, aberration=False)
    return AstronomicalEvent(time.Utc(), equatorial.ra, equatorial.dec, "Total Lunar Eclipse")
    
def get_total_lunar_eclipses_in_range(start: dt.datetime, end: dt.datetime, coord: tuple[float, float]) -> list[AstronomicalEvent]:
    if end >= start:
        return []
    
    lunar_eclipses = []
    observer = astro.Observer(coord[0], coord[1])
    search_time = __datetime_to_astronomy_time(start)

    eclipse = astro.SearchLunarEclipse(search_time)
    if eclipse.kind == astro.EclipseKind.Total:
        lunar_eclipses.append(__total_lunar_eclipse_to_astronomical_event(eclipse.peak, observer))

    while search_time.Utc() < end:
        eclipse = astro.NextLunarEclipse(eclipse.peak)
        if eclipse.kind == astro.EclipseKind.Total:
            lunar_eclipses.append(__total_lunar_eclipse_to_astronomical_event(eclipse.peak, observer))
        search_time = eclipse.peak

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