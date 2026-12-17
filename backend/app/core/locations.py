"""Supported cities with approximate centre coordinates.

An offline gazetteer: proximity scoring (Phase 4) needs coordinates, and a built-in list
keeps the project free of paid geocoding APIs. Coordinates are approximate city centres.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    name: str
    state: str
    latitude: float
    longitude: float


_CITIES = [
    City("Shimla", "Himachal Pradesh", 31.1048, 77.1734),
    City("Manali", "Himachal Pradesh", 32.2432, 77.1892),
    City("Dharamshala", "Himachal Pradesh", 32.2190, 76.3234),
    City("Srinagar", "Jammu and Kashmir", 34.0837, 74.7973),
    City("Jammu", "Jammu and Kashmir", 32.7266, 74.8570),
    City("Leh", "Ladakh", 34.1526, 77.5771),
    City("Dehradun", "Uttarakhand", 30.3165, 78.0322),
    City("Mussoorie", "Uttarakhand", 30.4598, 78.0664),
    City("Nainital", "Uttarakhand", 29.3803, 79.4636),
    City("Chandigarh", "Chandigarh", 30.7333, 76.7794),
    City("Delhi", "Delhi", 28.6139, 77.2090),
    City("Lucknow", "Uttar Pradesh", 26.8467, 80.9462),
    City("Jaipur", "Rajasthan", 26.9124, 75.7873),
    City("Gangtok", "Sikkim", 27.3389, 88.6065),
    City("Darjeeling", "West Bengal", 27.0410, 88.2663),
    City("Shillong", "Meghalaya", 25.5788, 91.8933),
]

CITIES: dict[str, City] = {city.name.lower(): city for city in _CITIES}


def get_city(name: str | None) -> City | None:
    """Case-insensitive lookup; returns None for unsupported cities."""
    if not name:
        return None
    return CITIES.get(name.strip().lower())


def all_cities() -> list[City]:
    return sorted(_CITIES, key=lambda city: city.name)
