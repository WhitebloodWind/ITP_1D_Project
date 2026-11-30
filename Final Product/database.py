# database.py
# All the park data lives here. Numbers are made up for this project, not official USJ data.

ParkName = "Universal Studios Japan"
EntranceZone = "Hollywood"

CategoryIcons = {
    "Rides": "🎢", "Food": "🍴", "Services": "🛎️", "Emergency": "🚑",
}

# Zone -> map position (y grows towards the back) and the short label shown on the map.
Zones = {
    "Hollywood":                       {"x": 0,   "y": 0,   "short": "Hollywood"},
    "Jurassic Park":                   {"x": 4,   "y": 3,   "short": "Jurassic Park"},
    "Wizarding World of Harry Potter": {"x": 0.6, "y": 3.4, "short": "Wizarding World"},
    "Super Nintendo World":            {"x": 2.4, "y": 4.4, "short": "Nintendo World"},
}

# (Zone A, Zone B, walking minutes). Two-way. Lagoon in the middle, so not every pair is joined.
Paths = [
    ("Hollywood", "Jurassic Park", 13),
    ("Hollywood", "Wizarding World of Harry Potter", 11),
    ("Jurassic Park", "Super Nintendo World", 7),
    ("Wizarding World of Harry Potter", "Super Nintendo World", 6),
]

# Hour (24h clock) -> waiting multiplier. Wait = BaseWait x multiplier.
CrowdByHour = {
    9: 0.5, 10: 0.8, 11: 1.0, 12: 1.2, 13: 1.3, 14: 1.3,
    15: 1.2, 16: 1.0, 17: 0.9, 18: 0.7, 19: 0.5, 20: 0.4,
}

# tags: survey interests | indoor: under a roof | BaseWait / duration: minutes
Rides = [
    {"name": "Mario Kart: Koopa's Challenge", "zone": "Super Nintendo World",
     "tags": ["family"], "indoor": True, "BaseWait": 90, "duration": 5},
    {"name": "Yoshi's Adventure", "zone": "Super Nintendo World",
     "tags": ["kids", "family"], "indoor": False, "BaseWait": 60, "duration": 5},
    {"name": "Mine Cart Madness", "zone": "Super Nintendo World",
     "tags": ["thrill"], "indoor": False, "BaseWait": 80, "duration": 4},
    {"name": "Power-Up Band Key Challenge", "zone": "Super Nintendo World",
     "tags": ["kids", "family"], "indoor": False, "BaseWait": 30, "duration": 10},
    {"name": "Harry Potter and the Forbidden Journey", "zone": "Wizarding World of Harry Potter",
     "tags": ["thrill"], "indoor": True, "BaseWait": 80, "duration": 5},
    {"name": "Flight of the Hippogriff", "zone": "Wizarding World of Harry Potter",
     "tags": ["family"], "indoor": False, "BaseWait": 50, "duration": 2},
    {"name": "Hogwarts Castle Tour", "zone": "Wizarding World of Harry Potter",
     "tags": ["family", "kids"], "indoor": True, "BaseWait": 10, "duration": 15},
    {"name": "Wand Studio", "zone": "Wizarding World of Harry Potter",
     "tags": ["kids"], "indoor": True, "BaseWait": 15, "duration": 10},
    {"name": "The Flying Dinosaur", "zone": "Jurassic Park",
     "tags": ["thrill"], "indoor": False, "BaseWait": 75, "duration": 3},
    {"name": "Jurassic Park - The Ride", "zone": "Jurassic Park",
     "tags": ["thrill", "water"], "indoor": False, "BaseWait": 45, "duration": 7},
    {"name": "Raptor Encounter", "zone": "Jurassic Park",
     "tags": ["kids", "family"], "indoor": False, "BaseWait": 25, "duration": 10},
    {"name": "Dino Splash Rapids", "zone": "Jurassic Park",
     "tags": ["family", "water"], "indoor": False, "BaseWait": 35, "duration": 7},
    {"name": "Hollywood Dream - The Ride", "zone": "Hollywood",
     "tags": ["thrill"], "indoor": False, "BaseWait": 60, "duration": 3},
    {"name": "Space Fantasy - The Ride", "zone": "Hollywood",
     "tags": ["thrill"], "indoor": True, "BaseWait": 40, "duration": 5},
    {"name": "Sesame Street 4-D Movie Magic", "zone": "Hollywood",
     "tags": ["kids", "family"], "indoor": True, "BaseWait": 20, "duration": 20},
    {"name": "Minion Movie Coaster", "zone": "Hollywood",
     "tags": ["family"], "indoor": True, "BaseWait": 50, "duration": 5},
]

# Non-ride places in the directory.
MiscPlaces = [
    {"name": "Kinopio's Cafe", "zone": "Super Nintendo World", "category": "Food", "detail": "Themed cafe"},
    {"name": "Three Broomsticks", "zone": "Wizarding World of Harry Potter", "category": "Food", "detail": "British"},
    {"name": "Discovery Restaurant", "zone": "Jurassic Park", "category": "Food", "detail": "Western"},
    {"name": "Mel's Drive-In", "zone": "Hollywood", "category": "Food", "detail": "Burgers"},
    {"name": "Guest Services", "zone": "Hollywood", "category": "Services", "detail": "Tickets, questions, lost and found"},
    {"name": "Stroller & Wheelchair Rental", "zone": "Hollywood", "category": "Services", "detail": "Rental counter"},
    {"name": "Entrance Lockers", "zone": "Hollywood", "category": "Services", "detail": "Coin lockers"},
    {"name": "Hogsmeade Lockers", "zone": "Wizarding World of Harry Potter", "category": "Services", "detail": "Coin lockers"},
    {"name": "ATM", "zone": "Hollywood", "category": "Services", "detail": "Cash machine"},
    {"name": "First Aid Centre", "zone": "Hollywood", "category": "Emergency", "detail": "Nurse on duty"},
    {"name": "First Aid Post", "zone": "Jurassic Park", "category": "Emergency", "detail": "Basic first aid"},
    {"name": "Security Office", "zone": "Hollywood", "category": "Emergency", "detail": "Lost child, security"},
]

# Route recommender: factor -> weight. Score = wanted things (added) - time cost (subtracted).
GraphWeights = {
    "favourite": 100,    # on the visitor's must-do list
    "preference": 30,    # per matching survey interest
    "weather": 20,       # comfortable in today's weather
    "queue": 1,          # per queue minute (subtracted)
    "walk": 5,           # per walking minute (subtracted); high so the route finishes a zone before leaving it
}

ShortWait = 15
MediumWait = 30


# Hour used when the visitor doesn't pick one (must be a key of CrowdByHour).
DefaultHour = 12

# In rain, outdoor rides are closed. On a hot day, indoor and water rides get a score bonus.
WeatherOptions = ["Sunny", "Hot", "Rainy"]

# Interests the survey can match against a ride's tags.
RideTags = ["thrill", "family", "kids", "water"]
