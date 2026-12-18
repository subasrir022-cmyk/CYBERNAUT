from app import app as flask_app


def test_home_page_redirects():
    client = flask_app.test_client()
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302


def test_database_connection():
    client = flask_app.test_client()
    response = client.get("/db-test")
    assert response.status_code == 200
    assert b"database connected successfully" in response.data.lower()


def test_login_page_loads():
    client = flask_app.test_client()
    response = client.get("/login")
    assert response.status_code == 200


def test_registration_page_loads():
    client = flask_app.test_client()
    response = client.get("/register")
    assert response.status_code == 200


def test_dashboard_requires_login():
    client = flask_app.test_client()
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 302
