import requests

URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

HEADERS = {
    "User-Agent": "LebTrails/1.0 (student university project)"
}

# First 5 real OSM relation IDs
trail_ids = [
    282071,
    568661,
    1282565,
    1282600,
    1282741
]

ids_string = ",".join(str(x) for x in trail_ids)

query = f"""
[out:json][timeout:30];

relation(id:{ids_string});

out tags center;
"""

print("==============================")
print("TEST: RETRIEVE TRAIL INFORMATION")
print("==============================")

try:

    response = requests.post(
        URL,
        data={"data": query},
        headers=HEADERS,
        timeout=60
    )

    print("HTTP Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    elements = data.get("elements", [])

    print("\nTrails retrieved:", len(elements))

    for element in elements:

        tags = element.get("tags", {})
        center = element.get("center", {})

        print("\n------------------------------")

        print("ID:", element["id"])

        print("Name:",
              tags.get("name")
              or tags.get("name:en")
              or "Unnamed")

        print("Latitude:", center.get("lat"))

        print("Longitude:", center.get("lon"))

        print("Route:", tags.get("route"))

        print("Distance:", tags.get("distance"))

        print("Description:", tags.get("description"))

except requests.exceptions.RequestException as error:

    print("Overpass error:", error)