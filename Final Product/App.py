# App.py
# The Streamlit web app (user interface only), designed for a phone screen.
# Run it with:  streamlit run App.py
#
# Problem: the park is huge, so visitors find it hard to plan and navigate.
# Section 1 (Map)   - an interactive map that works like a directory.
# Section 2 (Route) - a short survey, then a suggested route of rides.
# The chat button in the corner opens the park assistant.

import streamlit as st

import Assistant
import Information
import MapView
from Backend import (Park, Preferences, RouteRecommender,
                     GetRouteMinutes, WaitingTime)

st.set_page_config(page_title=Information.ParkName, page_icon="🎢", layout="centered")

# Make the page as narrow as a phone, even on a laptop screen.
st.markdown("""
<style>
@import url("https://fonts.googleapis.com/css2?family=Rajdhani:wght@600;700&display=swap");
.block-container, [data-testid="stBottomBlockContainer"] {
    max-width: 480px;
    padding-left: 0.9rem;
    padding-right: 0.9rem;
}
.block-container { padding-top: 3.2rem; }

/* The round chat icon (button w key="chat_open") floats in the bottom right corner of the page.
Tapping it opens the chat. */
.block-container { padding-bottom: 5rem; }
.st-key-chat_open {
    position: fixed; bottom: 1.2rem; z-index: 100; width: auto !important;
    right: max(1rem, calc(50% - 240px + 1rem));
}
.st-key-chat_open button {
    width: 3.4rem; height: 3.4rem; min-height: 0; padding: 0;
    border-radius: 50%; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
}


/* Game-style title lettering. */
h3 {
    font-family: "Rajdhani", "Segoe UI", sans-serif !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
/* The map gets a thin gold frame and a soft glow. */
[data-testid="stImage"] img {
    border-radius: 14px;
    box-shadow: 0 0 0 1px rgba(232, 198, 106, 0.4), 0 12px 40px rgba(111, 227, 225, 0.14);
}
</style>
""", unsafe_allow_html=True)

WAIT_ICONS = {"short": "🟢", "medium": "🟡", "long": "🔴"}

# Backend's Place objects only keep ride tags in .info, so the shop / service
# descriptions are looked up from Information.Places by name.
PLACE_DETAILS = {}
for item in Information.Places:
    PLACE_DETAILS[item["name"]] = item["detail"]

# The park objects (see Backend.py).
park = Park()
recommender = RouteRecommender(park, Information.ScoreWeights)

# st.session_state remembers values while the visitor taps around.
DEFAULTS = {
    "view": "Map",                            # which section is open
    "category": "Rides",                      # which directory category is open
    "zone": Information.EntranceZone,         # where the visitor is
    "hour": Information.DefaultHour,          # what time it is
    "weather": Information.WeatherOptions[0],
    "preferences": None,                      # survey answers (None = not answered yet)
    "messages": [],                           # chat history
}
for key in DEFAULTS:
    if key not in st.session_state:
        st.session_state[key] = DEFAULTS[key]


def add_icon(category):
    return Information.CategoryIcons[category] + " " + category


def get_detail(place):
    """Ride tags for rides, the description from Information.py for everything else."""
    if place.info != "":
        return place.info
    return PLACE_DETAILS.get(place.name, "")


def show_header():
    st.markdown("### 🎢 SUTD Universe Guide")


def show_conditions():
    """Where the visitor is, the time and the weather. Used by both sections."""
    zone = st.session_state["zone"]
    hour = st.session_state["hour"]
    weather = st.session_state["weather"]
    with st.expander(f"📍 {zone} · {hour}:00 · {weather}"):
        # key= links each widget to the value in st.session_state.
        st.selectbox("I am at", list(Information.Zones.keys()), key="zone")
        st.select_slider("Time of day (hour)", list(Information.CrowdByHour.keys()), key="hour")
        st.radio("Weather", Information.WeatherOptions, key="weather", horizontal=True)


def show_map_section():
    """Section 1: the interactive map and directory."""
    zone = st.session_state["zone"]
    hour = st.session_state["hour"]
    weather = st.session_state["weather"]
    search_text = st.text_input("Search", placeholder="🔍 Search rides, food...",
                                label_visibility="collapsed")
    category = st.pills("Category", list(Information.CategoryIcons.keys()), key="category",
                        format_func=add_icon, label_visibility="collapsed")

    # Typing in the search box searches everything; otherwise show one category.
    if search_text.strip() != "":
        matches = park.search(search_text)
    elif category is None:
        matches = park.places
    else:
        matches = park.GetPlaces(category)
    nearest_first = park.SortByWalk(matches, zone)

    # For every zone with a match, remember its icon and count the matches.
    match_icons = {}
    for minutes, place in nearest_first:
        if place.zone not in match_icons:
            match_icons[place.zone] = [Information.CategoryIcons[place.category], 0]
        match_icons[place.zone][1] += 1
    st.image(MapView.build_map_svg(zone, match_icons, []), width="stretch")
    st.caption("Cyan rings: you are here")

    if len(nearest_first) == 0:
        st.warning("Nothing found. Try another word.")
    # The results scroll inside their own box, so the map stays on screen.
    with st.container(height=340):
        for minutes, place in nearest_first:
            with st.container(border=True):
                st.markdown(f"{Information.CategoryIcons[place.category]} **{place.name}**")
                caption = f"{place.zone} · {minutes} min walk"
                detail = get_detail(place)
                if detail != "":
                    caption += f" · {detail}"
                st.caption(caption)
                # Rides also show their queue right now.
                if place.category == "Rides":
                    if place.IsOpen(weather):
                        wait = place.GetWaiting(hour)
                        st.caption(f"{WAIT_ICONS[WaitingTime(wait)]} {wait} min queue at {hour}:00")
                    else:
                        st.caption("⛔ Closed because of the rain")


def show_survey():
    """Ask the visitor's preferences. The answers are saved in session_state."""
    st.markdown("**Tell us about your visit**")
    ride_names = []
    for ride in park.rides:
        ride_names.append(ride.name)

    # Inside a form, nothing reruns until the button is pressed.
    with st.form("survey"):
        interests = st.pills("What do you enjoy?", Information.RideTags, selection_mode="multi")
        favourites = st.multiselect("Must-do rides", ride_names)
        minutes_available = st.slider("Time you have (minutes)", 30, 480, 180, step=15)
        avoid_water = st.toggle("I don't want to get wet")
        submitted = st.form_submit_button("Suggest my route", type="primary", width="stretch")
    if submitted:
        if interests is None:
            interests = []
        st.session_state["preferences"] = Preferences(
            interests, favourites, avoid_water, minutes_available)
        st.rerun()


def show_route_section(route):
    """Section 2: the survey first, then the suggested route."""
    preferences = st.session_state["preferences"]
    if preferences is None:
        show_survey()
        return

    zone = st.session_state["zone"]
    hour = st.session_state["hour"]
    weather = st.session_state["weather"]

    if len(route) == 0:
        st.warning("No ride fits. Try more time, other interests or another hour.")
    else:
        st.success(f"{len(route)} ride(s) in {GetRouteMinutes(route)} of your "
                   f"{preferences.MinutesAvailable} minutes")
        st.image(MapView.build_map_svg(zone, {}, route), width="stretch")
        st.caption(f"Cyan rings: start · Gold: your route, in order · "
                   f"based on {hour}:00, {weather.lower()} weather")

    number = 1
    for step in route:
        with st.container(border=True):
            st.markdown(f"**{number}. {step.Ride.name}**")
            if step.Walk == 0:
                walk_text = "you are already here"
            else:
                walk_text = f"walk {step.Walk} min: " + " → ".join(step.Path)
            st.caption(f"🚶 {walk_text}")
            st.caption(f"{WAIT_ICONS[WaitingTime(step.Wait)]} queue {step.Wait} min · "
                       f"🎢 ride {step.Ride.duration} min")
        number += 1

    # Explain every must-do ride that is not in the route.
    planned_names = []
    for step in route:
        planned_names.append(step.Ride.name)
    for name in preferences.Favourites:
        if name not in planned_names:
            ride = park.FindRide(name)
            if not ride.IsOpen(weather):
                st.warning(f"{name} is closed because of the rain.")
            elif preferences.AvoidWater and "water" in ride.tags:
                st.warning(f"{name} is skipped because you may get wet.")
            else:
                st.warning(f"Not enough time for {name}.")

    if st.button("Retake survey", width="stretch"):
        st.session_state["preferences"] = None
        st.rerun()


@st.dialog("💬 Park assistant")
def show_chat(route):
    """The chat pop-up: the conversation so far, then a box to ask a question."""
    history = st.container(height=320)
    question = st.chat_input("Ask the park assistant")
    if question:
        answer, source = Assistant.get_reply(
            question, st.session_state["messages"], park, st.session_state["zone"],
            st.session_state["hour"], st.session_state["weather"],
            st.session_state["preferences"], route)
        st.session_state["messages"].append({"role": "user", "content": question})
        st.session_state["messages"].append({"role": "assistant", "content": answer})

    with history:
        if len(st.session_state["messages"]) == 0:
            st.caption("Ask a question to begin.")
        for message in st.session_state["messages"]:
            st.chat_message(message["role"]).write(message["content"])
    st.caption("Offline helper: answers come from simple keyword rules.")


# ---------- Main page ----------
show_header()
# The Map / Route switch under the title.
st.segmented_control("Section", ["Map", "Route"], key="view",
                     label_visibility="collapsed", width="stretch")
show_conditions()

# Work out the route here so that the chatbot can also talk about it.
route = []
if st.session_state["preferences"] is not None:
    route = recommender.Recommend(st.session_state["preferences"], st.session_state["zone"],
                                  st.session_state["hour"], st.session_state["weather"])
    # Recommend returns the text "Park is closed" instead of a list for an hour
    # that is not in CrowdByHour.
    if isinstance(route, str):
        route = []

if st.session_state["view"] == "Route":
    show_route_section(route)
else:
    show_map_section()

if st.button(":material/chat_bubble_outline:", key="chat_open",
             help="Ask the park assistant"):
    show_chat(route)
