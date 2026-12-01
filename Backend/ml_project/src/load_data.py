# -*- coding: utf-8 -*-
"""
load_data.py
Télécharge le dataset UCI Phishing Websites (id 327), le sauvegarde
dans data/raw, puis affiche des vérifications de base.
Note : ucimlrepo renvoie les noms de colonnes en minuscules.
"""

import os
import pandas as pd
from ucimlrepo import fetch_ucirepo

# Dossier ml_project (calculé à partir de la position de ce fichier)
DOSSIER_ML = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHEMIN_CSV = os.path.join(DOSSIER_ML, "data", "raw", "phishing_raw.csv")

# Nom de la colonne cible dans notre fichier
CIBLE = "result"


def telecharger_dataset():
    """Télécharge le dataset depuis UCI et le sauvegarde en CSV."""
    print("Téléchargement du dataset UCI 327...")
    dataset = fetch_ucirepo(id=327)
    X = dataset.data.features   # les 30 variables explicatives
    y = dataset.data.targets    # la variable cible
    df = pd.concat([X, y], axis=1)
    df.to_csv(CHEMIN_CSV, index=False)
    print("Dataset sauvegardé dans :", CHEMIN_CSV)


def charger_dataset():
    """Charge le CSV. Le télécharge d'abord s'il n'existe pas."""
    if not os.path.exists(CHEMIN_CSV):
        telecharger_dataset()
    return pd.read_csv(CHEMIN_CSV)


def verifier_dataset(df):
    """Affiche les vérifications de base sur le DataFrame."""
    print("\n=== 1. Dimensions ===")
    print("Lignes, colonnes :", df.shape)

    print("\n=== 2. Noms des colonnes ===")
    print(list(df.columns))

    print("\n=== 3. Types de données ===")
    print(df.dtypes.value_counts())

    print("\n=== 4. Valeurs manquantes ===")
    print("Total :", df.isnull().sum().sum())

    print("\n=== 5. Doublons ===")
    print("Lignes dupliquées :", df.duplicated().sum())

    print("\n=== 6. Distribution de la cible '" + CIBLE + "' ===")
    print(df[CIBLE].value_counts())
    print(df[CIBLE].value_counts(normalize=True).round(3))

    print("\n=== 7. Valeurs distinctes par variable ===")
    for colonne in df.columns:
        valeurs = sorted(df[colonne].unique())
        print(f"{colonne:30s} -> {valeurs}")


if __name__ == "__main__":
    df = charger_dataset()
    verifier_dataset(df)