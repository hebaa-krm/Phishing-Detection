# -*- coding: utf-8 -*-
"""
database.py
Accès à la base SQLite du serveur (comptes utilisateurs, visiteurs).
Toutes les requêtes utilisent des paramètres (?) : jamais de texte collé
dans le SQL, ce qui empêche les injections SQL.
"""

import os
import sqlite3

import config


def connecter():
    """Ouvre une connexion SQLite (le dossier est créé s'il n'existe pas)."""
    os.makedirs(os.path.dirname(config.CHEMIN_BDD), exist_ok=True)
    connexion = sqlite3.connect(config.CHEMIN_BDD)
    connexion.row_factory = sqlite3.Row   # accès aux colonnes par leur nom
    return connexion


def executer(requete, parametres=(), mode="aucun"):
    """
    Exécute une requête SQL.
      mode = "un"        : retourne une ligne (ou None)
      mode = "tous"      : retourne une liste de lignes
      mode = "modifiees" : retourne le nombre de lignes modifiées
      mode = "aucun"     : requête d'écriture, retourne l'identifiant créé
    """
    connexion = connecter()
    try:
        curseur = connexion.execute(requete, parametres)
        if mode == "un":
            resultat = curseur.fetchone()
        elif mode == "tous":
            resultat = curseur.fetchall()
        elif mode == "modifiees":
            resultat = curseur.rowcount
        else:
            resultat = curseur.lastrowid
        connexion.commit()
        return resultat
    finally:
        connexion.close()


def initialiser_bdd():
    """Crée les tables si elles n'existent pas."""
    executer("""
        CREATE TABLE IF NOT EXISTS utilisateur (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mot_de_passe_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
                CHECK (role IN ('user', 'admin')),
            date_creation TEXT NOT NULL
        )
    """)
    executer("""
        CREATE TABLE IF NOT EXISTS visiteur (
            device_id TEXT PRIMARY KEY,
            nb_analyses INTEGER NOT NULL DEFAULT 0,
            date_premiere TEXT NOT NULL
        )
    """)