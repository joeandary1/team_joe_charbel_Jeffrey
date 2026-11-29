import json
import math


# ==========================================
# HAVERSINE DISTANCE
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
# READ GEOMETRY FILE
# ==========================================

with open(
    "trail_geometry_test.json",
    "r",
    encoding="utf-8"
) as file:

    trails = json.load(file)


# ==========================================
# TEST DISTANCES
# ==========================================

print("==============================")
print("TRAIL DISTANCE CALCULATIONS")
print("==============================")


for trail in trails:

    distance = calculate_distance(
        trail["segments"]
    )

    print("\n------------------------------")

    print("Trail ID:", trail["id"])

    print("Distance:", distance, "km")


print("\n==============================")
print("DISTANCE CALCULATIONS FINISHED")
print("==============================")