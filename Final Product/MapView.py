import database

# styling
COLOUR_HERE = "#6fe3e1"      # cyan: where the visitor is
COLOUR_GOLD = "#e8c66a"      # gold: search results and the suggested route
COLOUR_PATH = "#8fa89f"      # normal walking paths
COLOUR_TEXT = "#eef3ee"
MAP_WIDTH = 420
MAP_HEIGHT = 480
MAP_SCALE = 75               # pixels for 1 unit of x or y in database.Zones
MAP_LEFT = 55                # pixel x of map position x = 0
MAP_BOTTOM = 410             # pixel y of map position y = 0
ZONE_RADIUS = 24

#turn zone's map position into pixels 
def get_map_xy(zone):
    info = database.Zones[zone]
    x = MAP_LEFT + info["x"] * MAP_SCALE
    y = MAP_BOTTOM - info["y"] * MAP_SCALE
    return x, y

def name_goes_above(zone):
    x, y = get_map_xy(zone)
    for ZoneA, ZoneB, minutes in database.Paths:
        if ZoneA == zone:
            other = ZoneB
        elif ZoneB == zone:
            other = ZoneA
        else:
            continue
        other_x, other_y = get_map_xy(other)
        if other_y <= y:
            return False
    return True

def build_map_svg(here, match_icons, route):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{MAP_WIDTH}" height="{MAP_HEIGHT}" '
           f'viewBox="0 0 {MAP_WIDTH} {MAP_HEIGHT}" font-family="sans-serif">',
           f'<rect width="{MAP_WIDTH}" height="{MAP_HEIGHT}" rx="14" fill="#38514f"/>']

    for ZoneA, ZoneB, minutes in database.Paths:
        x1, y1 = get_map_xy(ZoneA)
        x2, y2 = get_map_xy(ZoneB)
        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{COLOUR_PATH}" '
                   f'stroke-width="4" stroke-dasharray="8 6" stroke-linecap="round"/>')

    # route
    for step in route:
        #Dijkstra's algorithm
        for i in range(len(step.Path) - 1):
            x1, y1 = get_map_xy(step.Path[i])
            x2, y2 = get_map_xy(step.Path[i + 1])
            svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{COLOUR_GOLD}" '
                       f'stroke-width="12" stroke-opacity="0.25" stroke-linecap="round"/>')
            svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{COLOUR_GOLD}" '
                       f'stroke-width="4" stroke-linecap="round"/>')

    #walking mins
    for ZoneA, ZoneB, minutes in database.Paths:
        x1, y1 = get_map_xy(ZoneA)
        x2, y2 = get_map_xy(ZoneB)
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        svg.append(f'<rect x="{mid_x - 22}" y="{mid_y - 10}" width="44" height="20" rx="10" fill="#2a3d3b"/>')
        svg.append(f'<text x="{mid_x}" y="{mid_y + 4}" text-anchor="middle" font-size="11" '
                   f'fill="{COLOUR_TEXT}">{minutes} min</text>')

    # every zone
    for zone in database.Zones:
        x, y = get_map_xy(zone)

        if zone == here:
            ring = COLOUR_HERE
            svg.append(f'<circle cx="{x}" cy="{y}" r="{ZONE_RADIUS + 7}" fill="none" '
                       f'stroke="{COLOUR_HERE}" stroke-width="2" stroke-opacity="0.6"/>')
        else:
            ring = COLOUR_TEXT

        svg.append(f'<circle cx="{x}" cy="{y}" r="{ZONE_RADIUS}" fill="#d9cfa6" stroke="{ring}" stroke-width="3"/>')

        if name_goes_above(zone):
            name_y = y - ZONE_RADIUS - 10
        else:
            name_y = y + ZONE_RADIUS + 18
        svg.append(f'<text x="{x}" y="{name_y}" text-anchor="middle" font-size="12"'
                   f' font-weight="bold" fill="{COLOUR_TEXT}" stroke="#38514f" stroke-width="4" '
                   f'paint-order="stroke">{database.Zones[zone]["short"].upper()}</text>')
        
    stops_in_zone = {}
    number = 1
    for step in route:
        zone = step.Ride.zone
        if zone not in stops_in_zone:
            stops_in_zone[zone] = 0
        x, y = get_map_xy(zone)
        x = x - ZONE_RADIUS + 6 + stops_in_zone[zone] * 18
        y = y + 2
        svg.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{COLOUR_GOLD}" stroke="#2a3d3b" stroke-width="2"/>')
        svg.append(f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-size="11" '
                   f'font-weight="bold" fill="#2a3d3b">{number}</text>')
        stops_in_zone[zone] += 1
        number += 1

    svg.append("</svg>")
    return "".join(svg)
