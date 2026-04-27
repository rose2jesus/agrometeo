import os
import logging
from flask import Flask
from flask_session import Session

# Configuration du logging applicatif
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s : %(message)s",
    datefmt="%H:%M:%S",
)


def create_app() -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    # Clé secrète — obligatoirement via variable d'environnement en production
    secret = os.environ.get("SECRET_KEY")
    if not secret:
        logging.warning("⚠️  SECRET_KEY non définie, utilisation d'une clé par défaut (non sécurisé).")
        secret = "agrometeo-secret-dev-only-changez-en-prod"
    app.config["SECRET_KEY"] = secret

    # Sessions serveur (filesystem)
    sessions_dir = os.path.join(os.path.dirname(__file__), "../.flask_sessions")
    os.makedirs(sessions_dir, exist_ok=True)
    app.config["SESSION_TYPE"]      = "filesystem"
    app.config["SESSION_FILE_DIR"]  = sessions_dir
    app.config["SESSION_PERMANENT"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    # En production HTTPS, activer : app.config["SESSION_COOKIE_SECURE"] = True
    Session(app)

    from app.routes import bp
    app.register_blueprint(bp)

    return app
