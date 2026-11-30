import api_client
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


# Choose tomorrow's date in Lebanon

tomorrow = (
    datetime.now(ZoneInfo("Asia/Beirut")).date()
    + timedelta(days=1)
)

selected_date = tomorrow.isoformat()

# Baskinta Literary Trail coordinates
latitude = 33.9687
longitude = 35.7645


print("==============================")
print("TEST: SELECTED DATE WEATHER")
print("==============================")

print("Selected date:", selected_date)

weather = api_client.get_weather_for_date(
    latitude,
    longitude,
    selected_date
)

if weather:

    print("\nWeather retrieved successfully!")

    print("Date:", weather["date"])

    print("Weather code:", weather["weather_code"])

    print("Maximum temperature:",
          weather["temperature_max"], "°C")

    print("Minimum temperature:",
          weather["temperature_min"], "°C")

    print("Rain probability:",
          weather["precipitation_probability"], "%")

    print("Sunrise:", weather["sunrise"])

    print("Sunset:", weather["sunset"])

else:

    print("\nWeather unavailable.")

print("\nTEST FINISHED!")