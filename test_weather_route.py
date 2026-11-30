from app import app
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

today = datetime.now(
    ZoneInfo("Asia/Beirut")
).date()

tomorrow = today + timedelta(days=1)

selected_date = tomorrow.isoformat()

with app.test_client() as client:

    response = client.get(
        f"/api/weather/2835340?date={selected_date}"
    )

    print("==============================")
    print("TEST: FLASK WEATHER ENDPOINT")
    print("==============================")

    print("HTTP Status:", response.status_code)

    print("Response:")

    print(response.get_json())

    print("\nTEST FINISHED!")