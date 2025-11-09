import astropy.units as u
import numpy as np
import astronomy as astro_eng
import datetime as dt
# Added get_sun to the import list
from astropy.coordinates import get_body, get_sun, SkyCoord, solar_system_ephemeris, AltAz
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

    lunar_eclipse_coords = map(lambda t: __get_moon_ra_dec_geocentric(astropy.time.Time(t, scale='utc')), lunar_eclipse_times)

    lunar_eclipses = []
    for time, sky_coord in zip(lunar_eclipse_times, lunar_eclipse_coords):
        lunar_eclipses.append(AstronomicalEvent(time, sky_coord, "Total Lunar Eclipse"))

    return lunar_eclipses

def score_coordinate(lat: float, lon: float, light_pollution: float) -> float:
    return 5.0

if __name__ == "__main__":
    
    # --- 1. Create Grids (No 'coords' list) ---
    # We will keep these as numpy arrays, which is much more efficient
    lat_array = np.linspace(-90.0, 90.0, 181) * u.degree
    lon_array = np.linspace(-180, 180, 361) * u.degree
    
    # Use numpy.meshgrid to create 2D (181, 361) grids of lats and lons
    # This is the key optimization step
    lon_grid, lat_grid = np.meshgrid(lon_array, lat_array)
    print("Created coordinate grids.")

    # --- 2. Get Event (Same as before) ---
    print("getting lunar eclipses")
    events = get_total_lunar_eclipses_in_range(dt.datetime.now(), dt.datetime.now() + dt.timedelta(weeks=52*4))
    event = events[0]
    event_time = event.get_astropy_time()
    moon_celestial_coords = event.get_coords()
    print(f"Finished getting lunar eclipses. Using event: {event.get_description()} at {event_time.iso}")

    # --- 3. Pre-calculate Sun Coords (ONCE) ---
    # Get the Sun's celestial (GCRS) coords *once*
    with solar_system_ephemeris.set('builtin'):
        sun_celestial_coords = get_sun(event_time)

    # --- 4. Create Vectorized Location and Frame (ONCE) ---
    print("Creating vectorized location grid (this is one object with 65,341 points)...")
    # Create ONE EarthLocation object containing all 65,341 points
    all_locations = astropy.coordinates.EarthLocation(lat=lat_grid, lon=lon_grid)

    # Create ONE AltAz frame that represents all locations at that time
    all_altaz_frames = AltAz(obstime=event_time, location=all_locations)
    
    # --- 5. Run Vectorized Transformation (This is the fast part) ---
    print("starting location calculations (vectorized)... ")
    
    # Transform Sun to all locations AT ONCE
    # This will be a (181, 361) grid of AltAz coordinates
    sun_altaz_grid = sun_celestial_coords.transform_to(all_altaz_frames)
    
    # Transform Moon to all locations AT ONCE
    object_altaz_grid = moon_celestial_coords.transform_to(all_altaz_frames)
    
    print("ending location calculation")

    # --- 6. Apply Scoring Logic (Vectorized) ---
    # This is much faster than looping.
    print("Scoring coordinates (vectorized)...")
    
    # Initialize all scores to 0. 'scores' will be a (181, 361) array
    scores = np.zeros(lon_grid.shape) 
    
    # Create boolean "masks" for our conditions
    # (e.g., Sun at -18 deg is astronomical twilight)
    is_dark = sun_altaz_grid.alt < -18 * u.degree
    
    # (e.g., Object is 10 deg above horizon)
    is_object_up = object_altaz_grid.alt > 10 * u.degree 
    
    # Combine masks: score is > 0 only where it's dark AND the object is up
    visible_mask = np.logical_and(is_dark, is_object_up)
    
    # Where the mask is True, set the score to the object's altitude
    # .value strips the "degree" unit, leaving a plain float
    scores[visible_mask] = object_altaz_grid.alt[visible_mask].value
    
    print("Scoring complete.")
    
    # --- 7. Format for Folium ---
    # Now, create the final list for folium
    # This loop is fast because it's just accessing array data,
    # not performing any calculations.
    scored_coords = []
    for i in range(lat_grid.shape[0]):
         for j in range(lon_grid.shape[1]):
             # Only add points with a score > 0 to the heatmap
             if scores[i, j] > 0:
                 # Folium needs [lat, lon, score]
                 lat_val = lat_grid.value[i, j]
                 lon_val = lon_grid.value[i, j]
                 score_val = scores[i, j]
                 scored_coords.append([lat_val, lon_val, score_val])
    
    print(f"Created {len(scored_coords)} visible data points for heatmap.")
    # You can now pass 'scored_coords' to folium.plugins.HeatMapltin'):
    sun_celestial_coords = get_sun(event_time)

    # --- 4. Create Vectorized Location and Frame (ONCE) ---
    print("Creating vectorized location grid (this is one object with 65,341 points)...")
    # Create ONE EarthLocation object containing all 65,341 points
    all_locations = astropy.coordinates.EarthLocation(lat=lat_grid, lon=lon_grid)

    # Create ONE AltAz frame that represents all locations at that time
    all_altaz_frames = AltAz(obstime=event_time, location=all_locations)
    
    # --- 5. Run Vectorized Transformation (This is the fast part) ---
    print("starting location calculations (vectorized)... ")
    
    # Transform Sun to all locations AT ONCE
    # This will be a (181, 361) grid of AltAz coordinates
    sun_altaz_grid = sun_celestial_coords.transform_to(all_altaz_frames)
    
    # Transform Moon to all locations AT ONCE
    object_altaz_grid = moon_celestial_coords.transform_to(all_altaz_frames)
    
    print("ending location calculation")

    # --- 6. Apply Scoring Logic (Vectorized) ---
    # This is much faster than looping.
    print("Scoring coordinates (vectorized)...")
    
    # Initialize all scores to 0. 'scores' will be a (181, 361) array
    scores = np.zeros(lon_grid.shape) 
    
    # Create boolean "masks" for our conditions
    # (e.g., Sun at -18 deg is astronomical twilight)
    is_dark = sun_altaz_grid.alt < -18 * u.degree
    
    # (e.g., Object is 10 deg above horizon)
    is_object_up = object_altaz_grid.alt > 10 * u.degree 
    
    # Combine masks: score is > 0 only where it's dark AND the object is up
    visible_mask = np.logical_and(is_dark, is_object_up)
    
    # Where the mask is True, set the score to the object's altitude
    # .value strips the "degree" unit, leaving a plain float
    scores[visible_mask] = object_altaz_grid.alt[visible_mask].value
    
    print("Scoring complete.")
    
    # --- 7. Format for Folium ---
    # Now, create the final list for folium
    # This loop is fast because it's just accessing array data,
    # not performing any calculations.
    scored_coords = []
    for i in range(lat_grid.shape[0]):
         for j in range(lon_grid.shape[1]):
             # Only add points with a score > 0 to the heatmap
             if scores[i, j] > 0:
                 # Folium needs [lat, lon, score]
                 lat_val = lat_grid.value[i, j]
                 lon_val = lon_grid.value[i, j]
                 score_val = scores[i, j]
                 scored_coords.append([lat_val, lon_val, score_val])
    
    print(f"Created {len(scored_coords)} visible data points for heatmap.")
    # You can now pass 'scored_coords' to folium.plugins.HeatMap