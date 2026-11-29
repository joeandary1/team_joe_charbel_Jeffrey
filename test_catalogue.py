import api_client


print("==============================")
print("TEST: LEBTRAILS CATALOGUE")
print("==============================")


# TEST 1: GET ALL TRAILS

trails = api_client.get_catalog_trails()

print("\nTotal trails:", len(trails))


# TEST 2: DISPLAY TRAILS

for trail in trails:

    print("\n------------------------------")

    print("ID:", trail["id"])

    print("Name:", trail["name"])

    print("Distance:", trail["distance_km"], "km")

    print("Elevation:", trail["elevation_gain_m"], "m")

    print("Duration:", trail["estimated_duration_display"])

    print("Difficulty:", trail["difficulty"])

    print("Geometry segments:", len(trail["geometry"]))


# TEST 3: SEARCH

print("\n==============================")
print("TEST: SEARCH")
print("==============================")

results = api_client.search_catalog_trails(
    "Baskinta"
)

print("Search results:", len(results))

for trail in results:

    print(trail["name"])


# TEST 4: GET ONE TRAIL

print("\n==============================")
print("TEST: GET ONE TRAIL")
print("==============================")

trail = api_client.get_catalog_trail(
    2835340
)

if trail:

    print("Trail found:", trail["name"])

    print("Distance:", trail["distance_km"])

    print("Difficulty:", trail["difficulty"])

    print("Geometry segments:", len(trail["geometry"]))

else:

    print("Trail not found.")


print("\nTEST FINISHED!")