import requests
import time
import json


# ==========================================
# API CONFIGURATION
# ==========================================

URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

HEADERS = {
    "User-Agent": "LebTrails/1.0 (student project)"
}

TIMEOUT = 60


# ==========================================
# GEOGRAPHICAL AREAS
# ==========================================

areas = {
    "SOUTH": (33.0, 35.1, 33.85, 36.6),
    "NORTH": (33.85, 35.1, 34.7, 36.6)
}


# ==========================================
# API REQUEST FUNCTION
# ==========================================

def send_request(query):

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
# STEP 1: COLLECT TRAIL IDS
# ==========================================

all_ids = set()

for name, bounds in areas.items():

    print("\n==============================")
    print("COLLECTING:", name)
    print("==============================")

    south, west, north, east = bounds

    query = f"""
    [out:json][timeout:10][maxsize:67108864];

    relation["route"="hiking"](
        {south},{west},{north},{east}
    );

    out ids;
    """

    data = send_request(query)

    if data is None:

        print("Could not retrieve IDs for:", name)
        continue

    elements = data.get("elements", [])

    area_ids = set()

    for element in elements:

        if element.get("type") == "relation":
            area_ids.add(element["id"])

    print("Trails found:", len(area_ids))

    all_ids.update(area_ids)

    time.sleep(15)


trail_ids = sorted(all_ids)

print("\nTotal unique candidate IDs:", len(trail_ids))



# ==========================================
# STEP 2: RETRIEVE MISSING TRAIL DETAILS
# ==========================================

# Load previously collected trails

try:

    with open(
        "trails_candidates.json",
        "r",
        encoding="utf-8"
    ) as file:

        all_trails = json.load(file)

except FileNotFoundError:

    all_trails = []


# Identify already collected IDs

existing_ids = {
    int(trail["id"])
    for trail in all_trails
}


# Find missing IDs

missing_ids = [
    trail_id
    for trail_id in trail_ids
    if trail_id not in existing_ids
]


print("\nAlready collected:", len(existing_ids))

print("Missing IDs:", len(missing_ids))


# Retrieve missing IDs in batches

batch_size = 5

for start in range(0, len(missing_ids), batch_size):

    batch = missing_ids[start:start + batch_size]

    ids_string = ",".join(map(str, batch))

    query = f"""
    [out:json][timeout:30];

    relation(id:{ids_string});

    out tags center;
    """

    batch_number = start // batch_size + 1

    print("\nRetrieving missing batch:", batch_number)

    data = send_request(query)

    if data is None:

        print("Batch failed:", batch)

        continue

    elements = data.get("elements", [])

    for element in elements:

        if element.get("type") != "relation":
            continue

        tags = element.get("tags", {})
        center = element.get("center", {})

        trail = {

            "id": element["id"],

            "name": (
                tags.get("name")
                or tags.get("name:en")
                or tags.get("name:ar")
                or "Unnamed Trail"
            ),

            "latitude": center.get("lat"),

            "longitude": center.get("lon"),

            "distance": tags.get("distance"),

            "route": tags.get("route"),

            "description": tags.get("description")

        }

        all_trails.append(trail)

    # Save immediately after every successful batch

    with open(
        "trails_candidates.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_trails,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Successfully saved:", len(elements))

    time.sleep(15)


# ==========================================
# STEP 3: FINAL RESULTS
# ==========================================

collected_ids = {
    int(trail["id"])
    for trail in all_trails
}

still_missing = [
    trail_id
    for trail_id in trail_ids
    if trail_id not in collected_ids
]

print("\n==============================")
print("COLLECTION FINISHED")
print("==============================")

print("Total candidate IDs:", len(trail_ids))

print("Successfully collected:", len(collected_ids))

print("Still missing:", len(still_missing))

print("Missing IDs:", still_missing)

print("Saved to trails_candidates.json")