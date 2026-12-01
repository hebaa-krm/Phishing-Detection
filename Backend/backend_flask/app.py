# -*- coding: utf-8 -*-
"""
app.py
API Flask du détecteur de phishing.

Routes :
  GET  /health        vérifie que le serveur et le modèle fonctionnent
  POST /analyze       analyse une URL (utilisateur connecté, ou visiteur limité)
  /auth/... /admin/.. /visitor/..   comptes et rôles (voir routes_auth.py)
"""

from flask import Flask, jsonify, request

from routes_auth import auth
from services.auth_service import (analyses_restantes, identifier_appelant,
                                   liberer_analyse_visiteur,
                                   reserver_analyse_visiteur)
from services.database import initialiser_bdd
from services.feature_extractor import extraire_caracteristiques_url
from services.predictor import Predictor
from services.reponses import reponse_erreur
from services.ssl_checker import calculer_sslfinal_state
from services.url_validator import controler_url, UrlInvalide

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024   # corps de requête : 10 Ko maximum

initialiser_bdd()          # crée les tables si besoin
app.register_blueprint(auth)

predictor = Predictor()   # le modèle est chargé une seule fois au démarrage

AVERTISSEMENT = ("Ce résultat est une estimation fournie par un modèle de "
                 "Machine Learning. Ce n'est pas une garantie de sécurité.")


def niveau_risque(proba_phishing):
    """Convertit la probabilité de phishing en niveau de risque."""
    if proba_phishing < 0.35:
        return "Low"
    if proba_phishing < 0.65:
        return "Medium"
    return "High"


@app.route("/health", methods=["GET"])
def health():
    """Route de test : indique que le serveur et le modèle fonctionnent."""
    return jsonify({
        "status": "ok",
        "model": predictor.infos["modele"],
        "nb_variables": len(predictor.variables),
    })


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyse une URL. Utilisateur connecté : illimité. Visiteur : quota limité."""
    # 0) Qui appelle ? (jeton valide, ou identifiant de visiteur)
    appelant = identifier_appelant()
    if appelant is None:
        return reponse_erreur(401, "login_required",
                              "Connectez-vous ou continuez en visiteur")

    # 1) Lire le JSON reçu
    donnees = request.get_json(silent=True)
    if not isinstance(donnees, dict) or "url" not in donnees:
        return reponse_erreur(400, "invalid_request",
                              "Le corps doit être un JSON contenant le champ 'url'")

    # 2) Valider l'URL et vérifier son hôte (protection SSRF)
    try:
        infos = controler_url(donnees["url"])
    except UrlInvalide as erreur:
        return reponse_erreur(400, "invalid_url", str(erreur))

    controle = infos["controle_hote"]
    if controle["statut"] == "interdit":
        return reponse_erreur(400, "forbidden_host",
                              "Cette adresse (interne ou réservée) n'est pas autorisée")

    # 3) Visiteur : réserver une analyse (rendue si l'analyse n'aboutit pas)
    visiteur = appelant["type"] == "visiteur"
    if visiteur and not reserver_analyse_visiteur(appelant["device_id"]):
        return reponse_erreur(403, "visitor_limit",
                              "Limite d'analyses atteinte pour les visiteurs : "
                              "connectez-vous pour continuer")

    reussi = False
    try:
        # 4) Calculer les 9 caractéristiques
        caracteristiques = extraire_caracteristiques_url(infos["url"], infos["hote"])

        resultat_ssl = calculer_sslfinal_state(infos["schema"], infos["hote"])
        if resultat_ssl["valeur"] is None:
            # Aucune valeur n'est inventée : on déclare l'analyse impossible
            return jsonify({
                "status": "unable",
                "url": infos["url"],
                "message": "Analyse impossible : " + resultat_ssl["detail"],
                "disclaimer": AVERTISSEMENT,
            }), 422

        caracteristiques["sslfinal_state"] = resultat_ssl["valeur"]

        notes = ["sslfinal_state : " + resultat_ssl["detail"]]
        if infos["schema"] == "http" and controle["statut"] == "non_resolu":
            notes.append("Le nom de domaine n'a pas pu être résolu : "
                         "l'analyse repose uniquement sur le texte de l'URL")

        # 5) Prédiction
        try:
            resultat = predictor.predire(caracteristiques)
        except ValueError as erreur:
            return reponse_erreur(500, "prediction_error",
                                  "Erreur interne de prédiction : " + str(erreur))

        proba_phishing = resultat["phishing_probability"]
        if resultat["prediction"] == "Phishing":
            confiance = proba_phishing
        else:
            confiance = resultat["legitimate_probability"]

        # 6) Réponse
        reponse = {
            "status": "ok",
            "url": infos["url"],
            "prediction": resultat["prediction"],
            "risk_level": niveau_risque(proba_phishing),
            "phishing_probability": proba_phishing,
            "confidence": confiance,
            "model": predictor.infos["modele"],
            "features": caracteristiques,
            "notes": notes,
            "disclaimer": AVERTISSEMENT,
            "role": "visitor" if visiteur else appelant["utilisateur"]["role"],
        }
        if visiteur:
            reponse["visitor_remaining"] = analyses_restantes(appelant["device_id"])
        reussi = True
        return jsonify(reponse)
    finally:
        if visiteur and not reussi:
            liberer_analyse_visiteur(appelant["device_id"])


# --- Erreurs gérées par Flask : toujours répondre en JSON ---

@app.errorhandler(404)
def non_trouve(_erreur):
    return reponse_erreur(404, "not_found", "Route introuvable")


@app.errorhandler(405)
def methode_interdite(_erreur):
    return reponse_erreur(405, "method_not_allowed", "Méthode non autorisée")


@app.errorhandler(413)
def corps_trop_gros(_erreur):
    return reponse_erreur(413, "payload_too_large", "Requête trop volumineuse")


@app.errorhandler(500)
def erreur_interne(_erreur):
    return reponse_erreur(500, "internal_error", "Erreur interne du serveur")


if __name__ == "__main__":
    # 127.0.0.1 : accessible seulement depuis ton ordinateur.
    # debug=False : le mode debug de Flask ne doit pas rester actif.
    # Après une modification du code, relance le serveur à la main (Ctrl+C).
    app.run(host="127.0.0.1", port=5000, debug=False)