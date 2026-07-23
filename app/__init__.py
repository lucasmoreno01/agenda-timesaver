import logging
import os
from datetime import date, timedelta
from functools import wraps

import requests
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import close_db, get_db, init_db


REQUIRED_APPOINTMENT_FIELDS = {
    "paciente",
    "cpf",
    "medico",
    "especialidade",
    "data",
    "horario",
    "convenio",
    "status",
}


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "dev-secret-key"),
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.instance_path, "agenda_medica.db")
        ),
        TEST_USER_USERNAME=os.environ.get("TEST_USER_USERNAME", "teste"),
        TEST_USER_EMAIL=os.environ.get("TEST_USER_EMAIL", "teste@timersaver.com.br"),
        TEST_USER_PASSWORD=os.environ.get("TEST_USER_PASSWORD", "123456"),
        MOCK_API_MODE=os.environ.get("MOCK_API_MODE", "ok"),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    app.teardown_appcontext(close_db)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    with app.app_context():
        init_db(seed=True)

    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login"))
            return view(**kwargs)

        return wrapped_view

    @app.route("/", methods=["GET"])
    def index():
        if session.get("user_id"):
            return redirect(url_for("agenda"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html")

        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            return (
                render_template(
                    "login.html",
                    error="Informe usuário ou e-mail e senha para continuar.",
                    identifier=identifier,
                ),
                400,
            )

        try:
            db = get_db()
            user = db.execute(
                """
                SELECT id, username, email, password_hash
                FROM users
                WHERE username = ? OR email = ?
                """,
                (identifier, identifier),
            ).fetchone()
        except Exception:
            app.logger.exception("Erro ao consultar usuário no banco de dados")
            return (
                render_template(
                    "login.html",
                    error="Não foi possível acessar o banco de dados agora. Tente novamente.",
                    identifier=identifier,
                ),
                503,
            )

        if user is None or not check_password_hash(user["password_hash"], password):
            return (
                render_template(
                    "login.html",
                    error="Credenciais inválidas. Verifique os dados e tente novamente.",
                    identifier=identifier,
                ),
                401,
            )

        session.clear()
        session["user_id"] = user["id"]
        session["user_name"] = user["username"]
        return redirect(url_for("agenda"))

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/agenda", methods=["GET"])
    @login_required
    def agenda():
        return render_template("agenda.html", user_name=session.get("user_name", ""))

    @app.route("/api/appointments", methods=["GET"])
    @login_required
    def appointments_proxy():
        query = request.args.get("q", "").strip()
        if app.config.get("TESTING"):
            response = app.test_client().get(
                url_for("mock_appointments"), query_string={"q": query}
            )
            if response.status_code >= 400:
                app.logger.error("API de agendamentos indisponível em teste")
                return jsonify(error="A agenda está temporariamente indisponível."), 503
            payload = response.get_json(silent=True)
        else:
            try:
                response = requests.get(
                    url_for("mock_appointments", _external=True),
                    params={"q": query},
                    timeout=3,
                )
                response.raise_for_status()
                payload = response.json()
            except requests.exceptions.Timeout:
                app.logger.exception("API de agendamentos excedeu o tempo de resposta")
                return jsonify(error="A agenda demorou para responder. Tente novamente."), 504
            except requests.exceptions.RequestException:
                app.logger.exception("API de agendamentos indisponível")
                return jsonify(error="A agenda está temporariamente indisponível."), 503
            except ValueError:
                app.logger.exception("API retornou JSON inválido")
                return jsonify(error="A agenda retornou uma resposta inválida."), 502

        items = payload.get("appointments") if isinstance(payload, dict) else None
        if items is None:
            app.logger.error("Resposta da API sem chave appointments")
            return jsonify(error="A resposta da agenda está em um formato inválido."), 502

        for item in items:
            missing = REQUIRED_APPOINTMENT_FIELDS.difference(item)
            if missing:
                app.logger.error("Agendamento com campos ausentes: %s", sorted(missing))
                return (
                    jsonify(error="A resposta da agenda possui dados obrigatórios ausentes."),
                    502,
                )

        if not items:
            message = "Nenhum agendamento encontrado."
            if query:
                message = "Nenhum registro foi encontrado para a busca informada."
            return jsonify(appointments=[], message=message)

        return jsonify(appointments=items)

    @app.route("/mock-api/appointments", methods=["GET"])
    def mock_appointments():
        mode = app.config.get("MOCK_API_MODE", "ok")
        if mode == "empty":
            return jsonify(appointments=[])
        if mode == "invalid":
            return "resposta invalida", 200, {"Content-Type": "application/json"}
        if mode == "unavailable":
            return jsonify(error="serviço indisponível"), 503
        if mode == "missing_fields":
            return jsonify(appointments=[{"paciente": "Maria Silva"}])

        query = request.args.get("q", "").strip().lower()
        try:
            db = get_db()
            sql = """
                SELECT paciente, cpf, medico, especialidade, data, horario, convenio, status
                FROM appointments
            """
            params = ()
            if query:
                like = f"%{query}%"
                sql += """
                    WHERE lower(paciente) LIKE ?
                       OR lower(cpf) LIKE ?
                       OR lower(medico) LIKE ?
                """
                params = (like, like, like)
            sql += " ORDER BY data, horario"
            rows = db.execute(sql, params).fetchall()
        except Exception:
            app.logger.exception("Erro ao buscar agendamentos no banco de dados")
            return jsonify(error="erro de banco de dados"), 503

        return jsonify(appointments=[dict(row) for row in rows])

    @app.cli.command("init-db")
    def init_db_command():
        init_db(seed=True)
        print("Banco de dados inicializado com sucesso.")

    return app


def seed_database(db, config):
    password_hash = generate_password_hash(
        config["TEST_USER_PASSWORD"], method="pbkdf2:sha256"
    )
    db.execute(
        """
        INSERT OR IGNORE INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        (config["TEST_USER_USERNAME"], config["TEST_USER_EMAIL"], password_hash),
    )

    today = date.today()
    appointments = [
        (
            "Ana Paula Costa",
            "123.456.789-00",
            "Dra. Helena Martins",
            "Cardiologia",
            (today + timedelta(days=1)).isoformat(),
            "09:00",
            "Unimed",
            "Confirmado",
        ),
        (
            "Bruno Henrique Lima",
            "987.654.321-00",
            "Dr. Rafael Nogueira",
            "Ortopedia",
            (today + timedelta(days=1)).isoformat(),
            "10:30",
            "Particular",
            "Aguardando",
        ),
        (
            "Carla Menezes",
            "456.789.123-10",
            "Dra. Silvia Rocha",
            "Dermatologia",
            (today + timedelta(days=2)).isoformat(),
            "14:00",
            "SulAmérica",
            "Confirmado",
        ),
        (
            "Diego Almeida",
            "321.654.987-20",
            "Dr. Pedro Campos",
            "Neurologia",
            (today + timedelta(days=3)).isoformat(),
            "08:45",
            "Bradesco Saúde",
            "Cancelado",
        ),
    ]
    db.executemany(
        """
        INSERT OR IGNORE INTO appointments
        (paciente, cpf, medico, especialidade, data, horario, convenio, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        appointments,
    )
    db.commit()
