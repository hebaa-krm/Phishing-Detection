# -*- coding: utf-8 -*-
"""
preprocess.py
Nettoyage du dataset, séparation X / y et division entraînement / test.
Les fichiers produits sont enregistrés dans data/processed.
"""

import os
import pandas as pd
from sklearn.model_selection import train_test_split

from load_data import charger_dataset, CIBLE, DOSSIER_ML

DOSSIER_PROCESSED = os.path.join(DOSSIER_ML, "data", "processed")
CHEMIN_TRAIN = os.path.join(DOSSIER_PROCESSED, "train.csv")
CHEMIN_TEST = os.path.join(DOSSIER_PROCESSED, "test.csv")

# Les 8 variables calculables à partir du texte de l'URL
VARIABLES_URL = [
    "having_ip_address",
    "url_length",
    "shortining_service",
    "having_at_symbol",
    "double_slash_redirecting",
    "prefix_suffix",
    "having_sub_domain",
    "https_token",
]

TAILLE_TEST = 0.2   # 20 % des données pour le test
GRAINE = 42         # pour obtenir toujours la même séparation


def nettoyer(df):
    """Supprime les doublons et les combinaisons contradictoires."""
    colonnes_x = [c for c in df.columns if c != CIBLE]

    print("Lignes de départ                    :", len(df))

    # 1) Doublons exacts (mêmes variables ET même étiquette)
    df = df.drop_duplicates()
    print("Après suppression des doublons      :", len(df))

    # 2) Mêmes variables mais étiquettes différentes -> on retire ces lignes
    nb_etiquettes = df.groupby(colonnes_x)[CIBLE].transform("nunique")
    df = df[nb_etiquettes == 1]
    print("Après suppression des contradictions:", len(df))

    return df.reset_index(drop=True)


def separer(df):
    """Sépare X et y, puis divise en entraînement et test."""
    colonnes_x = [c for c in df.columns if c != CIBLE]
    X = df[colonnes_x]
    y = df[CIBLE]

    # stratify=y : garde la même proportion de classes dans train et test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=TAILLE_TEST,
        random_state=GRAINE,
        stratify=y,
    )
    return X_train, X_test, y_train, y_test


def verifier(X_train, X_test, y_train, y_test):
    """Affiche des vérifications sur la séparation."""
    print("\n=== Tailles ===")
    print("Entraînement :", X_train.shape, "| Test :", X_test.shape)

    print("\n=== Répartition des classes ===")
    print("Entraînement :")
    print(y_train.value_counts())
    print("Test :")
    print(y_test.value_counts())

    # Aucune ligne ne doit se trouver à la fois dans train et test
    communes = pd.merge(X_train, X_test, how="inner")
    print("\nLignes communes entre entraînement et test :", len(communes))

    # Les 8 variables URL doivent exister dans le dataset
    manquantes = [v for v in VARIABLES_URL if v not in X_train.columns]
    print("Variables URL introuvables :", manquantes)


def sauvegarder(X_train, X_test, y_train, y_test):
    """Enregistre train.csv et test.csv (30 variables + result)."""
    os.makedirs(DOSSIER_PROCESSED, exist_ok=True)
    pd.concat([X_train, y_train], axis=1).to_csv(CHEMIN_TRAIN, index=False)
    pd.concat([X_test, y_test], axis=1).to_csv(CHEMIN_TEST, index=False)
    print("\nFichiers enregistrés :")
    print(" -", CHEMIN_TRAIN)
    print(" -", CHEMIN_TEST)


if __name__ == "__main__":
    df = charger_dataset()
    df = nettoyer(df)
    X_train, X_test, y_train, y_test = separer(df)
    verifier(X_train, X_test, y_train, y_test)
    sauvegarder(X_train, X_test, y_train, y_test)