def test_dashboard_redirects_anonymous_user_to_login(client):
    # Request the dashboard without an authenticated session.
    response = client.get("/")

    assert response.status_code == 302

    # "next" brings the user back to the dashboard after login.
    assert response.url == "/login/?next=/"
