"""
simulator.py — Simule les capteurs IoT pour toutes les parcelles enregistrées.
- Tourne dans un thread daemon toutes les 60 secondes
- Expose generer_mesures_parcelle() pour une génération immédiate à l'ajout
"""
import threading
import time
import random
import logging
from datetime import datetime, timezone
from app.database import get_db
from app.alertes import analyser_et_sauvegarder

logger = logging.getLogger(__name__)

PLAGES = {
    "temperature": {"min": 18.0, "max": 42.0, "unite": "°C",  "fluctuation": 1.5},
    "humidite":    {"min": 20.0, "max": 95.0, "unite": "%",   "fluctuation": 3.0},
    "ph_sol":      {"min": 5.5,  "max": 8.5,  "unite": "pH",  "fluctuation": 0.2},
}
TYPES_CAPTEURS = ["temperature", "humidite", "ph_sol"]
_etat: dict = {}


def _valeur_initiale(t: str) -> float:
    p      = PLAGES[t]
    centre = (p["min"] + p["max"]) / 2
    return round(random.uniform(centre - 5, centre + 5), 2)


def _prochaine_valeur(key: str, t: str) -> float:
    p = PLAGES[t]
    if key not in _etat:
        _etat[key] = _valeur_initiale(t)
    v = _etat[key] + random.uniform(-p["fluctuation"], p["fluctuation"])
    v = round(max(p["min"], min(p["max"], v)), 2)
    _etat[key] = v
    return v


def generer_mesures_parcelle(username: str, nom_parcelle: str) -> None:
    """
    Génère immédiatement les premières mesures pour une parcelle.
    Appelé dès qu'une parcelle est ajoutée, sans attendre le cycle de 60s.
    """
    try:
        db      = get_db()
        now     = datetime.now(timezone.utc)
        mesures = []

        for type_cap in TYPES_CAPTEURS:
            cap_key = f"{username}_{nom_parcelle}_{type_cap}".replace(" ", "_")
            valeur  = _prochaine_valeur(cap_key, type_cap)

            db.capteurs.update_one(
                {"capteur_id": cap_key, "username": username},
                {"$setOnInsert": {
                    "capteur_id": cap_key,
                    "parcelle":   nom_parcelle,
                    "type":       type_cap,
                    "username":   username,
                }},
                upsert=True,
            )

            mesures.append({
                "capteur_id": cap_key,
                "parcelle":   nom_parcelle,
                "username":   username,
                "type":       type_cap,
                "valeur":     valeur,
                "unite":      PLAGES[type_cap]["unite"],
                "timestamp":  now,
            })

        if mesures:
            db.mesures.insert_many(mesures)
            print(f"[{now.strftime('%H:%M:%S')}] ✅ Parcelle '{nom_parcelle}' : {len(mesures)} mesures initiales insérées.")
            analyser_et_sauvegarder(mesures)

    except Exception as e:
        logger.error(f"[Simulateur] generer_mesures_parcelle : {e}", exc_info=True)


def _inserer_mesures() -> None:
    try:
        db    = get_db()
        users = list(db.utilisateurs.find(
            {"role": "user"},
            {"_id": 0, "username": 1, "parcelles": 1}
        ))

        parcelles_actives = [
            {"username": u["username"], "nom": p}
            for u in users
            for p in u.get("parcelles", [])
        ]

        if not parcelles_actives:
            logger.debug("Simulateur : aucune parcelle active.")
            return

        mesures = []
        now     = datetime.now(timezone.utc)

        for parc in parcelles_actives:
            username     = parc["username"]
            nom_parcelle = parc["nom"]

            for type_cap in TYPES_CAPTEURS:
                cap_key = f"{username}_{nom_parcelle}_{type_cap}".replace(" ", "_")
                valeur  = _prochaine_valeur(cap_key, type_cap)

                db.capteurs.update_one(
                    {"capteur_id": cap_key, "username": username},
                    {"$setOnInsert": {
                        "capteur_id": cap_key,
                        "parcelle":   nom_parcelle,
                        "type":       type_cap,
                        "username":   username,
                    }},
                    upsert=True,
                )

                mesures.append({
                    "capteur_id": cap_key,
                    "parcelle":   nom_parcelle,
                    "username":   username,
                    "type":       type_cap,
                    "valeur":     valeur,
                    "unite":      PLAGES[type_cap]["unite"],
                    "timestamp":  now,
                })

        if mesures:
            db.mesures.insert_many(mesures)
            print(
                f"[{now.strftime('%H:%M:%S')}] ✅ {len(mesures)} mesures insérées "
                f"({len(parcelles_actives)} parcelle(s))."
            )
            analyser_et_sauvegarder(mesures)

    except Exception as e:
        logger.error(f"[Simulateur] Erreur : {e}", exc_info=True)
        print(f"[Simulateur] ⚠️ Erreur : {e}")


def _boucle(intervalle: int) -> None:
    print(f"🚀  Simulateur démarré (intervalle : {intervalle}s).")
    _inserer_mesures()
    while True:
        time.sleep(intervalle)
        _inserer_mesures()


def demarrer_simulateur(intervalle_secondes: int = 60) -> threading.Thread:
    t = threading.Thread(
        target=_boucle,
        args=(intervalle_secondes,),
        daemon=True,
        name="SimulateurIoT",
    )
    t.start()
    return t
