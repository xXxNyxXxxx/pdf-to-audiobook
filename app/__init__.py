from flask import Flask
from flask_wtf.csrf import CSRFProtect
from config import Config

csrf = CSRFProtect()


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure runtime directories exist
    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)
    app.config["AUDIO_FOLDER"].mkdir(parents=True, exist_ok=True)

    csrf.init_app(app)

    from app.routes import main_bp
    app.register_blueprint(main_bp)

    return app