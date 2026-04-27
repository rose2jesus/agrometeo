# 🌾 Station Météo Agricole — AgroMétéo

## TP Internet des Objets — MongoDB + Python + Flask

---

## 📁 Structure du projet

```
agrometeo/
├── main.py                  ← Point d'entrée (développement local)
├── wsgi.py                  ← Point d'entrée Gunicorn (production)
├── requirements.txt         ← Dépendances Python
├── .env.example             ← Modèle de configuration
├── .gitignore
├── Dockerfile
├── render.yaml              ← Configuration déploiement Render
├── app/
│   ├── __init__.py          ← Fabrique Flask + logging
│   ├── database.py          ← Connexion MongoDB (singleton + index)
│   ├── auth.py              ← Authentification + validation
│   ├── simulator.py         ← Simulateur capteurs IoT (thread)
│   ├── routes.py            ← Routes Flask + API REST sécurisée
│   └── alertes.py           ← Moteur d'alertes agronomiques
├── templates/
│   ├── index.html           ← Dashboard utilisateur
│   ├── login.html           ← Connexion / inscription
│   └── admin.html           ← Panneau administrateur
└── static/
    ├── style.css
    ├── login.css
    ├── admin.css
    ├── app.js               ← JS dashboard (Chart.js + fetch API)
    └── admin.js
```

---

## ⚙️ Prérequis

- Python 3.11 ou supérieur
- MongoDB 6.0+ (local) ou MongoDB Atlas (cloud)
- pip

---

## 🔧 Installation

### 1 — Cloner et créer l'environnement virtuel

```bash
cd agrometeo
python3 -m venv venv
source venv/bin/activate        # Linux/macOS
# ou : venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

### 2 — Configurer les variables d'environnement

```bash
cp .env.example .env
# Éditez .env avec votre URI MongoDB et une SECRET_KEY forte
```

### 3 — Lancer le serveur (développement)

```bash
python main.py
```

Ouvrez : **http://localhost:5000**
Compte admin par défaut : `admin` / `Admin@2025`

---

## 🗄️ Base de données MongoDB

### Collections

| Collection | Description |
|---|---|
| `utilisateurs` | Comptes + rôles + parcelles assignées |
| `capteurs` | Capteurs IoT par utilisateur et parcelle |
| `mesures` | Données temps réel des capteurs |
| `alertes` | Alertes automatiques et manuelles |
| `recommandations` | Conseils agronomiques générés |
| `config` | Configuration globale (quota, etc.) |

### Index créés automatiquement

- `mesures` : (username, timestamp), (capteur_id, timestamp), (parcelle, type, timestamp)
- `alertes` : (username, timestamp), (niveau)
- `capteurs` : (username, parcelle)
- `utilisateurs` : username (unique), email (unique)

---

## 🔌 API REST

| Méthode | URL | Description |
|---|---|---|
| GET | `/api/status` | État connexion + nb mesures/capteurs |
| GET | `/api/parcelles` | Parcelles de l'utilisateur |
| GET | `/api/mes_parcelles` | Détail des parcelles |
| POST | `/api/ajouter_parcelle` | Créer une nouvelle parcelle |
| GET | `/api/capteurs` | Liste des capteurs |
| GET | `/api/mesures` | Mesures filtrables (parcelle, type, limite) |
| GET | `/api/anomalies` | Humidité < 30% |
| GET | `/api/alertes` | Alertes filtrables (niveau, parcelle) |
| GET | `/api/alertes/resume` | Compteurs alertes 1h |
| POST | `/api/ajouter_alerte` | Alerte manuelle complète |
| POST | `/api/alerte_manuelle` | Alerte manuelle rapide |
| GET | `/api/stats/temperature` | Agrégation 24h par parcelle |
| GET | `/api/evolution` | Évolution horaire par capteur |
| GET | `/api/recommandations` | Recommandations agronomiques |

---

## 🔒 Sécurité

- Mots de passe hashés avec `werkzeug.security` (PBKDF2)
- Sessions serveur (filesystem) avec cookie HttpOnly + SameSite=Lax
- Isolation des données par utilisateur (`username` filtré côté serveur)
- Validation des entrées (username, email, longueur des champs)
- Protection XSS via `escHtml()` côté JS

---

## 🚀 Déploiement (Render)

1. Poussez le code sur GitHub
2. Créez un **Web Service** sur Render en pointant sur le repo
3. Ajoutez les variables d'environnement : `MONGO_URI`, `SECRET_KEY`
4. La commande de démarrage est déjà dans `render.yaml`

---

## 👩‍💻 Auteur

Projet réalisé dans le cadre du TP IoT — Licence AgroTic  
UFR SFI — Université Sine Saloum El Hadj Ibrahima Niass  
Année académique 2024–2025
