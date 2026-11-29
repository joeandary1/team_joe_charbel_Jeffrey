import json
import math


# ==========================================
# HAVERSINE FORMULA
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
# CALCULATE TRAIL DISTANCE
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
# LOAD FILES
# ==========================================

print("Loading trail information...")

with open(
    "trails_candidates.json",
    "r",
    encoding="utf-8"
) as file:

    candidates = json.load(file)


with open(
    "trails_geometry.json",
    "r",
    encoding="utf-8"
) as file:

    geometries = json.load(file)


with open(
    "trails_boundary_results.json",
    "r",
    encoding="utf-8"
) as file:

    boundary_results = json.load(file)


# ==========================================
# SELECT LEBANESE CANDIDATES
# ==========================================

inside_trails = boundary_results["inside_lebanon"]

print("Candidates inside Lebanon:", len(inside_trails))


# ==========================================
# CALCULATE DISTANCES
# ==========================================

final_trails = []

print("\n==============================")
print("CALCULATING LEBANESE TRAIL DISTANCES")
print("==============================")


for trail in inside_trails:

    trail_id = str(trail["id"])

    geometry = geometries.get(trail_id)

    if not geometry:

        print("Missing geometry:", trail_id)
        continue

    segments = geometry["segments"]

    distance = calculate_distance(segments)

    # Retrieve original trail information

    original = next(
        (
            item for item in candidates
            if str(item["id"]) == trail_id
        ),
        {}
    )

    result = {

        "id": int(trail_id),

        "name": original.get(
            "name",
            "Unnamed Trail"
        ),

        "latitude": original.get("latitude"),

        "longitude": original.get("longitude"),

        "distance_km": distance,

        "segments_count": len(segments),

        "coordinates_count": sum(
            len(segment) for segment in segments
        )

    }

    final_trails.append(result)

    print("\n------------------------------")

    print("ID:", trail_id)

    print("Name:", result["name"])

    print("Distance:", distance, "km")


# ==========================================
# SAVE RESULTS
# ==========================================

with open(
    "lebanon_trails_distances.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        final_trails,
        file,
        ensure_ascii=False,
        indent=4
    )


# ==========================================
# FINAL RESULTS
# ==========================================

print("\n==============================")
print("DISTANCE CALCULATIONS FINISHED")
print("==============================")

print("Trails processed:", len(final_trails))

print("Saved to: lebanon_trails_distances.json")