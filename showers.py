import pandas as pd
from gmn_python_api import iau_showers
from datetime import datetime

# Set pandas to show all columns
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 1000)

print("Fetching IAU meteor shower list...\n")

try:
    # 1. This is the main function call. It fetches the data.
    showers_df = iau_showers.get_iau_showers()

    # 2. The data is now in a pandas DataFrame. We can filter it.
    # Let's find showers that are currently active.
    
    # Get the current day of the year (1-366)
    today = datetime.now().timetuple().tm_yday

    # Filter for showers where today is between the start and end day
    active_showers = showers_df[
        (showers_df['start'] <= today) & 
        (showers_df['end'] >= today)
    ]

    if not active_showers.empty:
        print("--- Active Meteor Showers Right Now ---")
        print(active_showers[['code', 'name', 'peak', 'start', 'end', 'zhr']])
    else:
        print("No major meteor showers are currently active.")

    # 3. You can also find a specific shower, like the Perseids
    print("\n--- Data for Specific Showers ---")
    perseids = showers_df[showers_df['code'] == 'PER']
    print("Perseids (PER):")
    print(perseids[['name', 'peak', 'zhr', 'velocity']])

    geminids = showers_df[showers_df['code'] == 'GEM']
    print("\nGeminids (GEM):")
    print(geminids[['name', 'peak', 'zhr', 'velocity']])

except Exception as e:
    print(f"An error occurred: {e}")
    print("This may be due to a network issue or a change in the data source.")