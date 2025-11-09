import geminiWeather
import heatmap
import astro_events
from datetime import datetime, timedelta

def main():
    print("Finding upcoming astronomical events...")
    
    # 1. Get all events from the next 4 years
    start_time = datetime.now()
    end_time = start_time + timedelta(weeks=52*4) # 4 years
    
    lunar_eclipses = astro_events.get_total_lunar_eclipses_in_range(start_time, end_time)
    solar_eclipses = astro_events.get_solar_eclipses_in_range(start_time, end_time)
    
    all_events = lunar_eclipses + solar_eclipses
    
    # 2. Sort events by date
    all_events.sort(key=lambda event: event.get_time())
    
    if not all_events:
        print("No total eclipses found in the next 4 years.")
        return

    # 3. Print a menu for the user to pick from
    print("\n--- Upcoming Total Eclipses ---")
    for i, event in enumerate(all_events):
        date_str = event.get_time().strftime('%Y-%m-%d')
        print(f"  [{i+1}] {date_str} - {event.get_description()}")
    
    # 4. Get the user's choice
    selected_event = None
    while selected_event is None:
        try:
            choice_str = input(f"\nWhich event do you want to map? (1-{len(all_events)}): ")
            choice_index = int(choice_str) - 1
            
            if 0 <= choice_index < len(all_events):
                selected_event = all_events[choice_index]
            else:
                print(f"Please enter a number between 1 and {len(all_events)}.")
        except ValueError:
            print("That's not a valid number. Please try again.")

    # 5. Run the rest of your code with the selected event
    print(f"\nGenerating map for: {selected_event.get_description()} on {selected_event.get_time().strftime('%Y-%m-%d')}")
    print("This may take a minute or two, the weather data is being fetched...")
    
    scored_coords = astro_events.get_score_data_for_event(selected_event)
    
    if not scored_coords:
        print("Calculation complete, but no good viewing locations were found.")
        print("(This likely means the event is over the ocean or it's cloudy everywhere.)")
        return
        
    print(f"Found {len(scored_coords)} good viewing locations! Building map...")
    best_visibility_map = heatmap.make_heatmap(scored_coords)
    
    output_filename = "index.html"
    best_visibility_map.save(output_filename)
    print(f"\nSuccess! Map saved to {output_filename}")

if __name__ == "__main__":
    main()