# -*- coding: utf-8 -*-
"""
routes_auth.py
Routes des comptes :
  POST   /auth/login            connexion
  GET    /auth/me               informations du compte connecté
  GET    /visitor/status        analyses restantes d'un visiteur
  POST   /admin/users           création d'un utilisateur (admin)
  GET    /admin/users           liste des comptes (admin)
  DELETE /admin/users/<id>      suppression d'un utilisateur (admin)

Il n'y a PAS d'inscription publique : seuls les admins créent des comptes.
"""

from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash

import config
from services.auth_service import (
    DonneesInvalides, EmailDejaUtilise, HASH_FACTICE, admin_requis,
    analyses_restantes, cle_tentatives, creer_jeton, creer_utilisateur,
    device_id_valide, effacer_echecs, jeton_requis, lister_utilisateurs,
    noter_echec, supprimer_utilisateur, trop_d_echecs, trouver_par_email,
    trouver_par_id, utilisateur_public, valider_inscription)
from services.reponses import reponse_erreur

auth = Blueprint("auth", __name__)


def _lire_json():
    donnees = request.get_json(silent=True)
    return donnees if isinstance(donnees, dict) else None


@auth.route("/auth/login", methods=["POST"])
def login():
    """Connexion par email et mot de passe."""
    donnees = _lire_json()
    if donnees is None:
        return reponse_erreur(400, "invalid_request", "Le corps doit être un JSON")
    email = donnees.get("email")
    mot_de_passe = donnees.get("password")
    if not isinstance(email, str) or not isinstance(mot_de_passe, str):
        return reponse_erreur(400, "invalid_data",
                              "Email et mot de passe sont obligatoires")

    email = email.strip().lower()
    cle = cle_tentatives(email)
    if trop_d_echecs(cle):
        return reponse_erreur(429, "too_many_attempts",
                              "Trop de tentatives, réessayez dans quelques minutes")

    utilisateur = trouver_par_email(email)
    # Même travail de hachage si l'email n'existe pas (voir HASH_FACTICE)
    hache = utilisateur["mot_de_passe_hash"] if utilisateur else HASH_FACTICE
    correct = len(mot_de_passe) <= 128 and check_password_hash(hache, mot_de_passe)

    if utilisateur is None or not correct:
        noter_echec(cle)
        return reponse_erreur(401, "invalid_credentials",
                              "Email ou mot de passe incorrect")

    effacer_echecs(cle)
    return jsonify({"status": "ok", "token": creer_jeton(utilisateur["id"]),
                    "user": utilisateur_public(utilisateur)})


@auth.route("/auth/me", methods=["GET"])
@jeton_requis
def me():
    """Retourne le compte connecté (utile pour vérifier une session)."""
    return jsonify({"status": "ok", "user": utilisateur_public(g.utilisateur)})


@auth.route("/visitor/status", methods=["GET"])
def visitor_status():
    """Nombre d'analyses restantes pour un visiteur (en-tête X-Device-Id)."""
    device_id = request.headers.get("X-Device-Id", "").strip()
    if not device_id_valide(device_id):
        return reponse_erreur(401, "visitor_id_required",
                              "Identifiant de visiteur manquant ou invalide")
    return jsonify({"status": "ok", "max": config.VISITEUR_MAX_ANALYSES,
                    "remaining": analyses_restantes(device_id)})


@auth.route("/admin/users", methods=["POST"])
@admin_requis
def admin_creer_utilisateur():
    """Un admin crée un compte utilisateur. Le rôle est TOUJOURS user."""
    donnees = _lire_json()
    if donnees is None:
        return reponse_erreur(400, "invalid_request", "Le corps doit être un JSON")
    try:
        nom, email, mot_de_passe = valider_inscription(
            donnees.get("name"), donnees.get("email"), donnees.get("password"))
    except DonneesInvalides as erreur:
        return reponse_erreur(400, "invalid_data", str(erreur))

    try:
        id_utilisateur = creer_utilisateur(nom, email, mot_de_passe, "user")
    except EmailDejaUtilise:
        return reponse_erreur(409, "email_taken",
                              "Un compte existe déjà avec cet email")
    return jsonify({"status": "ok", "user": utilisateur_public(
        trouver_par_id(id_utilisateur))}), 201


@auth.route("/admin/users", methods=["GET"])
@admin_requis
def admin_lister_utilisateurs():
    """Liste des comptes (sans mots de passe)."""
    return jsonify({"status": "ok", "users": [
        utilisateur_public(ligne) for ligne in lister_utilisateurs()]})


@auth.route("/admin/users/<int:id_utilisateur>", methods=["DELETE"])
@admin_requis
def admin_supprimer_utilisateur(id_utilisateur):
    """Un admin supprime un compte utilisateur (jamais un admin, jamais soi-même)."""
    if id_utilisateur == g.utilisateur["id"]:
        return reponse_erreur(400, "invalid_request",
                              "Vous ne pouvez pas supprimer votre propre compte")
    cible = trouver_par_id(id_utilisateur)
    if cible is None:
        return reponse_erreur(404, "not_found", "Utilisateur introuvable")
    if cible["role"] == "admin":
        return reponse_erreur(403, "forbidden",
                              "Un compte administrateur ne peut pas être supprimé ici")
    supprimer_utilisateur(id_utilisateur)
    return jsonify({"status": "ok"})