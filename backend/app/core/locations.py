"""Supported cities with approximate centre coordinates, elevations and typical winter lows.

An offline gazetteer: proximity scoring needs coordinates and priority analysis needs a
sense of how cold a place gets, and a built-in list keeps the project free of paid
geocoding APIs. Coordinates are approximate city centres and `elevation_m` an approximate
elevation in metres. `winter_low_c` is an approximate typical January night-time low in
degrees Celsius: the reference used when there is no forecast, and the "normal" that the
Cold-Wave Radar compares forecasts with (see app/ai/coldwave.py).
"""

from dataclasses import dataclass

# IMD applies different cold-wave thresholds to hilly regions and plains but publishes no
# elevation cut-off; WinterCare treats cities at 1,000 m or higher as hilly.
HILL_ELEVATION_M = 1000


@dataclass(frozen=True)
class City:
    name: str
    state: str
    latitude: float
    longitude: float
    elevation_m: int
    winter_low_c: int

    @property
    def hilly(self) -> bool:
        return self.elevation_m >= HILL_ELEVATION_M


_CITIES = [
    City("Shimla", "Himachal Pradesh", 31.1048, 77.1734, 2276, 2),
    City("Manali", "Himachal Pradesh", 32.2432, 77.1892, 2050, -3),
    City("Dharamshala", "Himachal Pradesh", 32.2190, 76.3234, 1457, 5),
    City("Srinagar", "Jammu and Kashmir", 34.0837, 74.7973, 1585, -2),
    City("Jammu", "Jammu and Kashmir", 32.7266, 74.8570, 327, 8),
    City("Leh", "Ladakh", 34.1526, 77.5771, 3500, -14),
    City("Dehradun", "Uttarakhand", 30.3165, 78.0322, 640, 5),
    City("Mussoorie", "Uttarakhand", 30.4598, 78.0664, 2005, 2),
    City("Nainital", "Uttarakhand", 29.3803, 79.4636, 2084, 2),
    City("Chandigarh", "Chandigarh", 30.7333, 76.7794, 321, 6),
    City("Delhi", "Delhi", 28.6139, 77.2090, 216, 7),
    City("Lucknow", "Uttar Pradesh", 26.8467, 80.9462, 123, 7),
    City("Jaipur", "Rajasthan", 26.9124, 75.7873, 431, 8),
    City("Gangtok", "Sikkim", 27.3389, 88.6065, 1650, 4),
    City("Darjeeling", "West Bengal", 27.0410, 88.2663, 2045, 3),
    City("Shillong", "Meghalaya", 25.5788, 91.8933, 1525, 4),
]

CITIES: dict[str, City] = {city.name.lower(): city for city in _CITIES}


def get_city(name: str | None) -> City | None:
    """Case-insensitive lookup; returns None for unsupported cities."""
    if not name:
        return None
    return CITIES.get(name.strip().lower())


def all_cities() -> list[City]:
    return sorted(_CITIES, key=lambda city: city.name)
