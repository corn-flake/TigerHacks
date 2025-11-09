import weather
import heatmap
import astro_events
from datetime import datetime, timedelta

def main():
    print("getting lunar eclipses")
    events = astro_events.get_total_lunar_eclipses_in_range(datetime.now(), datetime.now() + timedelta(weeks=52*4))
    event = events[0]
    
    scored_coords = astro_events.get_score_data_for_event(event)
    
    best_visibility_map = heatmap.make_heatmap(scored_coords)
    best_visibility_map.save("index.html")

if __name__ == "__main__":
    main()


