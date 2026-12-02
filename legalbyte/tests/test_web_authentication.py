# pytest provides database access for the tests.
import pytest

# User is required to create an authenticated session.
from apps.users.models import User


def test_login_page_displays_authentication_form(client):
    # Request the browser login page.
    response = client.get("/login/")

    assert response.status_code == 200

    content = response.content.decode()

    # Django uses the username field name even when email is the identifier.
    assert 'name="username"' in content
    assert 'name="password"' in content

    # Every form that changes server state must contain CSRF protection.
    assert 'name="csrfmiddlewaretoken"' in content


# Allow this test to use the isolated test data base.
@pytest.mark.django_db
def test_logout_ends_session_and_redirects_to_login(client):
    user = User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )

    # Start an authenticated session without submitting the login form.
    client.force_login(user)

    # Logout must use POST so external pages cannot end the session.
    response = client.post("/logout/")

    assert response.status_code == 302
    assert response.url == "/login/"

    # Django stores the authenticated user id in the session.
    assert "_auth_user_id" not in client.session


# Allow this test to use the isolated test database.
@pytest.mark.django_db
def test_login_redirects_to_dashboard(client):
    User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )

    # Submit the login form with valid credentials.
    response = client.post(
        "/login/",
        {"username": "user@example.com", "password": "secret123"},
    )

    assert response.status_code == 302
    assert response.url == "/"
