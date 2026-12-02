# BytesIO creates the XLSX input entirely in memory.
from io import BytesIO

# pytest provides database access for the tests.
import pytest

# SimpleUploadedFile creates an in-memory file without reading the local disk.
from django.core.files.uploadedfile import SimpleUploadedFile

# Workbook creates a valid XLSX file using the spreadsheet contract.
from openpyxl import Workbook

# Request lets the test confirm that the upload was saved and processed.
from apps.requests.models import Request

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


# Allow this test to use the isolated test database.
@pytest.mark.django_db
def test_publication_filter_processes_spreadsheet_and_redirects_to_history(
    client, settings, tmp_path
):
    # Store test uploads in an isolated temporary directory.
    settings.MEDIA_ROOT = tmp_path

    user = User.objects.create_user(
        email="user@example.com",
        password="secret123",
    )
    client.force_login(user)

    # Create a valid input workbook using the spreadsheet contract.
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "TRATADAS"
    sheet.append(
        [
            "Nº do Processo",
            "Data de Cadastro",
            "Data de Disponibilização",
            "Data de Publicação",
            "Publicação",
        ]
    )
    sheet.append(
        [
            "0001",
            "01/01/2026",
            "02/01/2026",
            "03/01/2026",
            "Foi publicado um aviso de pregão eletrônico.",
        ]
    )

    content = BytesIO()
    workbook.save(content)
    workbook.close()

    spreadsheet = SimpleUploadedFile("planilha.xlsx", content.getvalue())
    criteria = ["Licitação", "Pregão eletrônico"]

    # The test client sends a file as multipart/form-data, like the browser form.
    response = client.post(
        "/publications/",
        {"input_file": spreadsheet, "sheet_name": "TRATADAS", "criteria": criteria},
    )

    # POST/Redirect/GET prevents a page refresh from processing the file again.
    assert response.status_code == 302
    assert response.url == "/requests/"

    created_request = Request.objects.get()

    assert created_request.user == user
    assert created_request.criteria == criteria
    assert created_request.sheet_name == "TRATADAS"

    # Synchronous processing must store the analyzed output.
    assert created_request.output_file.name.startswith("outputs/")
