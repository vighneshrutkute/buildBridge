"""app.py – Application factory for BuildBridge.

Wires all blueprints, context processors, error handlers, and database teardown.
"""
import os
import logging
from flask import Flask, render_template, g, jsonify, request
from config import Config
from db import init_app, init_db
from security import generate_csrf_token
from icons import get_category_svg
from dsa.geo import format_city_distance
from locations import get_states

def create_app(config_class=Config, test_config=None):
    """Create and configure Flask application instance."""
    app = Flask(__name__)
    if isinstance(config_class, dict):
        app.config.from_object(Config)
        app.config.from_mapping(config_class)
    else:
        app.config.from_object(config_class)
        if test_config:
            app.config.from_mapping(test_config)

    # Configure basic logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )

    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Database teardown registration
    init_app(app)

    # Register Jinja global helpers (accessible inside macros and templates)
    app.jinja_env.globals['category_svg'] = get_category_svg
    app.jinja_env.globals['csrf_token'] = generate_csrf_token
    app.jinja_env.globals['format_city_distance'] = format_city_distance

    # Context processors for templates
    @app.context_processor
    def inject_template_globals():
        return {
            'csrf_token': generate_csrf_token,
            'category_svg': get_category_svg,
            'format_city_distance': format_city_distance,
            'india_states': get_states(),
            'current_user': getattr(g, 'user', None),
            'unread_notifications_count': getattr(g, 'unread_notifications_count', 0),
        }

    # Register all application blueprints
    from auth import bp as auth_bp
    from listings import bp as listings_bp
    from requests_bp import bp as requests_bp
    from exchanges import bp as exchanges_bp
    from api import api_bp
    from judge import bp as judge_bp
    from admin import bp as admin_bp
    from pages import bp as pages_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(requests_bp)
    app.register_blueprint(exchanges_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(judge_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(pages_bp)

    # Global Error Handlers
    @app.errorhandler(404)
    def handle_not_found(e):
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({'error': 'Resource not found'}), 404
        return render_template('pages/404.html'), 404

    @app.errorhandler(500)
    def handle_server_error(e):
        app.logger.error(f"Internal Server Error: {e}", exc_info=True)
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({'error': 'Internal server error'}), 500
        return render_template('pages/500.html'), 500

    return app

if __name__ == '__main__':
    application = create_app()
    application.run(host='0.0.0.0', port=5001, debug=True)
