"""
database.py — Connexion MongoDB (local ou Atlas selon la variable MONGO_URI).
Un client MongoDB est créé une seule fois (singleton) pour éviter les reconnexions
à chaque requête Flask.
"""
import os
import sys
import logging
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

logger  = logging.getLogger(__name__)
DB_NAME = "station_meteo_agricole"

# Singleton client
_client: MongoClient | None = None


def _get_client() -> MongoClient:
    global _client
    if _client is None:
        uri     = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    """Retourne la base de données. Lève une exception si MongoDB est injoignable."""
    try:
        client = _get_client()
        client.admin.command("ping")
        return client[DB_NAME]
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        logger.critical(f"Impossible de se connecter à MongoDB : {e}")
        print("❌  Impossible de se connecter à MongoDB.")
        sys.exit(1)


def init_db():
    """Initialise les index MongoDB pour de meilleures performances."""
    db = get_db()

    # Index sur mesures
    db.mesures.create_index(
        [("username", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_user_ts"
    )
    db.mesures.create_index(
        [("capteur_id", ASCENDING), ("timestamp", ASCENDING)],
        name="idx_capteur_timestamp"
    )
    db.mesures.create_index(
        [("parcelle", ASCENDING), ("type", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_parcelle_type_ts"
    )
    db.mesures.create_index([("timestamp", ASCENDING)], name="idx_timestamp")

    # Index sur alertes
    db.alertes.create_index(
        [("username", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_alertes_user_ts"
    )
    db.alertes.create_index([("niveau", ASCENDING)], name="idx_alertes_niveau")

    # Index sur capteurs
    db.capteurs.create_index(
        [("username", ASCENDING), ("parcelle", ASCENDING)],
        name="idx_capteurs_user_parcelle"
    )

    # Index sur utilisateurs
    db.utilisateurs.create_index([("username", ASCENDING)], unique=True, name="idx_users_username")
    db.utilisateurs.create_index([("email", ASCENDING)], unique=True, sparse=True, name="idx_users_email")

    # Index sur recommandations
    db.recommandations.create_index(
        [("username", ASCENDING), ("parcelle", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_reco_user_parcelle_ts"
    )

    print("✅  Index MongoDB créés/vérifiés.")
    return db
