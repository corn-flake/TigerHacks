import folium
from folium.plugins import HeatMap

def make_heatmap(scored_coords: list[tuple[float, float, float]]):
    with open("jawg_dark_access_token.txt", "r") as jawg_dark_access_token_file:
        access_token = jawg_dark_access_token_file.read()
        tiles_url = "https://tile.jawg.io/jawg-dark/{z}/{x}/{y}{r}.png?access-token=" + access_token
        m = folium.Map(location=(45, -122), tiles=tiles_url, attr='<a href="https://jawg.io" title="Tiles Courtesy of Jawg Maps" target="_blank">&copy; <b>Jawg</b>Maps</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors')
        
        HeatMap(scored_coords, 
                name="Best Visibilty Map",
                #min_opacity=0.2,
                gradient={0.1: 'blue', 0.5: 'lime', 1.0: 'red'},
                radius=70, 
                blur=35,
                max_zoom=18).add_to(m)
        
        return m



if __name__ == "__main__":
    # m = folium.Map(location=(45.5236, -122.6750))
    with open("jawg_dark_access_token.txt", "r") as jawg_dark_access_token_file:
        access_token = jawg_dark_access_token_file.read()
        tiles_url = "https://tile.jawg.io/jawg-dark/{z}/{x}/{y}{r}.png?access-token=" + access_token
        m = folium.Map(location=(45, -122), tiles=tiles_url, attr='<a href="https://jawg.io" title="Tiles Courtesy of Jawg Maps" target="_blank">&copy; <b>Jawg</b>Maps</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors')
        m.save("index.html")