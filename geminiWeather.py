import openmeteo_requests
import math
import pandas as pd
import requests_cache
from retry_requests import retry
import numpy as np
import concurrent.futures # For threading
import time # For sleeping

__URL = "https://api.open-meteo.com/v1/forecast"

# Setup the Open-Meteo API client with cache and retry on error
__cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
# The retry_session will automatically handle 429 (Too Many Requests) errors
# by backing off and retrying, which is perfect for us.
__retry_session = retry(__cache_session, retries = 5, backoff_factor = 0.5) 
__openmeteo = openmeteo_requests.Client(session = __retry_session)

def get_rating(cloud_cover: float) -> float:
    """
    Returns a weather score (0.0 or a value up to 50) based on cloud cover.
    A score of 0.0 means the location is unobservable.
    """
    if cloud_cover >= 95.0:
        return 0.0  # Unobservable
    return ((100 - cloud_cover) / 2.0)  # Observable (weather-wise)

def fetch_weather_batch(lat_lon_batch: tuple[list, list]) -> list[float]:
    """
    Worker function to fetch weather for a single batch of coordinates.
    This function is designed to be run in a separate thread.
    """
    lat_batch, lon_batch = lat_lon_batch
    
    params = {
        "latitude": lat_batch,
        "longitude": lon_batch,
        "current": ["cloud_cover"],
    }
    
    try:
        responses = __openmeteo.weather_api(__URL, params=params)
    except Exception as e:
        # The retry_session should handle most transient errors, 
        # but if it fails permanently (e.g., 414 error), we catch it.
        print(f"Warning: Batch request failed after retries: {e}")
        return [0.0] * len(lat_batch) # Return 0s for this batch

    batch_scores = []
    
    for response in responses:
        current = response.Current()
        if not current:
            batch_scores.append(0.0)
            continue
        
        cloud_cover = current.Variables(0).Value()
        batch_scores.append(get_rating(cloud_cover))

    return batch_scores

def get_weather_rating_grid(lat_grid: np.ndarray, lon_grid: np.ndarray) -> np.ndarray:
    """
    Fetches cloud cover for an entire grid by splitting the work into
    parallel batches and rate-limiting the submissions.
    """
    
    # --- 1. Prepare Batches ---
    lat_list = lat_grid.flatten()
    lon_list = lon_grid.flatten()
    total_points = len(lat_list)

    BATCH_SIZE = 50   # Keep batch size small to avoid 414 URI Too Long
    MAX_WORKERS = 5   # Reduce parallel workers to be more polite
    
    batches = []
    for i in range(0, total_points, BATCH_SIZE):
        lat_batch = lat_list[i:i + BATCH_SIZE]
        lon_batch = lon_list[i:i + BATCH_SIZE]
        batches.append((lat_batch, lon_batch))
        
    total_batches = len(batches)
    print(f"Fetching weather for {total_points} coordinates in {total_batches} batches...")
    
    all_scores = []
    
    # --- 2. Run Batches with Rate Limiting ---
    # We use 'submit' in a loop instead of 'map' to control the submission rate
    futures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for i, batch in enumerate(batches):
            # Submit the job to the pool
            future = executor.submit(fetch_weather_batch, batch)
            futures.append(future)
            
            # *** THIS IS THE FIX ***
            # Add a small, polite sleep *between submitting jobs*
            # This prevents the "thundering herd" and respects the rate limit.
            # 0.1 seconds = 10 requests per second max, which is very safe.
            time.sleep(0.1) 
            
            if (i + 1) % 50 == 0:
                print(f"  ... submitted batch {i+1} of {total_batches}")

    print("All batches submitted. Waiting for results...")

    # --- 3. Collect Results ---
    # Use concurrent.futures.as_completed to get results as they come in
    for i, future in enumerate(concurrent.futures.as_completed(futures)):
        batch_result = future.result() # Get the result from the completed future
        all_scores.extend(batch_result)
        
        if (i + 1) % 50 == 0:
            print(f"  ... processed result {i+1} of {total_batches}")

    print("All weather data received and processed.")

    # --- 4. Reshape and Return ---
    # NOTE: Because we use 'as_completed', the results are NOT in order.
    # We must rebuild the grid carefully.
    
    # This is a more complex but robust way to re-order:
    # 1. Store results in a dictionary keyed by submission order
    # 2. Re-assemble in order
    
    # Let's try a simpler way first, assuming we can re-map futures to batches...
    # Re-writing step 2 & 3 for simplicity and guaranteed order.
    
    print("Re-running with ordered submission...")
    all_scores = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Create a list of all jobs to submit
        submit_jobs = [executor.submit(fetch_weather_batch, batch) for batch in batches]
        
        # Add rate limiting by sleeping *between submissions*
        # (This is a simplified way to do it)
        # A more robust way is to use a queue, but this is fine for a hackathon.
        # Let's stick to the SIMPLEST fix: Go back to executor.map
        # but with a much slower 'time.sleep' in the results loop
        # and fewer workers.
        
        # --- Let's try the SIMPLEST FIX first ---
        # Revert to the original `executor.map` and adjust knobs
        pass # This block is just for thought process
        
    # --- SIMPLEST FIX ATTEMPT ---
    # We will adjust MAX_WORKERS and the `time.sleep` in the results loop
    
    MAX_WORKERS = 3  # <-- Drastically reduce workers
    SLEEP_TIME = 0.2 # <-- Increase sleep time
    
    print(f"Submitting {total_batches} batches with {MAX_WORKERS} workers...")
    all_scores = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # executor.map submits jobs and returns results in order
        results = executor.map(fetch_weather_batch, batches)
        
        for i, batch_result in enumerate(results):
            if (i + 1) % 50 == 0:
                print(f"  ... processed batch {i+1} of {total_batches}")
            all_scores.extend(batch_result)
            
            # This sleep is *CRITICAL*. It slows down the *entire loop*
            # from processing results faster than the API limit.
            # 3 workers * (1/0.2s) = 15 requests/sec (max)
            # This is still a bit fast. Let's be safer.
            time.sleep(0.5) # <-- Sleep for half a second. Max 6 req/sec.

    print("All weather data received and processed.")

    # --- 4. Reshape and Return ---
    scores_array = np.array(all_scores)
    
    if scores_array.size != lat_grid.size:
        print(f"Warning: Mismatch in weather data size. Expected {lat_grid.size}, got {scores_array.size}")
        return np.zeros(lat_grid.shape) # Fallback

    return scores_array.reshape(lat_grid.shape)


if __name__ == "__main__":
    print("--- Testing vectorized BATCHED grid function ---")
    
    lats_large = np.linspace(30, 40, 10)
    lons_large = np.linspace(-100, -90, 10)
    lat_grid_large, lon_grid_large = np.meshgrid(lats_large, lons_large)
    
    weather_grid = get_weather_rating_grid(lat_grid_large, lon_grid_large)
    
    print("Received weather grid (sample):")
    print(weather_grid)