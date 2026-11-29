import requests
import time
import json
import os


# ==========================================
# API CONFIGURATION
# ==========================================

URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

HEADERS = {
    "User-Agent": "LebTrails/1.0 (student project)"
}

TIMEOUT = 60

BATCH_SIZE = 1


# ==========================================
# LOAD CANDIDATE TRAILS
# ==========================================

with open(
    "trails_candidates.json",
    "r",
    encoding="utf-8"
) as file:

    trails = json.load(file)


trail_ids = [
    trail["id"]
    for trail in trails
]

print("Total candidate trails:", len(trail_ids))


# ==========================================
# LOAD PREVIOUSLY COLLECTED GEOMETRY
# ==========================================

OUTPUT_FILE = "trails_geometry.json"

if os.path.exists(OUTPUT_FILE):

    with open(
        OUTPUT_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        collected = json.load(file)

else:

    collected = {}


# Also preserve the five trails from our earlier test

if os.path.exists("trail_geometry_test.json"):

    with open(
        "trail_geometry_test.json",
        "r",
        encoding="utf-8"
    ) as file:

        previous_geometry = json.load(file)

    for trail in previous_geometry:

        collected[str(trail["id"])] = trail


print("Already collected:", len(collected))


# ==========================================
# REQUEST FUNCTION
# ==========================================

def get_geometry(batch):

    ids_string = ",".join(
        str(trail_id) for trail_id in batch
    )

    query = f"""
    [out:json][timeout:30];

    relation(id:{ids_string});

    out geom;
    """

    for attempt in range(3):

        try:

            print(f"Attempt {attempt + 1}/3")

            response = requests.post(
                URL,
                data={"data": query},
                headers=HEADERS,
                timeout=TIMEOUT
            )

            if response.status_code in (429, 502, 503, 504):

                print("Server busy. Waiting...")

                if attempt < 2:
                    time.sleep(30 * (attempt + 1))

                continue

            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as error:

            print("Request error:", error)

            if attempt < 2:
                time.sleep(30 * (attempt + 1))

    return None


# ==========================================
# SAVE FUNCTION
# ==========================================

def save_geometry():

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            collected,
            file,
            indent=4
        )


# ==========================================
# COLLECT MISSING GEOMETRY
# ==========================================

missing_ids = [
    trail_id
    for trail_id in trail_ids
    if str(trail_id) not in collected
]

print("Missing geometry:", len(missing_ids))


for start in range(0, len(missing_ids), BATCH_SIZE):

    batch = missing_ids[start:start + BATCH_SIZE]

    print("\n==============================")

    print("BATCH:", start // BATCH_SIZE + 1)

    print("Trail IDs:", batch)

    print("==============================")

    data = get_geometry(batch)

    if data is None:

        print("Batch failed. Skipping for now.")

        continue

    elements = data.get("elements", [])

    retrieved_ids = set()

    for element in elements:

        if element.get("type") != "relation":
            continue

        trail_id = str(element["id"])

        segments = []

        for member in element.get("members", []):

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

        collected[trail_id] = {
            "id": int(trail_id),
            "segments": segments
        }

        retrieved_ids.add(int(trail_id))

        print("Trail:", trail_id)

        print("Segments:", len(segments))

        print(
            "Coordinates:",
            sum(len(segment) for segment in segments)
        )

    # Save after every batch
    save_geometry()

    print("Saved successfully.")

    time.sleep(15)


# ==========================================
# FINAL RESULTS
# ==========================================

still_missing = [
    trail_id
    for trail_id in trail_ids
    if str(trail_id) not in collected
]

print("\n==============================")
print("GEOMETRY COLLECTION FINISHED")
print("==============================")

print("Candidate trails:", len(trail_ids))

print("Geometry collected:", len(collected))

print("Still missing:", len(still_missing))

print("Missing IDs:", still_missing)

print("Saved to:", OUTPUT_FILE)