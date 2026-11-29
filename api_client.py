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

        for trail in trails:

            trail_id = str(trail["id"])

            geometry = geometries.get(
                trail_id,
                {}
            )

            trail_data = {

                **trail,

                "id": trail_id,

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