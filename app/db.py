import sqlite3

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente TEXT NOT NULL,
    cpf TEXT NOT NULL,
    medico TEXT NOT NULL,
    especialidade TEXT NOT NULL,
    data TEXT NOT NULL,
    horario TEXT NOT NULL,
    convenio TEXT NOT NULL,
    status TEXT NOT NULL,
    UNIQUE (cpf, medico, data, horario)
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed=False):
    db = get_db()
    db.executescript(SCHEMA)
    if seed:
        from . import seed_database

        seed_database(db, current_app.config)
    db.commit()

