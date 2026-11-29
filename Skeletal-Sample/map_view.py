# map_view.py
# Draws the park map as an illustrated picture, in the style of a game map.
# The weighted graph in park.py decides the paths and the route.
# This file only decides how they LOOK: every zone gets a little landmark,
# The picture is written as SVG text (SVG is the drawing language of web pages).

from streamlit import badge

import Information

# ---------- Colours, size, and how data.py positions become pixels ----------
COLOUR_HERE = "#6fe3e1"      # cyan: where the visitor is
COLOUR_GOLD = "#e8c66a"      # gold: search results and the suggested route
MAP_WIDTH = 420
MAP_HEIGHT = 480
MAP_SCALE = 75               # pixels for 1 unit of x or y in data.ZONES
MAP_LEFT = 55                # pixel x of map position x = 0
MAP_BOTTOM = 410             # pixel y of map position y = 0
ZONE_RADIUS = 24       

def get_map_xy(zone):
    """Turn a zone's map position in data.py into pixels on the drawing."""
    info = Information.Zones[zone]
    x = MAP_LEFT + info["x"] * MAP_SCALE
    y = MAP_BOTTOM - info["y"] * MAP_SCALE
    return x, y

def build_map_svg(here):
    """Return the whole map picture as SVG text.

    here        - the zone the visitor is in (cyan rings)
    match_icons - {zone: [icon, count]} for zones with a search result (gold badge)
    route       - list of RouteStep (glowing gold paths and numbered stops)
    """
    # return map image as svg text
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="420" height="480" viewBox="0 0 420 480" font-family="sans-serif">',
           f'<rect width="420" height="480" rx="14" fill="#38514f"/>']

    # every zone
    for zone in Information.Zones:
        x, y = get_map_xy(zone)

        if zone == here:
            ring = COLOUR_HERE
        else:
            ring = "#eef3ee"

        svg.append(f'<circle cx="{x}" cy="{y}" r="{ZONE_RADIUS}" fill="#d9cfa6" stroke="{ring}" stroke-width="3"/>')
        svg.append(f'<text x="{x}" y="{y + ZONE_RADIUS + 32}" text-anchor="middle" font-size="12"' 
                   f' font-weight="bold" fill="#eef3ee">{Information.Zones[zone]["short"].upper()}</text>')

    svg.append("</svg>")
    return "".join(svg)
