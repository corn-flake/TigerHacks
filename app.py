import streamlit as st
import astro_events_copy
import heatmap
from datetime import datetime, timedelta
from streamlit_folium import st_folium # Special tool to show Folium maps

# --- Cached Functions (for performance) ---
# @st.cache_data tells Streamlit to save the results of this
# function. We don't want to re-fetch all the events every
# time the user clicks!

@st.cache_data  # Cache the event list
def load_all_events():
    """
    Fetches all lunar and solar eclipses for the next 4 years.
    """
    print("--- LOADING ALL EVENTS (this runs once) ---")
    start = datetime.now()
    end = start + timedelta(weeks=52*4) # 4 years
    lunar = astro_events_copy.get_total_lunar_eclipses_in_range(start, end)
    solar = astro_events_copy.get_solar_eclipses_in_range(start, end)
    all_events = lunar + solar
    all_events.sort(key=lambda e: e.get_time())
    return all_events

@st.cache_data  # Cache the heavy map calculation for each event
def get_map_data_for_event(_event: astro_events_copy.AstronomicalEvent):
    """
    Runs the full scoring and weather analysis for a single event.
    The result will be cached.
    """
    print(f"--- GENERATING MAP DATA FOR {_event.get_description()} (this runs once per event) ---")
    return astro_events_copy.get_score_data_for_event(_event)

# --- Main App UI ---
st.set_page_config(layout="wide")
st.title("Stargazer's Visibility Map 🔭")
st.write("Select an upcoming astronomical event to see the best viewing locations, calculated based on darkness, object altitude, and live cloud cover forecasts.")

# 1. Load the events (this will be cached)
all_events = load_all_events()

if not all_events:
    st.error("No astronomical events found in the selected time range.")
else:
    
    # 2. Create a list of nice-looking names for the dropdown
    # We map the "nice name" back to the full event object
    event_options = {
        f"{e.get_time().strftime('%Y-%m-%d')}: {e.get_description()}": e 
        for e in all_events
    }

    # 3. Create the dropdown menu
    selected_option = st.selectbox(
        "Choose an astronomical event:",
        event_options.keys()
    )
    
    # 4. Get the event object that the user selected
    selected_event = event_options[selected_option]

    # 5. Show info about the event
    st.subheader(f"Map for: {selected_event.get_description()}")
    st.write(f"**Event Time:** {selected_event.get_time().strftime('%Y-%m-%d %H:%M:%S')} UTC")

    # 6. Generate and display the map
    # This whole block runs inside a "spinner" so the user
    # knows it's working.
    with st.spinner(f"Calculating best visibility... This may take a minute the first time you select this event."):
        
        # Get the scored data (this will be cached)
        scored_coords = get_map_data_for_event(selected_event)
        
        if not scored_coords:
            st.warning("No suitable viewing locations found for this event. (It may be over the ocean or have 100% cloud cover).")
        else:
            st.success(f"Found {len(scored_coords)} good viewing locations!")
            
            # Create the Folium map
            folium_map = heatmap.make_heatmap(scored_coords)
            
            # Display the map in the Streamlit app
            st_folium(folium_map, width=725, height=500, returned_objects=[])

st.sidebar.header("About")
st.sidebar.write("This app calculates the best places on Earth to view an astronomical event.")
st.sidebar.write("It scores each point based on:")
st.sidebar.markdown("""
* **Darkness:** Is the sun below -18°?
* **Altitude:** Is the event > 10° above the horizon?
* **Weather:** Is the cloud cover < 95%?
""")