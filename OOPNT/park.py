# park.py
# The "backend" of the app, written WITHOUT classes (no OOP).
# Everything is stored in plain dictionaries and lists, and handled by
# plain functions. No Streamlit here, so it can be tested on its own:
#     python park.py
#
# The data shapes used everywhere:
#
#   place       - a dictionary: {"name", "zone", "category", "detail"}
#   ride        - a place dictionary with 4 more keys:
#                 {"tags", "indoor", "base_wait", "duration"}
#   graph       - a dictionary of dictionaries, e.g.
#                 graph["Hollywood"]["Jurassic Park"] = 13   (minutes)
#   park        - a dictionary: {"graph", "rides", "places"}
#   preferences - a dictionary: {"interests", "favourites",
#                                "avoid_water", "minutes_available"}
#   step        - one stop in a route, a dictionary:
#                 {"ride", "path", "walk", "wait", "score"}

import data


def get_wait_label(wait):
    """Turn a wait in minutes into the words short / medium / long."""
    if wait <= data.SHORT_WAIT:
        return "short"
    elif wait <= data.MEDIUM_WAIT:
        return "medium"
    else:
        return "long"


# ---------- Places and rides ----------

def make_place(name, zone, category, detail):
    """Return a dictionary for anything a visitor may look for."""
    return {"name": name, "zone": zone, "category": category, "detail": detail}


def make_ride(name, zone, tags, indoor, base_wait, duration):
    """Return a place dictionary that also has tags, a queue and a ride time."""
    ride = make_place(name, zone, "Rides", ", ".join(tags))
    ride["tags"] = tags
    ride["indoor"] = indoor
    ride["base_wait"] = base_wait
    ride["duration"] = duration
    return ride


def get_wait(ride, hour):
    """Return the queue time of a ride in minutes at the given hour."""
    # Busy hours have a bigger multiplier, so the wait gets longer.
    return round(ride["base_wait"] * data.CROWD_BY_HOUR[hour])


def is_open(ride, weather):
    """Outdoor rides close when it rains."""
    if weather == "Rainy" and not ride["indoor"]:
        return False
    return True


def suits_weather(ride, weather):
    """Return True if this ride is extra comfortable in this weather."""
    if weather == "Hot":
        return ride["indoor"] or "water" in ride["tags"]
    if weather == "Rainy":
        return ride["indoor"]
    return False


def count_matches(ride, interests):
    """Count how many of the visitor's interests this ride has."""
    count = 0
    for tag in interests:
        if tag in ride["tags"]:
            count += 1
    return count


# ---------- The park graph ----------

def add_zone(graph, zone):
    if zone not in graph:
        graph[zone] = {}


def add_path(graph, zone_a, zone_b, minutes):
    """Join two zones. Visitors can walk in both directions."""
    add_zone(graph, zone_a)
    add_zone(graph, zone_b)
    graph[zone_a][zone_b] = minutes
    graph[zone_b][zone_a] = minutes


def shortest_path(graph, start, end):
    """Return (minutes, [zones on the way]) for the quickest walk.

    This is Dijkstra's algorithm:
    1. Every zone starts "infinitely far", except the start (0 minutes).
    2. Take the nearest zone we have not finished yet.
    3. See if going through it makes any neighbour closer.
    4. Repeat until we reach the end.
    """
    minutes_to = {}
    came_from = {}
    for zone in graph:
        minutes_to[zone] = float("inf")
    minutes_to[start] = 0
    finished = []

    while len(finished) < len(graph):
        # Step 2: find the nearest unfinished zone.
        current = None
        for zone in graph:
            if zone not in finished:
                if current is None or minutes_to[zone] < minutes_to[current]:
                    current = zone
        if current == end or minutes_to[current] == float("inf"):
            break
        finished.append(current)

        # Step 3: update the neighbours of that zone.
        for neighbour in graph[current]:
            new_minutes = minutes_to[current] + graph[current][neighbour]
            if new_minutes < minutes_to[neighbour]:
                minutes_to[neighbour] = new_minutes
                came_from[neighbour] = current

    # Walk backwards from the end to rebuild the path.
    path = [end]
    while path[0] != start:
        path.insert(0, came_from[path[0]])
    return minutes_to[end], path


# ---------- The whole park ----------

def make_park():
    """Return the park dictionary: the graph, the rides and every place."""
    # Build the graph from the paths in data.py.
    graph = {}
    for zone in data.ZONES:
        add_zone(graph, zone)
    for zone_a, zone_b, minutes in data.PATHS:
        add_path(graph, zone_a, zone_b, minutes)

    rides = []
    for item in data.RIDES:
        rides.append(make_ride(item["name"], item["zone"], item["tags"],
                               item["indoor"], item["base_wait"], item["duration"]))
    places = list(rides)
    for item in data.PLACES:
        places.append(make_place(item["name"], item["zone"],
                                 item["category"], item["detail"]))
    return {"graph": graph, "rides": rides, "places": places}


def get_places(park, category):
    """Return every place in one category, e.g. "Food"."""
    matches = []
    for place in park["places"]:
        if place["category"] == category:
            matches.append(place)
    return matches


def search(park, text):
    """Return the places whose name, detail or zone contains the text."""
    text = text.lower().strip()
    matches = []
    for place in park["places"]:
        words = (place["name"] + " " + place["detail"] + " " + place["zone"]).lower()
        if text in words:
            matches.append(place)
    return matches


def find_ride(park, name):
    for ride in park["rides"]:
        if ride["name"] == name:
            return ride
    return None


def sort_by_walk(park, places, from_zone):
    """Return a list of (minutes, place), nearest first."""
    pairs = []
    for place in places:
        minutes, path = shortest_path(park["graph"], from_zone, place["zone"])
        pairs.append((minutes, place))

    def minutes_of(pair):
        return pair[0]

    return sorted(pairs, key=minutes_of)


# ---------- Survey answers and route steps ----------

def make_preferences(interests, favourites, avoid_water, minutes_available):
    """Return the visitor's answers to the route survey as a dictionary."""
    return {
        "interests": interests,                 # list of ride tags
        "favourites": favourites,               # list of ride names
        "avoid_water": avoid_water,             # True = skip rides that get you wet
        "minutes_available": minutes_available,
    }


def make_step(ride, path, walk, wait, score):
    """Return one stop in the route: walk there, queue, then ride."""
    return {"ride": ride, "path": path, "walk": walk, "wait": wait, "score": score}


def step_minutes(step):
    return step["walk"] + step["wait"] + step["ride"]["duration"]


# ---------- The Ride Route Recommender (RRR) ----------
# Every ride gets a score from the weights (normally data.SCORE_WEIGHTS),
# then the best-scoring ride that still fits in the time is picked, again
# and again.

def is_candidate(ride, preferences, weather):
    """Decide if a ride should be considered at all."""
    if not is_open(ride, weather):
        return False
    if preferences["avoid_water"] and "water" in ride["tags"]:
        return False
    # Keep must-do rides, rides matching an interest, and keep
    # everything if the visitor chose no interests.
    if ride["name"] in preferences["favourites"]:
        return True
    if len(preferences["interests"]) == 0:
        return True
    return count_matches(ride, preferences["interests"]) > 0


def score_ride(weights, ride, preferences, walk, wait, weather):
    """Return the score. A higher score is a better next ride."""
    score = 0
    if ride["name"] in preferences["favourites"]:
        score += weights["favourite"]
    score += weights["preference"] * count_matches(ride, preferences["interests"])
    if suits_weather(ride, weather):
        score += weights["weather"]
    # Time spent queueing and walking makes the score lower.
    score -= weights["queue"] * wait
    score -= weights["walk"] * walk
    return score


def rank_rides(park, weights, preferences, from_zone, hour, weather, done_names):
    """Return a step for every candidate ride, best score first."""
    options = []
    for ride in park["rides"]:
        if ride["name"] in done_names:
            continue
        if not is_candidate(ride, preferences, weather):
            continue
        walk, path = shortest_path(park["graph"], from_zone, ride["zone"])
        wait = get_wait(ride, hour)
        score = score_ride(weights, ride, preferences, walk, wait, weather)
        options.append(make_step(ride, path, walk, wait, score))

    def score_of(step):
        return step["score"]

    return sorted(options, key=score_of, reverse=True)


def recommend(park, weights, preferences, start_zone, hour, weather):
    """Build the route: a list of steps that fits the visitor's time."""
    # shortcut: waits use the starting hour for the whole route,
    # recompute per step if routes get longer than about an hour.
    route = []
    done_names = []
    minutes_used = 0
    current_zone = start_zone
    while True:
        ranked = rank_rides(park, weights, preferences, current_zone, hour,
                            weather, done_names)
        # Take the best-scoring ride that still fits in the time left.
        chosen = None
        for step in ranked:
            if minutes_used + step_minutes(step) <= preferences["minutes_available"]:
                chosen = step
                break
        if chosen is None:
            break   # nothing fits any more
        route.append(chosen)
        done_names.append(chosen["ride"]["name"])
        minutes_used += step_minutes(chosen)
        current_zone = chosen["ride"]["zone"]
    return route


def get_route_minutes(route):
    """Add up the time of every step in a route."""
    total = 0
    for step in route:
        total += step_minutes(step)
    return total


# ---------- Self-check ----------
# Run "python park.py" to test the logic without opening the web app.
if __name__ == "__main__":
    park = make_park()
    graph = park["graph"]
    weights = data.SCORE_WEIGHTS

    # Every place must be in a zone that exists.
    for place in park["places"]:
        assert place["zone"] in data.ZONES, place["name"]

    # 4 zones with 4 rides each.
    assert len(data.ZONES) == 4
    for zone in data.ZONES:
        assert len([ride for ride in park["rides"] if ride["zone"] == zone]) == 4, zone

    # Graph: every zone can be reached, and A->B takes as long as B->A.
    for zone_a in data.ZONES:
        for zone_b in data.ZONES:
            there, path = shortest_path(graph, zone_a, zone_b)
            back, path_back = shortest_path(graph, zone_b, zone_a)
            assert there == back and there < float("inf"), (zone_a, zone_b)
            assert path[0] == zone_a and path[-1] == zone_b
    assert shortest_path(graph, "Hollywood", "Hollywood") == (0, ["Hollywood"])
    # No direct path: the quickest way to Nintendo World is around the lagoon.
    assert shortest_path(graph, "Hollywood", "Super Nintendo World") == (
        17, ["Hollywood", "Wizarding World of Harry Potter", "Super Nintendo World"])

    # Rides: busier hour = longer wait, rain closes outdoor.
    mario = find_ride(park, "Mario Kart: Koopa's Challenge")
    dinosaur = find_ride(park, "The Flying Dinosaur")
    assert get_wait(mario, 11) == 90
    assert get_wait(mario, 13) == 117
    assert is_open(mario, "Rainy") and not is_open(dinosaur, "Rainy")
    assert get_wait_label(20) == "short" and get_wait_label(46) == "long"

    # Directory: categories, search and nearest-first sorting.
    assert len(get_places(park, "Rides")) == len(data.RIDES)
    assert len(get_places(park, "Emergency")) == 3
    assert search(park, "locker")[0]["category"] == "Services"
    nearest = sort_by_walk(park, search(park, "locker"), "Super Nintendo World")[0]
    assert nearest[1]["name"] == "Hogsmeade Lockers" and nearest[0] == 6

    # Route: fits the time, no ride twice, the must-do ride comes first.
    prefs = make_preferences(["thrill"], ["Dino Splash Rapids"], False, 240)
    route = recommend(park, weights, prefs, "Hollywood", 12, "Sunny")
    assert route[0]["ride"]["name"] == "Dino Splash Rapids"
    assert get_route_minutes(route) <= 240
    names = []
    for step in route:
        assert step["ride"]["name"] not in names
        names.append(step["ride"]["name"])
    assert "Wand Studio" not in names   # not a thrill ride

    # Rain: only indoor rides are suggested, so the route changes.
    rainy = recommend(park, weights, prefs, "Hollywood", 12, "Rainy")
    assert len(rainy) > 0
    for step in rainy:
        assert step["ride"]["indoor"]
    assert "Dino Splash Rapids" not in [step["ride"]["name"] for step in rainy]

    # Avoid water: no water rides, even a must-do one.
    dry = make_preferences(["thrill"], ["Dino Splash Rapids"], True, 240)
    for step in recommend(park, weights, dry, "Hollywood", 12, "Sunny"):
        assert "water" not in step["ride"]["tags"]

    # Weights matter: if walking costs a lot, the nearest ride wins.
    anything = make_preferences([], [], False, 240)
    normal_first = rank_rides(park, weights, anything, "Jurassic Park", 12, "Sunny", [])[0]
    lazy_weights = {"favourite": 100, "preference": 30, "weather": 20, "queue": 1, "walk": 50}
    lazy_first = rank_rides(park, lazy_weights, anything, "Jurassic Park", 12, "Sunny", [])[0]
    assert normal_first["ride"]["zone"] != "Jurassic Park"
    assert lazy_first["ride"]["zone"] == "Jurassic Park"

    # No time means an empty route.
    no_time = make_preferences([], [], False, 0)
    assert recommend(park, weights, no_time, "Hollywood", 12, "Sunny") == []

    print("All park checks passed.")
