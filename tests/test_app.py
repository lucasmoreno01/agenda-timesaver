from app import create_app


def make_app(tmp_path, **config):
    database = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database),
            "SERVER_NAME": "localhost",
            **config,
        }
    )
    return app


def test_login_valid_and_invalid(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()

    invalid = client.post(
        "/login",
        data={"identifier": "teste", "password": "senha-errada"},
    )
    assert invalid.status_code == 401
    assert "Credenciais inválidas" in invalid.get_data(as_text=True)

    valid = client.post(
        "/login",
        data={"identifier": "teste", "password": "123456"},
        follow_redirects=False,
    )
    assert valid.status_code == 302
    assert valid.headers["Location"].endswith("/agenda")


def test_search_without_results_returns_clear_message(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    client.post("/login", data={"identifier": "teste", "password": "123456"})

    response = client.get("/api/appointments?q=inexistente")

    assert response.status_code == 200
    assert response.json["appointments"] == []
    assert response.json["message"] == "Nenhum registro foi encontrado para a busca informada."


def test_api_missing_fields_is_handled(tmp_path):
    app = make_app(tmp_path, MOCK_API_MODE="missing_fields")
    client = app.test_client()
    client.post("/login", data={"identifier": "teste", "password": "123456"})

    response = client.get("/api/appointments")

    assert response.status_code == 502
    assert "dados obrigatórios ausentes" in response.json["error"]

