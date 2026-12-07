from app.routes.auth_routes import auth_bp
from app.routes.venue_routes import venue_bp
from app.routes.resource_routes import resource_bp
from app.routes.event_routes import event_bp
from app.routes.report_routes import report_bp
from app.routes.attendee_routes import attendee_bp
from app.routes.ticket_routes import ticket_bp
from app.routes.vendor_routes import vendor_bp
from app.routes.finance_routes import finance_bp
from app.routes.notification_routes import notification_bp
from app.routes.analytics_routes import analytics_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(venue_bp)
    app.register_blueprint(resource_bp)
    app.register_blueprint(event_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(attendee_bp)
    app.register_blueprint(ticket_bp)
    app.register_blueprint(vendor_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(analytics_bp)
