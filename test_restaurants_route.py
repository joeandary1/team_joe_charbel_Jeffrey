from app import app
import time

trail_ids = [
    "3578813",  # Baskinta Literary Trail
    "2835340",  # Lebanon Mountain Trail
    "2837420"   # Lebanon Mountain Trail
]

with app.test_client() as client:

    for trail_id in trail_ids:

        print("\n==============================")
        print("TESTING TRAIL:", trail_id)
        print("==============================")

        response = client.get(
            f"/trails/{trail_id}/restaurants?radius=5000"
        )

        print("HTTP Status:", response.status_code)

        data = response.get_json()

        if response.status_code == 200:

            print("Trail:", data["trail_name"])

            print("Restaurants found:",
                  data["total_restaurants"])

            for restaurant in data["restaurants"]:
                print("-", restaurant["name"])

        else:
            print("Error:", data)

        # Avoid overwhelming Overpass
        time.sleep(15)

print("\nALL TESTS FINISHED!")