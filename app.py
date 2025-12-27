"""
Flask application entry point for ChoirSynth.

Creates and configures the Flask application.
"""

import logging
import os

from flask import Flask, render_template
from flask_cors import CORS

from choirsynth.api.routes import api_bp
from config import config


def create_app(config_name=None):
    """
    Flask application factory.

    Args:
        config_name: Configuration name ('development', 'production', 'testing').
                    Defaults to FLASK_ENV environment variable or 'development'.

    Returns:
        Configured Flask application.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # Set up CORS
    CORS(app, origins=app.config.get('CORS_ORIGINS', ['*']))

    # Set up logging
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO'))
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )

    # Register blueprints
    app.register_blueprint(api_bp, url_prefix='/api')

    # Main routes
    @app.route('/')
    def index():
        """Render main page."""
        return render_template('index.html')

    @app.route('/analyze')
    def analyze_page():
        """Render analysis page."""
        return render_template('analyze.html')

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return {'error': 'Not found'}, 404

    @app.errorhandler(413)
    def request_entity_too_large(error):
        """Handle file too large errors."""
        max_mb = app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024) // (1024 * 1024)
        return {'error': 'File too large', 'max_size': f'{max_mb}MB'}, 413

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        app.logger.error(f'Internal error: {error}')
        return {'error': 'Internal server error'}, 500

    return app


# Create application instance
app = create_app()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
