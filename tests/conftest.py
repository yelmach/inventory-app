import os

os.environ.update({
    "PYTHON_DOTENV_DISABLED": "1",
    "INVENTORY_HOST": "127.0.0.1",
    "INVENTORY_PORT": "8080",
    "INVENTORY_DB_HOST": "127.0.0.1",
    "INVENTORY_DB_PORT": "15432",
    "INVENTORY_DB_NAME": "code_keeper_test",
    "INVENTORY_DB_USER": "test_user",
    "INVENTORY_DB_PASSWORD": "test_password",
})

import pytest
from app import create_app


@pytest.fixture
def app():
    return create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "AUTO_CREATE_TABLES": False,
    })


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def database_app():
    from uuid import uuid4
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    from app.database import db

    url = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+psycopg2://test_user:test_password@127.0.0.1:15432/code_keeper_test",
    )
    assert make_url(url).database.endswith("_test"), "Use a disposable database ending in _test"
    schema = "test_" + uuid4().hex
    admin = create_engine(url, connect_args={"connect_timeout": 5})
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    application = None
    try:
        application = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": url,
            "SQLALCHEMY_ENGINE_OPTIONS": {
                "connect_args": {"options": f"-csearch_path={schema}", "connect_timeout": 5},
            },
        })
        application.config["TEST_SCHEMA"] = schema
        yield application
    finally:
        if application is not None:
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
