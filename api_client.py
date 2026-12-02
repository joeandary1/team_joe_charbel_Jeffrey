import requests
import time
import math


# ==========================================
# API CONFIGURATION
# ==========================================

TIMEOUT = 60

OVERPASS_URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"


# Identify our application to OpenStreetMap
HEADERS = {
    "User-Agent": "LebTrails/1.0 (student project; contact: joeendary@gmail.com)"
}

# ==========================================
# CACHE STORAGE
# ==========================================

# Trail list cache
_trails_cache = None
_trails_cache_time = 0

# Individual trail cache
_trail_details_cache = {}

# Weather cache
_weather_cache = {}

# ==========================================
# GET ALL HIKING TRAILS IN LEBANON
# ==========================================

# ==========================================
# GET ALL HIKING TRAILS IN LEBANON
# ==========================================

def list_trails():

    global _trails_cache
    global _trails_cache_time

    # Check if cached data is still valid (24 hours)
    if (
        _trails_cache is not None
        and time.time() - _trails_cache_time < 86400
    ):
        return _trails_cache

    query = """
    [out:json][timeout:45];

    area["ISO3166-1"="LB"]->.lb;

    relation["route"="hiking"](area.lb);

    out tags center;
    """

    try:

        response = requests.post(
            OVERPASS_URL,
            data={"data": query},
            headers=HEADERS,
            timeout=TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        trails = []

        for element in data.get("elements", []):

            # Ignore count results and non-relations
            if element.get("type") != "relation":
                continue

            tags = element.get("tags", {})
            center = element.get("center", {})

            trail = {
                "id": str(element["id"]),

                "name": (
                    tags.get("name")
                    or tags.get("name:en")
                    or tags.get("name:ar")
                    or "Unnamed Trail"
                ),

                "center_lat": center.get("lat"),
                "center_lon": center.get("lon"),

                "distance_tag": tags.get("distance"),
                "sac_scale": tags.get("sac_scale"),
                "from": tags.get("from"),
                "to": tags.get("to"),
                "description": tags.get("description")
            }

            trails.append(trail)

        # Update cache only after successful retrieval
        _trails_cache = trails
        _trails_cache_time = time.time()

        return trails

    except (
        requests.RequestException,
        ValueError,
        KeyError
    ) as error:

        print("Overpass trail list error:", error)

        if _trails_cache is not None:
            return _trails_cache

        return []

# ==========================================
# CALCULATE DISTANCE BETWEEN TWO POINTS
# ==========================================

def haversine(lat1, lon1, lat2, lon2):

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c

# ==========================================
# GET TRAIL GEOMETRY FROM OVERPASS
# ==========================================

def get_trail_geometry(trail_id):

    query = f"""
    [out:json][timeout:25];

    relation({int(trail_id)});

    out geom;
    """

    try:

        response = requests.post(
    OVERPASS_URL,
    data={"data": query},
    headers=HEADERS,
    timeout=TIMEOUT
)

        response.raise_for_status()

        data = response.json()

        elements = data.get("elements", [])

        if not elements:
            return None

        relation = elements[0]

        segments = []

        for member in relation.get("members", []):

            if member.get("type") != "way":
                continue

            geometry = member.get("geometry", [])

            points = []

            for point in geometry:

                points.append({
                    "lat": point["lat"],
                    "lon": point["lon"]
                })

            if len(points) >= 2:
                segments.append(points)

        if not segments:
            return None

        return segments

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ) as error:

        print("Trail geometry error:", error)

        return None

# ==========================================
# CALCULATE COMPLETE TRAIL DISTANCE
# ==========================================

def calculate_distance(segments):

    total_distance = 0

    for segment in segments:

        for i in range(len(segment) - 1):

            point1 = segment[i]
            point2 = segment[i + 1]

            distance = haversine(
                point1["lat"],
                point1["lon"],
                point2["lat"],
                point2["lon"]
            )

            total_distance += distance

    return round(total_distance, 2)

# ==========================================
# SELECT POINTS FOR ELEVATION
# ==========================================

def sample_coordinates(segments, max_points=50):

    all_points = []

    for segment in segments:
        all_points.extend(segment)

    if len(all_points) <= max_points:
        return all_points

    step = (len(all_points) - 1) / (max_points - 1)

    sampled = []

    for i in range(max_points):

        index = round(i * step)

        sampled.append(all_points[index])

    return sampled

# ==========================================
# GET ELEVATION FROM OPEN-METEO
# ==========================================

def get_elevations(points):

    if not points:
        return None

    latitudes = ",".join(
        str(point["lat"]) for point in points
    )

    longitudes = ",".join(
        str(point["lon"]) for point in points
    )

    try:

        response = requests.get(
            ELEVATION_URL,
            params={
                "latitude": latitudes,
                "longitude": longitudes
            },
            timeout=TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        elevations = data.get("elevation")

        if not elevations:
            return None

        if len(elevations) != len(points):
            return None

        if any(value is None for value in elevations):
            return None

        return elevations

    except (
        requests.RequestException,
        ValueError,
        TypeError
    ) as error:

        print("Elevation API error:", error)

        return None



# ==========================================
# CALCULATE ELEVATION GAIN
# ==========================================

def calculate_elevation_gain(elevations):

    if not elevations or len(elevations) < 2:
        return None

    total_gain = 0

    for i in range(len(elevations) - 1):

        difference = elevations[i + 1] - elevations[i]

        if difference > 0:
            total_gain += difference

    return round(total_gain)

# ==========================================
# GET COMPLETE TRAIL INFORMATION
# ==========================================

def get_trail(trail_id):

    trail_id = str(trail_id)

    if not trail_id.isdigit():
        return None

    # Check cache
    cached = _trail_details_cache.get(trail_id)

    if cached:

        if time.time() - cached["time"] < 86400:
            return cached["data"]

    try:

        # Get trail geometry
        segments = get_trail_geometry(trail_id)

        if not segments:
            return None

        # Calculate distance
        distance = calculate_distance(segments)

        # Sample coordinates
        points = sample_coordinates(segments)

        # Get elevation
        elevations = get_elevations(points)

        # Calculate elevation gain
        elevation_gain = calculate_elevation_gain(elevations)

        # Calculate estimated duration
        duration = None

        if elevation_gain is not None:
            duration = round(
                distance / 5 + elevation_gain / 600,
                2
            )

        # Calculate difficulty
        difficulty = None

        if elevation_gain is not None:

            effort = distance + elevation_gain / 100

            if effort < 8:
                difficulty = "Easy"

            elif effort <= 16:
                difficulty = "Moderate"

            else:
                difficulty = "Hard"

        # Get center from trail list if available
        trail_summary = next(
            (
                trail for trail in list_trails()
                if trail["id"] == trail_id
            ),
            None
        )

        if trail_summary:
            center_lat = trail_summary["center_lat"]
            center_lon = trail_summary["center_lon"]
            name = trail_summary["name"]

        else:

            first_point = segments[0][0]

            center_lat = first_point["lat"]
            center_lon = first_point["lon"]

            name = "Hiking Trail"

        trail = {

            "id": trail_id,

            "name": name,

            "center_lat": center_lat,

            "center_lon": center_lon,

            "geometry": segments,

            "distance_km": distance,

            "elevation_gain": elevation_gain,

            "duration_hours": duration,

            "difficulty": difficulty

        }

        # Save in cache
        _trail_details_cache[trail_id] = {
            "data": trail,
            "time": time.time()
        }

        return trail

    except Exception as error:

        print("Get trail error:", error)

        return None



# ==========================================
# GET WEATHER FOR A TRAIL
# ==========================================

def get_weather(lat, lon):

    if lat is None or lon is None:
        return None

    try:

        lat = float(lat)
        lon = float(lon)

        if not (-90 <= lat <= 90):
            return None

        if not (-180 <= lon <= 180):
            return None

    except (TypeError, ValueError):
        return None

    cache_key = (round(lat, 4), round(lon, 4))

    # Check cache
    cached = _weather_cache.get(cache_key)

    if cached:

        if time.time() - cached["time"] < 900:
            return cached["data"]

    try:

        response = requests.get(

            OPEN_METEO_URL,

            params={

                "latitude": lat,

                "longitude": lon,

                "current": (
                    "temperature_2m,"
                    "apparent_temperature,"
                    "precipitation,"
                    "wind_speed_10m,"
                    "weather_code"
                ),

                "daily": (
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max,"
                    "sunrise,"
                    "sunset"
                ),

                "forecast_days": 7,

                "timezone": "Asia/Beirut"

            },

            timeout=TIMEOUT

        )

        response.raise_for_status()

        weather = response.json()

        result = {

            "current": weather.get("current"),

            "daily": weather.get("daily"),

            "timezone": weather.get("timezone"),

            "units": {

                "current": weather.get("current_units"),

                "daily": weather.get("daily_units")

            }

        }

        if not result["current"] or not result["daily"]:
            return None

        # Save in cache
        _weather_cache[cache_key] = {

            "data": result,

            "time": time.time()

        }

        return result

    except (
        requests.RequestException,
        ValueError,
        TypeError
    ) as error:

        print("Weather API error:", error)

        return None

    # ==========================================================
# LEBTRAILS - LOCAL TRAIL CATALOGUE
# ==========================================================

import json
import os


# JSON FILE LOCATIONS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TRAILS_FILE = os.path.join(
    BASE_DIR,
    "lebanon_trails_final.json"
)

GEOMETRY_FILE = os.path.join(
    BASE_DIR,
    "trails_geometry.json"
)


# CACHE

_catalogue_cache = None


# Card and page photos (paths inside static/). Trails are given these in
# catalogue order and the list repeats; the first 4 match the homepage cards.
TRAIL_PHOTOS = [
    "featured-trails/limestone-ridge.webp", "featured-trails/cedar-forest.webp",
    "featured-trails/terraced-valley.webp", "featured-trails/sunset-cliffs.webp",
    "featured-trails/qadisha-valley.webp", "trail-photos/lebanon-2560.webp",
    "featured-trails/bcharre-cedars.webp", "trail-photos/ridge-2560.webp",
    "featured-trails/akkar-mountains.webp", "trail-photos/sunset-2560.webp",
    "trail-photos/sunrise-2560.webp", "trail-photos/lake-2560.webp",
    "trail-photos/friends-2560.webp",
]


# ==========================================================
# LOAD TRAILS
# ==========================================================

def load_trail_catalogue():

    global _catalogue_cache

    if _catalogue_cache is not None:
        return _catalogue_cache

    try:

        with open(
            TRAILS_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            trails = json.load(file)


        with open(
            GEOMETRY_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            geometries = json.load(file)


        catalogue = []

        for index, trail in enumerate(trails):

            trail_id = str(trail["id"])

            geometry = geometries.get(
                trail_id,
                {}
            )

            trail_data = {

                **trail,

                "id": trail_id,

                "photo": TRAIL_PHOTOS[index % len(TRAIL_PHOTOS)],

                "geometry": geometry.get(
                    "segments",
                    []
                )

            }

            catalogue.append(trail_data)


        _catalogue_cache = catalogue

        print(
            "LebTrails catalogue loaded:",
            len(catalogue),
            "trails"
        )

        return catalogue


    except (OSError, json.JSONDecodeError, KeyError) as error:

        print("Trail catalogue loading error:", error)

        return []


# ==========================================================
# GET ALL TRAILS
# ==========================================================

def get_catalog_trails():

    return load_trail_catalogue()


# ==========================================================
# SEARCH TRAILS
# ==========================================================

def search_catalog_trails(query=""):

    trails = load_trail_catalogue()

    if not query:
        return trails

    query = query.lower().strip()

    results = []

    for trail in trails:

        name = trail.get("name", "").lower()

        trail_id = str(trail.get("id", ""))

        if query in name or query == trail_id:

            results.append(trail)

    return results


# ==========================================================
# GET ONE TRAIL
# ==========================================================

def get_catalog_trail(trail_id):

    trails = load_trail_catalogue()

    trail_id = str(trail_id)

    for trail in trails:

        if trail["id"] == trail_id:

            return trail

    return None

# ==========================================================
# WEATHER FORECAST WITH LOCATION-BASED CACHING
# ==========================================================

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# Cache the COMPLETE seven-day forecast by location
_forecast_cache = {}

WEATHER_CACHE_DURATION = 900  # 15 minutes


def get_weather_for_date(lat, lon, selected_date):

    """
    Retrieve weather for a selected date.

    Fetches the seven-day forecast once per location.
    Changing the selected date uses the existing cached forecast.

    Cache duration: 15 minutes.
    """

    try:

        lat = float(lat)
        lon = float(lon)

        if not (-90 <= lat <= 90):
            return None

        if not (-180 <= lon <= 180):
            return None

        selected_date = date.fromisoformat(str(selected_date))

    except (TypeError, ValueError):

        return None

    # Current date in Lebanon
    today = datetime.now(
        ZoneInfo("Asia/Beirut")
    ).date()

    last_available_date = today + timedelta(days=6)

    if selected_date < today or selected_date > last_available_date:
        return None

    # Cache by location, NOT selected date
    cache_key = (
        round(lat, 4),
        round(lon, 4)
    )

    cached = _forecast_cache.get(cache_key)

    # Reuse the complete forecast
    if cached and time.time() - cached["time"] < WEATHER_CACHE_DURATION:

        print("Weather cache HIT:", cache_key)

        return extract_selected_weather(
            cached["data"],
            selected_date
        )

    print("Weather cache MISS:", cache_key)

    params = {

        "latitude": lat,
        "longitude": lon,

        "daily": (
            "weather_code,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max,"
            "sunrise,"
            "sunset"
        ),

        "forecast_days": 7,

        "timezone": "Asia/Beirut"

    }

    try:

        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=TIMEOUT
        )

        # Handle rate limiting
        if response.status_code == 429:

            print("Open-Meteo rate limit reached.")

            # Reuse expired cached forecast if available
            if cached:

                print("Using previously cached forecast.")

                return extract_selected_weather(
                    cached["data"],
                    selected_date
                )

            return None

        response.raise_for_status()

        weather = response.json()

        daily = weather.get("daily", {})

        if not daily.get("time"):
            return None

        # Cache the entire seven-day response
        _forecast_cache[cache_key] = {

            "data": weather,

            "time": time.time()

        }

        print("Seven-day forecast cached successfully.")

        return extract_selected_weather(
            weather,
            selected_date
        )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ) as error:

        print("Selected-date weather error:", error)

        # Fallback to previously cached data
        if cached:

            return extract_selected_weather(
                cached["data"],
                selected_date
            )

        return None


# ==========================================================
# EXTRACT WEATHER FOR SELECTED DATE
# ==========================================================

def extract_selected_weather(weather, selected_date):

    daily = weather.get("daily", {})

    dates = daily.get("time", [])

    selected_date = selected_date.isoformat()

    if selected_date not in dates:
        return None

    index = dates.index(selected_date)

    code = daily["weather_code"][index]

    return {

        "date": selected_date,

        "weather_code": code,

        "weather_description": get_weather_description(code),

        "temperature_max": daily["temperature_2m_max"][index],

        "temperature_min": daily["temperature_2m_min"][index],

        "precipitation_probability": daily["precipitation_probability_max"][index],

        "sunrise": daily["sunrise"][index],

        "sunset": daily["sunset"][index],

        "timezone": weather.get("timezone"),

        "units": weather.get("daily_units")

    }


# ==========================================================
# WEATHER CODE DESCRIPTIONS
# ==========================================================

def get_weather_description(code):

    descriptions = {

        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",

        45: "Fog",
        48: "Depositing rime fog",

        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",

        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",

        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",

        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",

        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Thunderstorm with heavy hail"

    }

    return descriptions.get(code, "Unknown weather")

# ==========================================================
# LEBTRAILS - NEARBY RESTAURANTS AND CAFES
# ==========================================================

_restaurants_cache = {}

RESTAURANT_CACHE_DURATION = 1800  # 30 minutes


def get_nearby_restaurants(lat, lon, radius=1500):

    """
    Retrieve restaurants and cafes near a hiking trail.
    Cache results for 30 minutes.
    Retry temporary Overpass server failures.
    """

    try:
        lat = float(lat)
        lon = float(lon)
        radius = int(radius)

        if not (-90 <= lat <= 90):
            return []

        if not (-180 <= lon <= 180):
            return []

        if not (100 <= radius <= 5000):
            return []

    except (TypeError, ValueError):
        return []

    cache_key = (
        round(lat, 4),
        round(lon, 4),
        radius
    )

    cached = _restaurants_cache.get(cache_key)

    # Return cached data if available
    if cached and time.time() - cached["time"] < 1800:
        return cached["data"]

    query = f"""
    [out:json][timeout:25];

    (
      node["amenity"~"restaurant|cafe"](around:{radius},{lat},{lon});
      way["amenity"~"restaurant|cafe"](around:{radius},{lat},{lon});
      relation["amenity"~"restaurant|cafe"](around:{radius},{lat},{lon});
    );

    out center tags;
    """

    for attempt in range(3):

        try:

            response = requests.post(
                OVERPASS_URL,
                data={"data": query},
                headers=HEADERS,
                timeout=TIMEOUT
            )

            if response.status_code in (429, 502, 503, 504):

                print(
                    "Overpass busy. Attempt:",
                    attempt + 1
                )

                if attempt < 2:
                    time.sleep(10 * (attempt + 1))

                continue

            response.raise_for_status()

            data = response.json()

            restaurants = []

            for element in data.get("elements", []):

                tags = element.get("tags", {})

                if element["type"] == "node":

                    latitude = element.get("lat")
                    longitude = element.get("lon")

                else:

                    center = element.get("center", {})

                    latitude = center.get("lat")
                    longitude = center.get("lon")

                if latitude is None or longitude is None:
                    continue

                restaurant = {

                    "id": str(element["id"]),
                    "osm_type": element["type"],

                    "name": (
                        tags.get("name")
                        or tags.get("name:en")
                        or "Unnamed Restaurant"
                    ),

                    "name_ar": tags.get("name:ar"),

                    "type": tags.get("amenity"),
                    "cuisine": tags.get("cuisine"),

                    "phone": (
                        tags.get("phone")
                        or tags.get("contact:phone")
                    ),

                    "opening_hours": tags.get("opening_hours"),

                    "latitude": latitude,
                    "longitude": longitude

                }

                restaurants.append(restaurant)

            # Cache successful results, including empty results
            _restaurants_cache[cache_key] = {
                "data": restaurants,
                "time": time.time()
            }

            print(
                "Nearby restaurants retrieved:",
                len(restaurants)
            )

            return restaurants

        except requests.exceptions.RequestException as error:

            print("Restaurant API error:", error)

            if attempt < 2:
                time.sleep(10 * (attempt + 1))

    # If API fails, preserve previously cached data
    if cached:
        print("Returning previously cached restaurant results.")
        return cached["data"]

    return []


# ==========================================================
# SEARCH RESTAURANTS ALONG AN ENTIRE TRAIL
# ==========================================================

def get_restaurants_along_trail(segments, radius=1500):

    """
    Search restaurants around a maximum of 3 representative
    points along the hiking trail.
    """

    if not segments:
        return []

    # Collect all valid points
    all_points = []

    for segment in segments:
        all_points.extend(segment)

    if not all_points:
        return []

    # Select start, middle and end
    indexes = [
        0,
        len(all_points) // 2,
        len(all_points) - 1
    ]

    restaurants_by_id = {}

    for index in indexes:

        point = all_points[index]

        restaurants = get_nearby_restaurants(
            point["lat"],
            point["lon"],
            radius
        )

        for restaurant in restaurants:

            key = (
                restaurant["osm_type"],
                restaurant["id"]
            )

            restaurants_by_id[key] = restaurant

        # Avoid sending requests too quickly
        time.sleep(5)

    return list(restaurants_by_id.values())