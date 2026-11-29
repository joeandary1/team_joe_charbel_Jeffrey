import json


# ==========================================
# LOAD DISTANCE DATA
# ==========================================

with open(
    "lebanon_trails_distances.json",
    "r",
    encoding="utf-8"
) as file:

    distances = json.load(file)


# ==========================================
# LOAD ELEVATION DATA
# ==========================================

with open(
    "lebanon_trails_elevations.json",
    "r",
    encoding="utf-8"
) as file:

    elevations = json.load(file)


# ==========================================
# MATCH DISTANCE AND ELEVATION
# ==========================================

elevation_lookup = {
    str(trail["id"]): trail
    for trail in elevations
}


final_trails = []

missing_elevation = []


# ==========================================
# CALCULATE DURATION AND DIFFICULTY
# ==========================================

print("==============================")
print("TRAIL DURATION AND DIFFICULTY")
print("==============================")


for trail in distances:

    trail_id = str(trail["id"])

    elevation = elevation_lookup.get(trail_id)

    if elevation is None:

        missing_elevation.append(trail_id)

        continue

    distance = trail["distance_km"]

    gain = elevation["elevation_gain_m"]


    # Calculate duration in hours

    duration = (
        distance / 5
        +
        gain / 600
    )


    # Calculate effort score

    effort = (
        distance
        +
        gain / 100
    )


    # Determine difficulty

    if effort < 8:

        difficulty = "Easy"

    elif effort <= 16:

        difficulty = "Moderate"

    else:

        difficulty = "Hard"


    # Convert duration into hours and minutes

    hours = int(duration)

    minutes = round((duration - hours) * 60)

    if minutes == 60:

        hours += 1
        minutes = 0


    # Combine all information

    result = {

        "id": int(trail_id),

        "name": trail["name"],

        "distance_km": distance,

        "elevation_gain_m": gain,

        "lowest_elevation_m": elevation["lowest_elevation_m"],

        "highest_elevation_m": elevation["highest_elevation_m"],

        "estimated_duration_hours": round(duration, 2),

        "estimated_duration_display": f"{hours}h {minutes}min",

        "effort_score": round(effort, 2),

        "difficulty": difficulty

    }


    final_trails.append(result)


    # Display results

    print("\n------------------------------")

    print("ID:", trail_id)

    print("Name:", trail["name"])

    print("Distance:", distance, "km")

    print("Elevation gain:", gain, "m")

    print("Duration:", result["estimated_duration_display"])

    print("Effort score:", round(effort, 2))

    print("Difficulty:", difficulty)


# ==========================================
# SAVE FINAL TRAIL DATA
# ==========================================

with open(
    "lebanon_trails_final.json",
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
# FINAL SUMMARY
# ==========================================

print("\n==============================")
print("FINAL CALCULATIONS")
print("==============================")

print("Total candidate trails:", len(distances))

print("Successfully calculated:", len(final_trails))

print("Missing elevation:", len(missing_elevation))

print("Missing trail IDs:", missing_elevation)

print("\nDifficulty distribution:")

for level in ["Easy", "Moderate", "Hard"]:

    count = sum(
        1 for trail in final_trails
        if trail["difficulty"] == level
    )

    print(level + ":", count)


print("\nSaved to: lebanon_trails_final.json")

print("CALCULATIONS FINISHED!")