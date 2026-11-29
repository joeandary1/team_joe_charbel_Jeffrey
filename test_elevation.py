import requests
import json
import math


# ==========================================
# CONFIGURATION
# ==========================================

ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"

TIMEOUT = 30

TRAIL_ID = "2835340"


# ==========================================
# LOAD TRAIL GEOMETRY
# ==========================================

with open(
    "trails_geometry.json",
    "r",
    encoding="utf-8"
) as file:

    geometries = json.load(file)


trail = geometries[TRAIL_ID]

segments = trail["segments"]


# ==========================================
# SAMPLE COORDINATES
# ==========================================

points = []

for segment in segments:

    if len(segment) < 2:
        continue

    points.append(segment[0])

    points.append(segment[-1])


# Keep at most 50 coordinates for this test

if len(points) > 50:

    step = (len(points) - 1) / 49

    points = [
        points[round(i * step)]
        for i in range(50)
    ]


print("==============================")
print("ELEVATION TEST")
print("==============================")

print("Trail ID:", TRAIL_ID)

print("Coordinates sampled:", len(points))


# ==========================================
# REQUEST ELEVATION
# ==========================================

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

    if not elevations or len(elevations) != len(points):

        raise ValueError("Invalid elevation response.")

    print("\nElevations retrieved successfully!")

    print("Number of elevations:", len(elevations))


    # ==========================================
    # CALCULATE ELEVATION GAIN
    # ==========================================

    total_gain = 0

    for i in range(len(elevations) - 1):

        difference = elevations[i + 1] - elevations[i]

        if difference > 0:

            total_gain += difference


    print("\n==============================")

    print("ELEVATION RESULTS")

    print("==============================")

    print("Elevation gain:", round(total_gain), "metres")

    print("Lowest elevation:", min(elevations), "metres")

    print("Highest elevation:", max(elevations), "metres")


except requests.exceptions.RequestException as error:

    print("API ERROR:", error)

except (ValueError, TypeError) as error:

    print("DATA ERROR:", error)