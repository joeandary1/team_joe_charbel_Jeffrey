import api_client


print("==============================")
print("TEST: RESTAURANTS ALONG TRAIL")
print("==============================")


trail = api_client.get_catalog_trail("3578813")

if not trail:

    print("Trail not found!")

    exit()


restaurants = api_client.get_restaurants_along_trail(
    trail["geometry"],
    radius=1500
)


print("\nTrail:", trail["name"])

print("Restaurants found:", len(restaurants))


for restaurant in restaurants:

    print("\n------------------------------")

    print("Name:", restaurant["name"])

    print("Type:", restaurant["type"])

    print("Cuisine:", restaurant["cuisine"])

    print("Phone:", restaurant["phone"])

    print("Opening hours:", restaurant["opening_hours"])


print("\nTEST FINISHED!")