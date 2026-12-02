# pytest provides database access for the tests.
import pytest

# Request represents the processed publication requests listed in the history.
from apps.requests.models import Request

# User is required to create sessions and test data isolation.
from apps.users.models import User


def test_history_redirects_anonymous_user_to_login(client):
    # Request the history page without an authenticated session.
    response = client.get("/requests/")

    assert response.status_code == 302
    assert response.url == "/login/?next=/requests/"


# Allow this test to use the isolated test database.
@pytest.mark.django_db
def test_history_lists_only_requests_owned_by_user(client):
    user = User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )
    other_user = User.objects.create_user(
        email="other@example.com",
        password="secret123",
    )

    own_request = Request.objects.create(
        user=user,
        input_file="uploads/own.xlsx",
    )
    other_request = Request.objects.create(
        user=other_user,
        input_file="uploads/other.xlsx",
    )

    client.force_login(user)

    response = client.get("/requests/")

    assert response.status_code == 200

    content = response.content.decode()

    # Show the original filename so users can identify each Request.
    assert "own.xlsx" in content
    assert f'href="/requests/{own_request.id}/download/"' in content

    # Users must never see another user's Requests.
    assert "other.xlsx" not in content
    assert f'href="/requests/{other_request.id}/download/"' not in content
