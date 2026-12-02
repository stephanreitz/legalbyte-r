# pytest provides database access for the tests.
import pytest

# User is required to create an authenticated session.
from apps.users.models import User


def test_dashboard_redirects_anonymous_user_to_login(client):
    # Request the dashboard without an authenticated session.
    response = client.get("/")

    assert response.status_code == 302

    # "next" brings the user back to the dashboard after login.
    assert response.url == "/login/?next=/"


# Allow this teste to use the isoletad test database.
@pytest.mark.django_db
def test_dashboard_shows_welcome_and_logout_to_authenticated_user(client):
    user = User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )

    # Start an authenticated session without submitting the login form.
    client.force_login(user)

    response = client.get("/")

    assert response.status_code == 200

    content = response.content.decode()

    assert "Bem vindo" in content

    # Logout requires a POST form protected by CSRF
    assert 'action="/logout/"' in content
    assert 'method="post"' in content
    assert 'name="csrfmiddlewaretoken"' in content
