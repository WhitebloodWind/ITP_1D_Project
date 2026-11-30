# assistant.py
# The park chatbot. No Streamlit here; test it with:  python assistant.py
#
# Simple keyword rules answer from the park data. No internet or API needed.

import database
import Backend

# Categories a keyword can point at: Rides plus every category in database.MiscPlaces.
CATEGORIES = ["Rides"] + sorted({p["category"] for p in database.MiscPlaces})

KEYWORDS = {
    "eat": "Food", "food": "Food", "hungry": "Food", "restaurant": "Food",
    "lunch": "Food", "dinner": "Food",
    "locker": "locker", "atm": "atm", "cash": "atm",
    "stroller": "stroller", "wheelchair": "wheelchair",
    "first aid": "Emergency", "hurt": "Emergency", "emergency": "Emergency",
    "lost": "Emergency", "injury": "Emergency",
}

# Words that are in many ride names, so they do not identify one ride.
COMMON_WORDS = ["ride", "park", "the", "and", "adventure", "flying"]


def mentions(question, word):
    return (" " + question).find(" " + word) != -1


def describe_route(route):
    lines = []
    number = 1
    for step in route:
        lines.append(f"{number}. {step.Ride.name} ({step.Ride.zone}): walk {step.Walk} min, "
                     f"queue {step.Wait} min, ride {step.Ride.duration} min")
        number += 1
    return "\n".join(lines)


def offline_reply(question, park, zone, hour, weather, preferences, route):
    question = question.lower()

    # Rule 1: looking for a kind of place -> the nearest ones.
    for keyword in KEYWORDS:
        if mentions(question, keyword):
            target = KEYWORDS[keyword]
            if target in CATEGORIES:
                matches = park.GetPlaces(target)
            else:
                matches = park.search(target)
            nearest = park.SortByWalk(matches, zone)[:3]
            lines = [f"Nearest to you in {zone}:"]
            for minutes, place in nearest:
                lines.append(f"- {place.name} ({place.zone}), {minutes} min walk")
            return "\n".join(lines)

    # Rule 2: asking about the route.
    if mentions(question, "route") or mentions(question, "plan") or mentions(question, "next"):
        if preferences is None:
            return "Open the Route tab and answer the short survey, then I can suggest a route."
        if len(route) == 0:
            return "No ride fits your time right now. Try more time in the Route tab."
        return "Your suggested route:\n" + describe_route(route)

    # Rule 3: a ride is named -> its queue right now.
    lines = []
    for ride in park.rides:
        for word in ride.name.lower().replace("-", " ").replace(":", " ").split():
            if len(word) >= 4 and word not in COMMON_WORDS and word in question:
                if ride.IsOpen(weather):
                    lines.append(f"- {ride.name} ({ride.zone}): "
                                 f"{ride.GetWaiting(hour)} min queue")
                else:
                    lines.append(f"- {ride.name}: closed because of the rain")
                break
    if len(lines) > 0:
        return f"At {hour}:00:\n" + "\n".join(lines)

    # Rule 4: weather.
    if mentions(question, "weather") or mentions(question, "rain") or mentions(question, "hot"):
        if weather == "Rainy":
            return "It is rainy, so outdoor rides are closed. Indoor rides are still open."
        if weather == "Hot":
            return "It is hot, so I favour indoor and water rides in your route."
        return "It is sunny. All rides are open."

    # Rule 5: queues in general -> the three shortest open queues.
    if mentions(question, "wait") or mentions(question, "queue") or mentions(question, "short"):
        open_rides = []
        for ride in park.rides:
            if ride.IsOpen(weather):
                open_rides.append(ride)

        def wait_of(ride):
            return ride.GetWaiting(hour)

        lines = [f"Shortest queues at {hour}:00:"]
        for ride in sorted(open_rides, key=wait_of)[:3]:
            lines.append(f"- {ride.name} ({ride.zone}): {wait_of(ride)} min")
        return "\n".join(lines)

    return ("I can help you find food, lockers or first aid, "
            "tell you the queue of a ride, or explain your route.")


def get_reply(question, park, zone, hour, weather, preferences, route):
    answer = offline_reply(question, park, zone, hour, weather, preferences, route)
    return answer, "offline"