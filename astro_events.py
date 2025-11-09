import astropy.units as u
import numpy as np
import astronomy as astro_eng
import datetime as dt
# Added get_sun to the import list
from astropy.coordinates import get_body, get_sun, SkyCoord, solar_system_ephemeris, AltAz
import astropy
import geminiWeather
import json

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
    
def __get_sun_ra_dec_geocentric(time_obj: astropy.time.Time) -> SkyCoord:
    with solar_system_ephemeris.set('builtin'):
        return get_sun(time_obj)
    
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

def get_solar_eclipses_in_range(start: dt.datetime, end: dt.datetime) -> list[AstronomicalEvent]:
    if end <= start:
        return []

    solar_eclipse_times = []
    search_time = __datetime_to_astro_eng_time(start)

    eclipse = astro_eng.SearchGlobalSolarEclipse(search_time)
    if eclipse.kind == astro_eng.EclipseKind.Total:
        solar_eclipse_times.append(eclipse.peak.Utc())

    while search_time.Utc() < end:
        eclipse = astro_eng.NextGlobalSolarEclipse(eclipse.peak)
        if eclipse.kind == astro_eng.EclipseKind.Total:
            solar_eclipse_times.append(eclipse.peak.Utc())
        search_time = eclipse.peak

    solar_eclipse_coords = map(lambda t: __get_sun_ra_dec_geocentric(astropy.time.Time(t, scale='utc')), solar_eclipse_times)

    solar_eclipses = []
    for time, sky_coord in zip(solar_eclipse_times, solar_eclipse_coords):
        solar_eclipses.append(AstronomicalEvent(time, sky_coord, "Total Solar Eclipse"))

    return solar_eclipses

def load_light_pollution_grid(json_path: str, grid_shape: tuple, default_mag: float = 22.0) -> np.ndarray:
    """
    Loads sparse light pollution data from a JSON file and maps it to a 2D grid.

    Args:
        json_path: Path to the "Globe at Night" JSON file (e.g., "GaN2023.json").
        grid_shape: The shape of your destination grid (e.g., (181, 361)).
        default_mag: The magnitude to use for cells with no data (22.0 is a
                     perfectly dark sky).

    Returns:
        A 2D numpy array of the same shape, populated with light pollution
        magnitude values.
    """
    print(f"Loading light pollution data from {json_path}...")
    # 1. Create two grids: one for the sum of magnitudes, one for the count.
    #    This lets us average multiple observations in the same grid cell.
    lp_grid = np.zeros(grid_shape)
    lp_count = np.zeros(grid_shape)

    try:
        with open(json_path, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Warning: Light pollution file '{json_path}' not found.")
        print("Returning a default dark sky grid.")
        # Return a grid filled with the default "dark sky" value
        lp_grid.fill(default_mag)
        return lp_grid
    except json.JSONDecodeError:
        print(f"Warning: Could not decode JSON from '{json_path}'.")
        print("Returning a default dark sky grid.")
        lp_grid.fill(default_mag)
        return lp_grid

    # 2. Loop through every observation in the JSON file
    for item in data:
        try:
            lat = float(item['latitude'])
            lon = float(item['longitude'])
            mag = float(item['magnitude']) # This is the "limiting magnitude"

            # 3. Round the lat/lon to the nearest integer to find its grid cell
            #    This is the "rounding" logic you asked about.
            lat_idx = int(round(lat)) + 90   # Maps -90..+90 to 0..180
            lon_idx = int(round(lon)) + 180  # Maps -180..+180 to 0..360

            # 4. Check if the index is valid (some data might be bad)
            if (0 <= lat_idx < grid_shape[0]) and (0 <= lon_idx < grid_shape[1]):
                lp_grid[lat_idx, lon_idx] += mag
                lp_count[lat_idx, lon_idx] += 1

        except (ValueError, TypeError, KeyError):
            # Skip any malformed entries in the JSON
            continue

    # 5. Calculate the average magnitude for cells with data
    #    numpy.where(condition, value_if_true, value_if_false)
    #    This avoids a "divide by zero" error.
    
    # Find where the count is greater than 0
    valid_mask = lp_count > 0
    
    # Calculate average only for valid cells
    lp_grid[valid_mask] = lp_grid[valid_mask] / lp_count[valid_mask]
    
    # 6. Fill all empty cells (where count == 0) with the default value
    lp_grid[~valid_mask] = default_mag
    
    print("Light pollution grid created.")
    return lp_grid

def create_coordinate_grids() -> tuple[np.ndarray, np.ndarray]:
    # --- 1. Create Grids (No 'coords' list) ---
    # We will keep these as numpy arrays, which is much more efficient
    lat_array = np.linspace(-90.0, 90.0, 181) * u.degree
    lon_array = np.linspace(-180, 180, 361) * u.degree
    
    # Use numpy.meshgrid to create 2D (181, 361) grids of lats and lons
    # This is the key optimization step
    lon_grid, lat_grid = np.meshgrid(lon_array, lat_array)

    return (lon_grid, lat_grid)

def create_altaz_frames(lat_grid: np.ndarray, lon_grid: np.ndarray, time: astropy.time.Time):
    # --- 4. Create Vectorized Location and Frame (ONCE) ---
    print("Creating vectorized location grid (this is one object with 65,341 points)...")
    # Create ONE EarthLocation object containing all 65,341 points
    all_locations = astropy.coordinates.EarthLocation(lat=lat_grid, lon=lon_grid)

    # Create ONE AltAz frame that represents all locations at that time
    all_altaz_frames = AltAz(obstime=time, location=all_locations)

    return all_altaz_frames
    
def get_score_data_for_event(event: AstronomicalEvent) -> list[tuple[float, float, float]]:
    
    lon_grid, lat_grid = create_coordinate_grids()
    print("Created coordinate grids.")

    event_time = event.get_astropy_time()
    moon_celestial_coords = event.get_coords()

    print(f"Using event: {event.get_description()} at {event_time.iso}")

    # --- 3. Pre-calculate Sun Coords (ONCE) ---
    # Get the Sun's celestial (GCRS) coords *once*
    with solar_system_ephemeris.set('builtin'):
        sun_celestial_coords = get_sun(event_time)

    all_altaz_frames = create_altaz_frames(lat_grid, lon_grid, event_time)
    
    # --- 5. Run Vectorized Transformation (This is the fast part) ---
    print("starting location calculations (vectorized)... ")
    
    # Transform Sun to all locations AT ONCE
    # This will be a (181, 361) grid of AltAz coordinates
    sun_altaz_grid = sun_celestial_coords.transform_to(all_altaz_frames)
    
    # Transform Moon to all locations AT ONCE
    object_altaz_grid = moon_celestial_coords.transform_to(all_altaz_frames)

    weather_scores_grid = geminiWeather.get_weather_rating_grid(lat_grid.value, lon_grid.value)

    light_pollution_grid = load_light_pollution_grid("globe_at_night.json", lon_grid.shape)
    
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

    # NEW MASK: create a boolean mask from the weather grid
    # is_not_cloudy will be True where the score is 1.0
    is_not_cloudy = (weather_scores_grid > 0.0)

    is_not_light_polluted = light_pollution_grid < 2
    
    # Combine masks: score is > 0 only where it's dark AND the object is up
    # AND it is not cloudy
    visible_mask_astro = np.logical_and(is_dark, is_object_up)
    visible_mask_weather = np.logical_and(visible_mask_astro, is_not_cloudy)
    visible_mask_final = np.logical_and(visible_mask_weather, is_not_light_polluted)
    
    # Where the final mask is True, set the score to the object's altitude
    # AND multiply by the weather score! This way, clear skies (1.0)
    # get a full score, and hazy skies (0.3) get a lower score.
    scores[visible_mask_final] = object_altaz_grid.alt[visible_mask_final].value * weather_scores_grid[visible_mask_final]
    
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

    return scored_coords


if __name__ == "__main__":
    print("hello from astro_events.py")