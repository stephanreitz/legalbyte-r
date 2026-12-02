# pytest provides database access for the tests.
import pytest

# User is the custom model that uses email as the login indetifier.
from apps.users.models import User


# Allow this test to use the isolated test database.
@pytest.mark.django_db
def test_create_superuser_with_email():

    # createsuperuser calls this method with email instead of username.
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="secret123",
    )

    assert user.email == "admin@example.com"

    # Superusers must access the admin and bypass permission checks.
    assert user.is_staff
    assert user.is_superuser

    # The password must be stored as a hash, never as plain text.
    assert user.check_password("secret123")
