# -*- coding: utf-8 -*-
"""
config.py
Chemins et paramètres du backend.
"""

import os

# Dossier backend_flask (calculé à partir de la position de ce fichier)
DOSSIER_BACKEND = os.path.dirname(os.path.abspath(__file__))
DOSSIER_MODELES = os.path.join(DOSSIER_BACKEND, "models")

CHEMIN_MODELE = os.path.join(DOSSIER_MODELES, "modele_phishing.pkl")
CHEMIN_INFOS = os.path.join(DOSSIER_MODELES, "infos_modele.json")

# Données du serveur : base des comptes et clé secrète des jetons.
# Ce dossier ne doit JAMAIS être partagé ni envoyé sur Git.
DOSSIER_INSTANCE = os.path.join(DOSSIER_BACKEND, "instance")
CHEMIN_BDD = os.path.join(DOSSIER_INSTANCE, "app.db")
CHEMIN_SECRET = os.path.join(DOSSIER_INSTANCE, "secret.key")

# Nombre total d'analyses autorisées à un visiteur (sans compte)
VISITEUR_MAX_ANALYSES = 2