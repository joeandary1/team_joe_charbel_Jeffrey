import json
import time
import requests
import csv
from pathlib import Path

# Put this script beside lebanon_trails_final.json and trails_geometry.json.
BASE = Path(__file__).resolve().parent
TRAILS_FILE = BASE / "lebanon_trails_final.json"
GEOMETRY_FILE = BASE / "trails_geometry.json"
OUTPUT_FILE = BASE / "trail_endpoint_places.csv"

with TRAILS_FILE.open(encoding="utf-8") as f:
    trails = json.load(f)
with GEOMETRY_FILE.open(encoding="utf-8") as f:
    geometries = json.load(f)

session = requests.Session()
session.headers.update({"User-Agent": "LebTrailsStudentProject/1.0 (trail name research)"})


def longest_segment(segments):
    valid = [s for s in segments if len(s) >= 2]
    return max(valid, key=len) if valid else []


def reverse_geocode(point):
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "format": "jsonv2",
        "lat": point["lat"],
        "lon": point["lon"],
        "zoom": 14,
        "addressdetails": 1,
    }
    response = session.get(url, params=params, timeout=25)
    response.raise_for_status()
    data = response.json()
    address = data.get("address", {})
    # Prefer a settlement/locality over a road, building, or POI.
    place = (address.get("village") or address.get("town") or
             address.get("city") or address.get("hamlet") or
             address.get("municipality") or address.get("suburb") or
             address.get("county") or "")
    return place, data.get("display_name", "")

rows = []
for i, trail in enumerate(trails, start=1):
    trail_id = str(trail["id"])
    geom = geometries.get(trail_id, {})
    segment = longest_segment(geom.get("segments", []))
    if not segment:
        rows.append({"id": trail_id, "original_name": trail.get("name", ""),
                     "start_place": "", "end_place": "", "start_address": "",
                     "end_address": "", "status": "No usable segment"})
        continue

    # Query the endpoints of the longest segment. These are candidate nearby
    # settlements, not proof of the official trail's named start/end villages.
    start, end = segment[0], segment[-1]
    try:
        start_place, start_address = reverse_geocode(start)
        time.sleep(1.1)  # Respect Nominatim's public-service usage policy.
        end_place, end_address = reverse_geocode(end)
        status = "Check manually against route map"
    except Exception as exc:
        start_place = end_place = start_address = end_address = ""
        status = f"Lookup error: {exc}"

    rows.append({
        "id": trail_id,
        "original_name": trail.get("name", ""),
        "start_lat": start["lat"], "start_lon": start["lon"],
        "end_lat": end["lat"], "end_lon": end["lon"],
        "start_place": start_place, "end_place": end_place,
        "start_address": start_address, "end_address": end_address,
        "status": status,
    })
    print(f"{i}/{len(trails)}: {trail_id} | {start_place} -> {end_place}")
    time.sleep(1.1)

with OUTPUT_FILE.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"\nSaved results to: {OUTPUT_FILE}")
print("Review the suggested places against each route map before adopting display names.")
