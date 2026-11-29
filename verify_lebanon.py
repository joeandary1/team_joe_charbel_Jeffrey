import requests
import json

from shapely.geometry import shape, Point


# ==========================================
# CONFIGURATION
# ==========================================

BOUNDARY_URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "LebTrails/1.0 (student university project)"
}


# ==========================================
# STEP 1: LOAD TRAIL DATA
# ==========================================

print("Loading candidate trails...")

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


print("Candidates:", len(candidates))
print("Geometries:", len(geometries))


# ==========================================
# STEP 2: GET LEBANON BOUNDARY
# ==========================================

print("\nRetrieving Lebanon boundary...")

params = {
    "q": "Lebanon",
    "countrycodes": "lb",
    "format": "geojson",
    "polygon_geojson": 1,
    "limit": 1
}

response = requests.get(
    BOUNDARY_URL,
    params=params,
    headers=HEADERS,
    timeout=60
)

response.raise_for_status()

boundary_data = response.json()

if not boundary_data.get("features"):
    raise RuntimeError("Lebanon boundary not found.")

boundary = shape(
    boundary_data["features"][0]["geometry"]
)

if boundary.is_empty or not boundary.is_valid:
    raise RuntimeError("Invalid Lebanon boundary geometry.")

print("Lebanon boundary retrieved successfully!")


# ==========================================
# STEP 3: CHECK TRAIL GEOMETRIES
# ==========================================

inside_trails = []
outside_trails = []
review_trails = []
incomplete_trails = []


for trail in candidates:

    trail_id = str(trail["id"])

    geometry_data = geometries.get(trail_id)

    if not geometry_data:

        incomplete_trails.append(trail)
        continue

    segments = geometry_data.get("segments", [])

    points = []

    for segment in segments:

        for coordinate in segment:

            lat = coordinate["lat"]
            lon = coordinate["lon"]

            points.append(
                Point(lon, lat)
            )

    if not points:

        incomplete_trails.append(trail)
        continue

    inside_count = sum(
        boundary.covers(point)
        for point in points
    )

    outside_count = len(points) - inside_count

    percentage_inside = (
        inside_count / len(points)
    ) * 100

    trail_result = {
        **trail,
        "total_coordinates": len(points),
        "coordinates_inside": inside_count,
        "coordinates_outside": outside_count,
        "percentage_inside": round(
            percentage_inside, 2
        )
    }

    # Classify without automatically deleting
    # routes that cross or approach the boundary.

    if percentage_inside >= 98:

        inside_trails.append(trail_result)

    elif percentage_inside <= 2:

        outside_trails.append(trail_result)

    else:

        review_trails.append(trail_result)


# ==========================================
# STEP 4: SAVE RESULTS
# ==========================================

results = {

    "inside_lebanon": inside_trails,

    "outside_lebanon": outside_trails,

    "needs_manual_review": review_trails,

    "incomplete_geometry": incomplete_trails

}


with open(
    "trails_boundary_results.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        results,
        file,
        ensure_ascii=False,
        indent=4
    )


# ==========================================
# FINAL RESULTS
# ==========================================

print("\n==============================")
print("LEBANON BOUNDARY VERIFICATION")
print("==============================")

print("Total candidates:", len(candidates))

print("Inside Lebanon:", len(inside_trails))

print("Outside Lebanon:", len(outside_trails))

print("Needs manual review:", len(review_trails))

print("Incomplete geometry:", len(incomplete_trails))

print("\nSaved to trails_boundary_results.json")

print("\nVERIFICATION FINISHED!")