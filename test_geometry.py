import requests
import time
import json

URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

HEADERS = {
    "User-Agent": "LebTrails/1.0 (student project)"
}

# Five candidate trails
trail_ids = [
    2835340,
    2837420,
    2837421,
    2838589,
    3578813
]

all_geometry = []

for trail_id in trail_ids:

    print("\n==============================")
    print("TRAIL:", trail_id)
    print("==============================")

    query = f"""
    [out:json][timeout:30];

    relation({trail_id});

    out geom;
    """

    try:

        response = requests.post(
            URL,
            data={"data": query},
            headers=HEADERS,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        elements = data.get("elements", [])

        if not elements:
            print("No geometry found.")
            continue

        relation = elements[0]

        members = relation.get("members", [])

        segments = []

        for member in members:

            if member.get("type") != "way":
                continue

            geometry = member.get("geometry", [])

            if geometry:

                segments.append(geometry)

        result = {
            "id": trail_id,
            "segments": segments
        }

        all_geometry.append(result)

        print("Segments found:", len(segments))

        print(
            "Total coordinates:",
            sum(len(segment) for segment in segments)
        )

        print("Geometry retrieved successfully!")

    except requests.exceptions.RequestException as error:

        print("Error:", error)

    time.sleep(10)


with open(
    "trail_geometry_test.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        all_geometry,
        file,
        indent=4
    )


print("\n==============================")
print("GEOMETRY TEST FINISHED")
print("==============================")

print("Trails retrieved:", len(all_geometry))

print("Saved to trail_geometry_test.json")