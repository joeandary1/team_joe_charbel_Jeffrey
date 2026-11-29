import requests
import json
import time
import os

URL = "https://api.open-meteo.com/v1/elevation"

OUTPUT_FILE = "lebanon_trails_elevations.json"

MAX_POINTS = 12
BATCH_SIZE = 100


# ==========================================
# LOAD FILES
# ==========================================

with open("trails_geometry.json", encoding="utf-8") as f:
    geometries = json.load(f)

with open("lebanon_trails_distances.json", encoding="utf-8") as f:
    trails = json.load(f)


# ==========================================
# LOAD EXISTING RESULTS
# ==========================================

if os.path.exists(OUTPUT_FILE):

    with open(OUTPUT_FILE, encoding="utf-8") as f:
        old_results = json.load(f)

else:
    old_results = []


results = {
    str(item["id"]): item
    for item in old_results
}

print("Already calculated:", len(results))


# ==========================================
# SAMPLE POINTS
# ==========================================

def sample_points(segments):

    sampled_segments = []

    for segment in segments:

        if len(segment) < 2:
            continue

        allocation = min(MAX_POINTS, len(segment))

        if len(segment) <= allocation:

            selected = segment

        else:

            step = (len(segment) - 1) / (allocation - 1)

            selected = [
                segment[round(i * step)]
                for i in range(allocation)
            ]

        sampled_segments.append(selected)

    return sampled_segments


# ==========================================
# REQUEST ELEVATION
# ==========================================

def get_elevations(points):

    params = {
        "latitude": ",".join(str(p["lat"]) for p in points),
        "longitude": ",".join(str(p["lon"]) for p in points)
    }

    response = requests.get(
        URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    elevations = response.json().get("elevation")

    if not elevations or len(elevations) != len(points):
        raise ValueError("Invalid elevation response.")

    if any(value is None for value in elevations):
        raise ValueError("Missing elevation values.")

    return elevations


# ==========================================
# SAVE RESULTS
# ==========================================

def save_results():

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

        json.dump(
            list(results.values()),
            f,
            ensure_ascii=False,
            indent=4
        )


# ==========================================
# PROCESS MISSING TRAILS ONLY
# ==========================================

for trail in trails:

    trail_id = str(trail["id"])

    if trail_id in results:
        continue

    print("\nProcessing missing trail:", trail_id)

    geometry = geometries.get(trail_id)

    if not geometry:
        print("Geometry missing.")
        continue

    segments = sample_points(geometry["segments"])

    entries = []

    for segment_index, segment in enumerate(segments):

        for point_index, point in enumerate(segment):

            entries.append({
                "segment": segment_index,
                "point": point_index,
                "coordinates": point
            })

    elevation_by_segment = {
        i: {}
        for i in range(len(segments))
    }

    success = True

    # Divide into requests of maximum 100 points

    for start in range(0, len(entries), BATCH_SIZE):

        batch = entries[start:start + BATCH_SIZE]

        points = [
            item["coordinates"]
            for item in batch
        ]

        try:

            elevations = get_elevations(points)

            for item, elevation in zip(batch, elevations):

                elevation_by_segment[item["segment"]][
                    item["point"]
                ] = elevation

            print("Elevation batch successful:", len(batch))

        except Exception as error:

            print("Elevation error:", error)

            success = False
            break

        time.sleep(5)

    if not success:
        print("Trail failed. It will remain available for retry.")
        continue

    # Calculate gain separately for each segment

    total_gain = 0

    all_elevations = []

    for segment_index in elevation_by_segment:

        ordered = elevation_by_segment[segment_index]

        elevations = [
            ordered[i]
            for i in sorted(ordered)
        ]

        for i in range(len(elevations) - 1):

            difference = elevations[i + 1] - elevations[i]

            if difference > 0:
                total_gain += difference

        all_elevations.extend(elevations)

    if not all_elevations:
        continue

    result = {

        "id": int(trail_id),

        "name": trail["name"],

        "distance_km": trail["distance_km"],

        "elevation_gain_m": round(total_gain),

        "lowest_elevation_m": round(min(all_elevations)),

        "highest_elevation_m": round(max(all_elevations)),

        "sampled_coordinates": len(entries)

    }

    results[trail_id] = result

    save_results()

    print("SUCCESS!")

    print("Elevation gain:", result["elevation_gain_m"], "m")


# ==========================================
# FINAL RESULTS
# ==========================================

print("\n==============================")
print("FINAL ELEVATION RESULTS")
print("==============================")

print("Total trails:", len(trails))

print("Successfully calculated:", len(results))

print("Still missing:", len(trails) - len(results))

print("Saved to:", OUTPUT_FILE)