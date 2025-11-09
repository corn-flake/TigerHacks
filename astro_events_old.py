import astropy.units as u
import numpy as np
import astronomy as astro_eng
import datetime as dt
from astropy.coordinates import get_body, SkyCoord, solar_system_ephemeris, AltAz
import astropy

class AstronomicalEvent:
    def __init__(self, time: dt.datetime, coordinates: SkyCoord, description: str) -> None:
        self._time = time
        self._coordinates = coordinates
        self._description = description

    def get_time(self) -> dt.datetime:
        return self._time
    
    def get_coords(self) -> SkyCoord:
        return self._coordinates
    
    def get_description(self) -> str:
        return self._description
    
    def get_astropy_time(self) -> astropy.time.Time:
        return astropy.time.Time(self._time, scale='utc')
    
def __datetime_to_astro_eng_time(time: dt.datetime) -> astro_eng.Time:
    return astro_eng.Time.Make(time.year, time.month, time.day, time.hour, time.minute, time.second)

def __get_moon_ra_dec_geocentric(time_obj: astropy.time.Time) -> SkyCoord:
    with solar_system_ephemeris.set('builtin'):
        return get_body("moon", time_obj)
    
def get_total_lunar_eclipses_in_range(start: dt.datetime, end: dt.datetime) -> list[AstronomicalEvent]:
    if end <= start:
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

    # lunar_eclipse_coords = map(lambda t: get_body("moon", astropy.time.Time(t, scale='utc')), lunar_eclipse_times)
    lunar_eclipse_coords = map(lambda t: __get_moon_ra_dec_geocentric(astropy.time.Time(t, scale='utc')), lunar_eclipse_times)

    lunar_eclipses = []
    for time, sky_coord in zip(lunar_eclipse_times, lunar_eclipse_coords):
        lunar_eclipses.append(AstronomicalEvent(time, sky_coord, "Total Lunar Eclipse"))

    return lunar_eclipses

def score_coordinate(lat: float, lon: float, light_pollution: float) -> float:
    return 5.0

if __name__ == "__main__":
    coords = []
    latitudes = np.linspace(-90.0, 90.0, 181)
    longitudes = np.linspace(-180, 180, 361)
    
    for lat in latitudes:
        for lon in longitudes:
            coords.append((lat, lon))

    scored_coords = []
    
    print("getting lunar eclipses")
    events = get_total_lunar_eclipses_in_range(dt.datetime.now(), dt.datetime.now() + dt.timedelta(weeks=52*4))
    event = events[0]
    print("finished getting lunar eclipses")

    print("starting location calculations: ")
    for lat, lon in coords:
        # scored_coords.append([lat, lng, score_coordinate(lat, lng, 0.0)])
        location = astropy.coordinates.EarthLocation(lat=lat*u.degree, lon=lon*u.degree)
        sun_altaz = astropy.coordinates.get_sun(event.get_astropy_time()).transform_to(AltAz(obstime=event.get_astropy_time(), location=location))
        object_altaz = event.get_coords().transform_to(AltAz(obstime=event.get_astropy_time(), location=location))
    print("ending location calculation")
