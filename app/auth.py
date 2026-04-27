"""
auth.py — Authentification complète avec MongoDB + inscription réelle.
Mots de passe hashés avec werkzeug.security.
"""
import logging
import re
from flask import session, redirect, url_for
from functools import wraps
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import get_db

logger = logging.getLogger(__name__)

SESSIONS_ACTIVES: dict = {}

# Regex validation username : lettres, chiffres, underscore, 3-30 caractères
_RE_USERNAME = re.compile(r"^[a-zA-Z0-9_]{3,30}$")


def init_admin() -> None:
    try:
        db = get_db()
        if not db.utilisateurs.find_one({"username": "admin"}):
            db.utilisateurs.insert_one({
                "username":          "admin",
                "nom_complet":       "Administrateur",
                "email":             "admin@agrometeo.sn",
                "mot_de_passe_hash": generate_password_hash("Admin@2025"),
                "role":              "admin",
                "avatar":            "👨‍💼",
                "date_inscription":  datetime.now(timezone.utc),
                "parcelles":         [],
                "quota_parcelles":   99,
            })
            print("✅  Admin créé — login: admin / Admin@2025")
        else:
            print("✅  Admin existant.")
    except Exception as e:
        logger.error(f"Erreur init admin: {e}")


def enregistrer_connexion(username: str) -> None:
    now = datetime.now(timezone.utc)
    SESSIONS_ACTIVES[username] = {
        "depuis":            now,
        "derniere_activite": now,
    }


def supprimer_connexion(username: str) -> None:
    SESSIONS_ACTIVES.pop(username, None)


def mettre_a_jour_activite(username: str) -> None:
    if username in SESSIONS_ACTIVES:
        SESSIONS_ACTIVES[username]["derniere_activite"] = datetime.now(timezone.utc)


def get_sessions_actives() -> list:
    db      = get_db()
    resultat = []
    for username, info in SESSIONS_ACTIVES.items():
        user = db.utilisateurs.find_one(
            {"username": username},
            {"_id": 0, "mot_de_passe_hash": 0}
        )
        if not user:
            continue
        depuis    = info["depuis"]
        duree_min = int((datetime.now(timezone.utc) - depuis).total_seconds() / 60)
        resultat.append({
            "username":        username,
            "nom_complet":     user.get("nom_complet", username),
            "email":           user.get("email", ""),
            "role":            user.get("role", "user"),
            "avatar":          user.get("avatar", "👤"),
            "depuis":          depuis.strftime("%H:%M:%S"),
            "duree_min":       duree_min,
            "nb_parcelles":    len(user.get("parcelles", [])),
            "quota_parcelles": user.get("quota_parcelles", 3),
        })
    return resultat


def inscrire_utilisateur(nom_complet: str, username: str, email: str, mot_de_passe: str) -> tuple[bool, str]:
    try:
        db       = get_db()
        username = username.strip().lower()
        email    = email.strip().lower()

        # Validation du username
        if not _RE_USERNAME.match(username):
            return False, "Nom d'utilisateur invalide (3-30 caractères, lettres/chiffres/_)."
        if username == "admin":
            return False, "Ce nom d'utilisateur est réservé."

        # Validation email basique
        if "@" not in email or "." not in email.split("@")[-1]:
            return False, "Adresse email invalide."

        # Validation mot de passe
        if len(mot_de_passe) < 6:
            return False, "Le mot de passe doit contenir au moins 6 caractères."

        # Unicité
        if db.utilisateurs.find_one({"username": username}):
            return False, "Ce nom d'utilisateur est déjà pris."
        if db.utilisateurs.find_one({"email": email}):
            return False, "Cette adresse email est déjà utilisée."

        quota = get_quota_defaut()
        db.utilisateurs.insert_one({
            "username":          username,
            "nom_complet":       nom_complet.strip(),
            "email":             email,
            "mot_de_passe_hash": generate_password_hash(mot_de_passe),
            "role":              "user",
            "avatar":            "👩‍🌾",
            "date_inscription":  datetime.now(timezone.utc),
            "parcelles":         [],
            "quota_parcelles":   quota,
        })
        return True, ""
    except Exception as e:
        logger.error(f"Erreur inscription: {e}")
        return False, f"Erreur serveur : {e}"


def verifier_identifiants(username: str, mot_de_passe: str):
    try:
        db   = get_db()
        user = db.utilisateurs.find_one({"username": username.strip().lower()})
        if user and check_password_hash(user["mot_de_passe_hash"], mot_de_passe):
            return user
        return None
    except Exception:
        return None


def get_quota_defaut() -> int:
    try:
        db  = get_db()
        cfg = db.config.find_one({"cle": "quota_parcelles_defaut"})
        return cfg["valeur"] if cfg else 3
    except Exception:
        return 3


def set_quota_defaut(valeur: int) -> None:
    try:
        db = get_db()
        db.config.update_one(
            {"cle": "quota_parcelles_defaut"},
            {"$set": {"valeur": valeur}},
            upsert=True,
        )
    except Exception as e:
        logger.error(f"Erreur set_quota: {e}")


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("main.login"))
        mettre_a_jour_activite(session["username"])
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("main.login"))
        if session.get("role") != "admin":
            return redirect(url_for("main.dashboard"))
        mettre_a_jour_activite(session["username"])
        return f(*args, **kwargs)
    return decorated
