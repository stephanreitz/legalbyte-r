def test_login_page_displays_authentication_form(client):
    # Request the browser login page.
    respose = client.get("/login/")

    assert respose.status_code == 200

    content = respose.content.decode()

    # Django uses the username field name even when email is the identifier.
    assert 'name="username"' in content
    assert 'name="password"' in content

    # Every form that changes server state must contain CSRF protection.
    assert 'name="csrfmiddlewaretoken"' in content
