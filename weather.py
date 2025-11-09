import openmeteo_requests
import math
import pandas as pd
import requests_cache
from retry_requests import retry
import numpy as np

__URL = "https://api.open-meteo.com/v1/forecast"

# Setup the Open-Meteo API client with cache and retry on error
__cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
__retry_session = retry(__cache_session, retries = 5, backoff_factor = 0.2)
__openmeteo = openmeteo_requests.Client(session = __retry_session)

def get_rating(cloud_cover: float) -> float:
    """
    Returns a weather score (0.0 or 1.0) based on cloud cover.
    A score of 0.0 means the location is unobservable.
    A score of 1.0 means the weather is not an obstacle.
    """
    if cloud_cover >= 95.0:
        return 0.0  # Unobservable
    return ((100 - cloud_cover) / 2.0)  # Observable (weather-wise)

def get_weather_rating_grid(lat_grid: np.ndarray, lon_grid: np.ndarray) -> np.ndarray:
    """
    Fetches cloud cover for an entire grid of lats/lons in a single API call
    and returns a corresponding grid of weather ratings (0.0 or 1.0).
    """
    print(f"Fetching weather for {lat_grid.size} coordinates...")
    
    # The API expects 1D lists of coordinates
    lat_list = lat_grid.flatten()
    lon_list = lon_grid.flatten()

    params = {
        "latitude": lat_list,
        "longitude": lon_list,
        "current": ["cloud_cover"], # We only need cloud cover
        "forecast_days": 1 # We only need the current conditions
    }
    
    # This makes ONE single API call for all points
    responses = __openmeteo.weather_api(__URL, params=params)
    print("Weather data received.")

    weather_scores = []
    
    # Process the list of responses (one for each coordinate)
    for response in responses:
        current = response.Current()

        if not current:
            # If data is missing for a point (e.g., in the ocean), score it 0
            weather_scores.append(0.0)
            continue
        
        # In our request, "cloud_cover" is the first (and only) variable
        cloud_cover = current.Variables(0).Value()

        # Append the 0.0 or 1.0 score
        weather_scores.append(get_rating(cloud_cover))

    # Convert the flat list of scores back into a 2D numpy grid
    scores_array = np.array(weather_scores)
    return scores_array.reshape(lat_grid.shape)

# def weather_rating_at_coord(lat: float, lon: float) -> float:
#     # Make sure all required weather variables are listed here
#     # The order of variables in hourly or daily is important to assign them correctly below
#     params = {
#         "latitude": lat,
#         "longitude": lon,
#         "current": ["precipitation", "cloud_cover"],
#     }
    
#     responses = __openmeteo.weather_api(__URL, params=params)

#     # Process first location. Add a for-loop for multiple locations or weather models
#     response = responses[0]
#     # print(f"Coordinates: {response.Latitude()}°N {response.Longitude()}°E")
#     # print(f"Elevation: {response.Elevation()} m asl")
#     # print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()}s")

#     # Process current data. The order of variables needs to be the same as requested.
#     current = response.Current()

#     if not current:
#         return 0.0
    
#     first_var = current.Variables(0)
#     if not first_var:
#         return 0.0

#     cloud_cover = first_var.Value()

#     return get_rating(cloud_cover)


if __name__ == "__main__":
    print("Hello from weather")


#def get_light_rating(light_pollution_lat, light_pollution_long, ): 
# if (light_pollution_lat - math.floor(light_pollution_lat) >  