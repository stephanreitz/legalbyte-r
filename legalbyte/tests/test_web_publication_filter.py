# pytest provides database access for the tests.
import pytest

# User is required to create an authenticated session.
from apps.users.models import User


def test_publication_filter_redirects_anonymous_user_to_login(client):
    # Request the filter page without an authenticated session.
    response = client.get("/publications/")

    assert response.status_code == 302
    assert response.url == "/login/?next=/publications/"


# Allow this test to use the isolated test database.
@pytest.mark.django_db
def test_publication_filter_shows_upload_form(client):
    user = User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )

    # Start an authenticated session without submitting the login form.
    client.force_login(user)

    response = client.get("/publications/")

    assert response.status_code == 200

    content = response.content.decode()

    # File uploads require multipart encoding; otherwise only the filename is sent.
    assert 'enctype="multipart/form-data"' in content

    # Field names match the REST API contract.
    assert 'name="input_file"' in content
    assert 'name="sheet_name"' in content
    assert 'name="criteria"' in content

    # Every form that changes server state must contain CSRF protection.
    assert 'name="csrfmiddlewaretoken"' in content
