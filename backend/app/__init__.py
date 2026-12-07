from flask import Flask, jsonify
from sqlalchemy import event as sa_event
from sqlalchemy.engine import Engine
from werkzeug.exceptions import HTTPException
from app.config import Config
from app.extensions import cors, db, jwt, migrate
from app.routes import register_blueprints
from app.utils.errors import ServiceError


@sa_event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_app(config_class=Config, seed_on_init: bool = True):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})

    # Import models so SQLAlchemy metadata discovers every table
    import importlib
    importlib.import_module("app.models")

    register_blueprints(app)

    @app.errorhandler(ServiceError)
    def handle_service_error(err: ServiceError):
        payload = {"error": err.message, "status": err.status_code}
        if err.details is not None:
            payload["details"] = err.details
        return jsonify(payload), err.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.description, "status": err.code}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        return jsonify({"error": f"Internal server error: {str(err)}", "status": 500}), 500

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        return jsonify({"error": f"Authentication required: {reason}", "status": 401}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"error": f"Invalid authentication token: {reason}", "status": 401}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Authentication token has expired.", "status": 401}), 401

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "EventSphere API"})

    with app.app_context():
        db.create_all()
        if seed_on_init and not app.config.get("TESTING", False):
            from app.utils.seed import seed_milestone1_data

            seed_milestone1_data()

    if not app.config.get("TESTING", False):
        _start_reminder_scheduler(app)

    return app


_scheduler = None


def _start_reminder_scheduler(app):
    global _scheduler
    if _scheduler is not None:
        return
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from app.services.notification_service import run_scheduled_event_reminders

        def _job():
            with app.app_context():
                run_scheduled_event_reminders(days_ahead=2)

        _scheduler = BackgroundScheduler(daemon=True)
        _scheduler.add_job(_job, "interval", minutes=30, id="eventsphere_reminders")
        _scheduler.start()
    except Exception:
        pass
