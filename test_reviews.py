import os
import uuid

# IMPORTANT: Configure a separate database BEFORE importing app.
TEST_DB = os.path.abspath("test_reviews_temp.db")

os.environ["DATABASE_URL"] = (
    "sqlite:///" + TEST_DB.replace("\\", "/")
)

from app import app
from models import db, User, RestaurantReview
from werkzeug.security import generate_password_hash


print("==============================")
print("TEST: RESTAURANT REVIEWS")
print("==============================")


try:

    with app.app_context():

        # Create a temporary test user
        unique = uuid.uuid4().hex[:10]

        test_user = User(
            username="testuser_" + unique,
            email="test_" + unique + "@example.com",
            password_hash=generate_password_hash("TestPassword123")
        )

        db.session.add(test_user)
        db.session.commit()

        user_id = test_user.id

        restaurant_id = "999999999999"

        with app.test_client() as client:

            # Log in through test session
            with client.session_transaction() as session:
                session["user_id"] = user_id

            # TEST 1: ADD REVIEW
            print("\nTEST 1: ADD REVIEW")

            response = client.post(
                f"/restaurants/{restaurant_id}/reviews",
                json={
                    "restaurant_name": "Test Restaurant",
                    "rating": 5,
                    "comment": "Excellent restaurant!"
                }
            )

            print("Status:", response.status_code)

            assert response.status_code == 201

            review_id = response.get_json()["review_id"]

            print("ADD REVIEW: PASSED")

            # TEST 2: PREVENT DUPLICATE
            print("\nTEST 2: DUPLICATE REVIEW")

            response = client.post(
                f"/restaurants/{restaurant_id}/reviews",
                json={
                    "restaurant_name": "Test Restaurant",
                    "rating": 4,
                    "comment": "Another review"
                }
            )

            print("Status:", response.status_code)

            assert response.status_code == 409

            print("DUPLICATE PREVENTION: PASSED")

            # TEST 3: VIEW REVIEWS
            print("\nTEST 3: VIEW REVIEWS")

            response = client.get(
                f"/restaurants/{restaurant_id}"
            )

            data = response.get_json()

            print("Average:", data["average_rating"])
            print("Total reviews:", data["total_reviews"])

            assert response.status_code == 200
            assert data["average_rating"] == 5.0

            print("VIEW REVIEWS: PASSED")

            # TEST 4: EDIT REVIEW
            print("\nTEST 4: EDIT REVIEW")

            response = client.post(
                f"/reviews/{review_id}/edit",
                json={
                    "rating": 4,
                    "comment": "Updated review!"
                }
            )

            assert response.status_code == 200

            print("EDIT REVIEW: PASSED")

            # TEST 5: DELETE REVIEW
            print("\nTEST 5: DELETE REVIEW")

            response = client.post(
                f"/reviews/{review_id}/delete"
            )

            assert response.status_code == 200

            print("DELETE REVIEW: PASSED")

            # TEST 6: VERIFY DELETION
            print("\nTEST 6: VERIFY DELETION")

            response = client.get(
                f"/restaurants/{restaurant_id}"
            )

            data = response.get_json()

            assert data["total_reviews"] == 0

            print("DELETION VERIFICATION: PASSED")

finally:

    # Clean up the temporary database
    with app.app_context():

        db.session.remove()
        db.drop_all()
        db.engine.dispose()

    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)

    print("\nTemporary test database deleted.")


print("\n==============================")
print("ALL REVIEW TESTS FINISHED")
print("==============================")