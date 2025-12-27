"""
Configuration classes for ChoirSynth.

Provides environment-specific configuration settings.
"""

import os
from pathlib import Path


class Config:
    """Base configuration class."""

    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # Directories
    BASE_DIR = Path(__file__).parent
    UPLOAD_FOLDER = BASE_DIR / 'uploads'
    OUTPUT_FOLDER = BASE_DIR / 'outputs'
    MODEL_FOLDER = BASE_DIR / 'models'

    # File upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'musicxml', 'xml', 'midi', 'mid'}

    # Temporary file management
    TEMP_FILE_LIFETIME = 24 * 3600  # 24 hours (seconds)
    CLEANUP_INTERVAL = 3600  # 1 hour

    # Synthesis settings
    DEFAULT_SYNTHESIS_METHOD = 'sine'
    AUDIO_SAMPLE_RATE = 44100
    AUDIO_BIT_DEPTH = 16

    # DiffSinger (Phase 2)
    DIFFSINGER_MODEL_DIR = MODEL_FOLDER / 'diffsinger'

    # OpenUTAU (Phase 2)
    OPENUTAU_CLI_PATH = os.environ.get('OPENUTAU_CLI_PATH', '/usr/local/bin/OpenUtau.CLI')
    VOICEBANK_DIR = MODEL_FOLDER / 'voicebanks'

    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = BASE_DIR / 'logs' / 'choirsynth.log'

    # CORS
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',')

    @staticmethod
    def init_app(app):
        """Initialize application with configuration."""
        # Create necessary directories
        Config.UPLOAD_FOLDER.mkdir(exist_ok=True)
        Config.OUTPUT_FOLDER.mkdir(exist_ok=True)
        Config.MODEL_FOLDER.mkdir(exist_ok=True)
        (Config.BASE_DIR / 'logs').mkdir(exist_ok=True)


class DevelopmentConfig(Config):
    """Development environment configuration."""

    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration."""

    DEBUG = False
    TESTING = False
    SECRET_KEY = os.environ.get('SECRET_KEY')  # Required in production

    @classmethod
    def init_app(cls, app):
        """Initialize application for production."""
        Config.init_app(app)

        # Set up production logging
        import logging
        from logging.handlers import RotatingFileHandler

        # Ensure log directory exists
        log_dir = cls.BASE_DIR / 'logs'
        log_dir.mkdir(exist_ok=True)

        file_handler = RotatingFileHandler(
            cls.LOG_FILE,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=10
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        ))

        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)


class TestingConfig(Config):
    """Testing environment configuration."""

    TESTING = True
    DEBUG = True

    # Use temporary directories for testing
    UPLOAD_FOLDER = Path('/tmp/choirsynth_test/uploads')
    OUTPUT_FOLDER = Path('/tmp/choirsynth_test/outputs')

    # Smaller file size limit for testing
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1MB


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
