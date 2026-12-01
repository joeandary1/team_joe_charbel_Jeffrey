import api_client

latitude = 33.6672916
longitude = 35.6709876

print("==============================")
print("TEST: WEATHER CACHING")
print("==============================")


# First request
print("\nREQUEST 1: December 1")

weather1 = api_client.get_weather_for_date(
    latitude,
    longitude,
    "2026-12-01"
)

print("Result:", weather1)


# Second request: same location, different date
print("\nREQUEST 2: December 2")

weather2 = api_client.get_weather_for_date(
    latitude,
    longitude,
    "2026-12-02"
)

print("Result:", weather2)


# Third request: same location, another date
print("\nREQUEST 3: December 3")

weather3 = api_client.get_weather_for_date(
    latitude,
    longitude,
    "2026-12-03"
)

print("Result:", weather3)


print("\nTEST FINISHED!")
