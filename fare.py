"""Address lookup, road routing, and fare estimation."""

import json
import math
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from config import FARE_PER_KM


class FareError(Exception):  # Reports address or routing lookup failures.
    pass


class FareCalculator:  # Calculates distance-based taxi fare estimates.

    PHOTON_URL = "https://photon.komoot.io/api/"
    OSRM_URL = "https://router.project-osrm.org/route/v1/driving"

    def __init__(self, rate_per_km=FARE_PER_KM):  # Sets fare rate and lookup caches.
        self.rate_per_km = rate_per_km
        self.location_cache = {}
        self.route_cache = {}
        self.last_lookup = 0.0

    def estimate(self, pickup, dropoff):  # Finds both addresses and prices routes.
        start = self._geocode(pickup)
        end = self._geocode(dropoff)
        route_key = (start, end)
        if route_key not in self.route_cache:
            self.route_cache[route_key] = self._route_distance(start, end)
        distance_km = round(self.route_cache[route_key] / 1000, 2)
        if distance_km <= 0:
            raise FareError("The route has no measurable driving distance.")
        fare = math.ceil(distance_km * self.rate_per_km)  # Rounds estimated fares upward.
        return {
            "distance_km": distance_km,
            "fare": fare,
            "rate_per_km": self.rate_per_km,
        }

    def _request_json(self, url):  # Fetches mapping-service JSON with timeout.
        request = Request(url, headers={"User-Agent": "SawariGoTaxiBooking/1.0 (educational desktop app)",
                                        "Accept": "application/json"})
        try:
            with urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            raise FareError("Location or routing service is unavailable. Check internet and retry.") from error

    def _geocode(self, address):  # Finds and caches Nepal coordinates.
        key = address.strip().casefold()
        if key in self.location_cache:
            return self.location_cache[key]

        wait = 1.05 - (time.monotonic() - self.last_lookup)
        if wait > 0:
            time.sleep(wait)
        query = address.strip()
        if "nepal" not in query.casefold():
            query += ", Nepal"
        params = urlencode({"q": query, "limit": 5, "lat": 27.7172, "lon": 85.3240, "lang": "en"})
        self.last_lookup = time.monotonic()
        data = self._request_json(self.PHOTON_URL + "?" + params)
        features = data.get("features", [])
        feature = next((item for item in features
                        if item.get("properties", {}).get("countrycode", "np").lower() == "np"), None)
        if feature is None:
            raise FareError("Could not find that Nepal location. Add a nearby landmark.")
        longitude, latitude = feature["geometry"]["coordinates"]
        location = (longitude, latitude)
        self.location_cache[key] = location
        return location

    def _route_distance(self, start, end):  # Requests route distance from OSRM.
        coordinates = f"{start[0]},{start[1]};{end[0]},{end[1]}"
        url = self.OSRM_URL + "/" + quote(coordinates, safe=";,") + "?overview=false&alternatives=false&steps=false"
        data = self._request_json(url)
        routes = data.get("routes", [])
        if data.get("code") != "Ok" or not routes:
            raise FareError("No driving route found. Check both entered locations.")
        return float(routes[0]["distance"])

