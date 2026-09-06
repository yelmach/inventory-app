from flask import Flask, jsonify
from sqlalchemy.exc import SQLAlchemyError

from .movie_routes import movies_blueprint
from .config import Config
from .database import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)

    app.register_blueprint(movies_blueprint)

    @app.get("/health")
    def healthcheck():
        return jsonify(status="ok"), 200

    @app.errorhandler(400)
    def handle_bad_request(error):
        return jsonify(error=error.description or "Bad request"), 400

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify(error="Not found"), 404

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        db.session.rollback()
        app.logger.exception("Database operation failed")
        return jsonify(error="Database operation failed"), 500

    if app.config.get("AUTO_CREATE_TABLES", True):
        with app.app_context():
            db.create_all()

    return app
