import api_client

print("==============================")
print("TEST: NEARBY RESTAURANTS")
print("==============================")

# Get actual Baskinta trail information
trail = api_client.get_catalog_trail("3578813")

if not trail:
    print("Trail not found!")
    exit()

print("Trail:", trail["name"])

# Get actual geometry
segments = trail["geometry"]

if not segments or not segments[0]:
    print("Trail coordinates unavailable!")
    exit()

# Use the first actual trail coordinate
latitude = segments[0][0]["lat"]
longitude = segments[0][0]["lon"]

print("Latitude:", latitude)
print("Longitude:", longitude)


# Search within 5 kilometres
restaurants = api_client.get_nearby_restaurants(
    latitude,
    longitude,
    radius=5000
)

print("\nRestaurants found:", len(restaurants))

for restaurant in restaurants:

    print("\n------------------------------")

    print("Name:", restaurant["name"])
    print("Type:", restaurant["type"])
    print("Cuisine:", restaurant["cuisine"])
    print("Phone:", restaurant["phone"])
    print("Opening hours:", restaurant["opening_hours"])

print("\nTEST FINISHED!")