# -*- coding: utf-8 -*-
"""
auth_service.py
Comptes utilisateurs : validation, mots de passe hachés, jetons de connexion,
rôles (user / admin), visiteurs limités et limitation des tentatives.
"""

import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from functools import wraps
import config
from services.database import executer
from services.reponses import reponse_erreur
from flask import g, request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import generate_password_hash

import config
from services.database import executer
from services.reponses import reponse_erreur

DUREE_JETON_SECONDES = 7 * 24 * 3600   # un jeton est valable 7 jours
MAX_ECHECS = 5                         # échecs de connexion autorisés...
FENETRE_ECHECS = 300                   # ... pendant 5 minutes
METHODE_HASH = "pbkdf2:sha256"
MOTIF_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MOTIF_DEVICE_ID = re.compile(r"^[A-Za-z0-9-]{16,64}$")

# Hachage factice : utilisé quand l'email n'existe pas, pour que le temps de
# réponse soit le même et ne révèle pas quels emails sont inscrits.
HASH_FACTICE = generate_password_hash("mot-de-passe-factice", method=METHODE_HASH)

_secret_en_memoire = None
_echecs = {}   # clé "adresse|email" -> liste d'instants des échecs


class DonneesInvalides(ValueError):
    """Les données reçues sont refusées (message lisible)."""


class EmailDejaUtilise(Exception):
    """Un compte existe déjà avec cet email."""


# ---------- Validation ----------

def valider_inscription(nom, email, mot_de_passe):
    """Vérifie et nettoie les données d'un compte. Retourne (nom, email, mot_de_passe)."""
    if (not isinstance(nom, str) or not isinstance(email, str)
            or not isinstance(mot_de_passe, str)):
        raise DonneesInvalides("Nom, email et mot de passe sont obligatoires")

    nom = " ".join(nom.split())
    email = email.strip().lower()

    if not 2 <= len(nom) <= 50:
        raise DonneesInvalides("Le nom doit contenir de 2 à 50 caractères")
    if len(email) > 254 or not MOTIF_EMAIL.match(email):
        raise DonneesInvalides("L'adresse email n'est pas valide")
    if not 8 <= len(mot_de_passe) <= 128:
        raise DonneesInvalides("Le mot de passe doit contenir de 8 à 128 caractères")
    if not re.search(r"[A-Za-z]", mot_de_passe) or not re.search(r"\d", mot_de_passe):
        raise DonneesInvalides("Le mot de passe doit contenir au moins une lettre "
                               "et un chiffre")
    return nom, email, mot_de_passe


# ---------- Utilisateurs ----------

def utilisateur_public(ligne):
    """Les seules informations qu'on renvoie : jamais le mot de passe haché."""
    return {"id": ligne["id"], "name": ligne["nom"],
            "email": ligne["email"], "role": ligne["role"]}


def trouver_par_email(email):
    return executer("SELECT * FROM utilisateur WHERE email = ?", (email,), "un")


def trouver_par_id(id_utilisateur):
    return executer("SELECT * FROM utilisateur WHERE id = ?",
                    (id_utilisateur,), "un")


def lister_utilisateurs():
    return executer("SELECT * FROM utilisateur ORDER BY id", (), "tous")


def creer_utilisateur(nom, email, mot_de_passe, role="user"):
    """Crée un compte (le mot de passe est haché). Retourne l'identifiant."""
    if role not in ("user", "admin"):
        raise DonneesInvalides("Rôle invalide")
    hache = generate_password_hash(mot_de_passe, method=METHODE_HASH)
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        return executer(
            "INSERT INTO utilisateur (nom, email, mot_de_passe_hash, role, "
            "date_creation) VALUES (?, ?, ?, ?, ?)",
            (nom, email, hache, role, maintenant))
    except sqlite3.IntegrityError:
        raise EmailDejaUtilise() from None


def supprimer_utilisateur(id_utilisateur):
    executer("DELETE FROM utilisateur WHERE id = ?", (id_utilisateur,))


# ---------- Visiteurs (sans compte, quota limité) ----------

def device_id_valide(device_id):
    return isinstance(device_id, str) and MOTIF_DEVICE_ID.match(device_id) is not None


def analyses_restantes(device_id):
    """Nombre d'analyses encore permises à ce visiteur."""
    ligne = executer("SELECT nb_analyses FROM visiteur WHERE device_id = ?",
                     (device_id,), "un")
    utilisees = ligne["nb_analyses"] if ligne else 0
    return max(0, config.VISITEUR_MAX_ANALYSES - utilisees)


def reserver_analyse_visiteur(device_id):
    """
    Réserve une analyse pour ce visiteur. Retourne False si le quota est atteint.
    La mise à jour est faite en une seule requête, donc deux requêtes
    simultanées ne peuvent pas dépasser le quota.
    """
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    executer("INSERT OR IGNORE INTO visiteur (device_id, nb_analyses, date_premiere) "
             "VALUES (?, 0, ?)", (device_id, maintenant))
    modifiees = executer(
        "UPDATE visiteur SET nb_analyses = nb_analyses + 1 "
        "WHERE device_id = ? AND nb_analyses < ?",
        (device_id, config.VISITEUR_MAX_ANALYSES), "modifiees")
    return modifiees == 1


def liberer_analyse_visiteur(device_id):
    """Rend l'analyse réservée quand elle n'a pas abouti."""
    executer("UPDATE visiteur SET nb_analyses = nb_analyses - 1 "
             "WHERE device_id = ? AND nb_analyses > 0", (device_id,))


# ---------- Jetons ----------

def _secret():
    """Clé secrète des jetons : créée une fois, puis relue depuis le fichier."""
    global _secret_en_memoire
    if _secret_en_memoire is None:
        if not os.path.exists(config.CHEMIN_SECRET):
            os.makedirs(os.path.dirname(config.CHEMIN_SECRET), exist_ok=True)
            with open(config.CHEMIN_SECRET, "w", encoding="utf-8") as f:
                f.write(secrets.token_hex(32))
        with open(config.CHEMIN_SECRET, "r", encoding="utf-8") as f:
            _secret_en_memoire = f.read().strip()
    return _secret_en_memoire


def _serializer():
    return URLSafeTimedSerializer(_secret(), salt="jeton-connexion")


def creer_jeton(id_utilisateur):
    return _serializer().dumps({"id": id_utilisateur})


def lire_jeton(jeton):
    """Retourne l'identifiant de l'utilisateur, ou None si le jeton est refusé."""
    try:
        donnees = _serializer().loads(jeton, max_age=DUREE_JETON_SECONDES)
    except BadSignature:   # jeton modifié ou expiré
        return None
    if not isinstance(donnees, dict):
        return None
    return donnees.get("id")


# ---------- Limitation des tentatives de connexion ----------

def cle_tentatives(email):
    return (request.remote_addr or "?") + "|" + email


def trop_d_echecs(cle):
    maintenant = time.time()
    recents = [t for t in _echecs.get(cle, []) if maintenant - t < FENETRE_ECHECS]
    _echecs[cle] = recents
    return len(recents) >= MAX_ECHECS


def noter_echec(cle):
    _echecs.setdefault(cle, []).append(time.time())


def effacer_echecs(cle):
    _echecs.pop(cle, None)


# ---------- Qui appelle ? ----------

def identifier_appelant():
    """
    Retourne :
      {"type": "utilisateur", "utilisateur": ligne}  si un jeton valide est envoyé
      {"type": "visiteur", "device_id": "..."}       si seul l'identifiant de visiteur est envoyé
      None                                           sinon (jeton refusé ou rien d'envoyé)
    Un jeton invalide n'est jamais traité comme un visiteur.
    """
    en_tete = request.headers.get("Authorization", "")
    if en_tete.startswith("Bearer "):
        id_utilisateur = lire_jeton(en_tete[7:].strip())
        utilisateur = trouver_par_id(id_utilisateur) if id_utilisateur is not None else None
        if utilisateur is None:
            return None
        return {"type": "utilisateur", "utilisateur": utilisateur}

    device_id = request.headers.get("X-Device-Id", "").strip()
    if device_id_valide(device_id):
        return {"type": "visiteur", "device_id": device_id}
    return None


# ---------- Protection des routes ----------

def jeton_requis(fonction):
    """Refuse la requête sans jeton valide. L'utilisateur est dans g.utilisateur."""
    @wraps(fonction)
    def enveloppe(*args, **kwargs):
        en_tete = request.headers.get("Authorization", "")
        if not en_tete.startswith("Bearer "):
            return reponse_erreur(401, "unauthorized", "Connexion requise")
        id_utilisateur = lire_jeton(en_tete[7:].strip())
        if id_utilisateur is None:
            return reponse_erreur(401, "unauthorized",
                                  "Session invalide ou expirée, reconnectez-vous")
        # Le compte et son rôle sont relus dans la base à chaque requête
        utilisateur = trouver_par_id(id_utilisateur)
        if utilisateur is None:
            return reponse_erreur(401, "unauthorized", "Compte introuvable")
        g.utilisateur = utilisateur
        return fonction(*args, **kwargs)
    return enveloppe


def admin_requis(fonction):
    """Comme jeton_requis, mais seulement pour les comptes de rôle admin."""
    @wraps(fonction)
    @jeton_requis
    def enveloppe(*args, **kwargs):
        if g.utilisateur["role"] != "admin":
            return reponse_erreur(403, "forbidden", "Réservé aux administrateurs")
        return fonction(*args, **kwargs)
    return enveloppe