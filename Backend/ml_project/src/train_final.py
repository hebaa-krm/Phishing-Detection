# -*- coding: utf-8 -*-
"""
train_final.py
1) Compare les 5 algorithmes sur le jeu de variables choisi.
   Choix du meilleur : F1 de la classe phishing en validation croisée,
   parmi les modèles qui fournissent une probabilité (predict_proba).
2) Évalue le meilleur sur le jeu de test.
3) Sauvegarde le modèle (modele_phishing.pkl) et ses informations
   (infos_modele.json), puis les copie dans backend_flask/models.
"""

import os
import json
import shutil
import sys
import joblib
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sklearn

from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.model_selection import cross_validate, StratifiedKFold
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, make_scorer, classification_report,
                             ConfusionMatrixDisplay)

from load_data import CIBLE, DOSSIER_ML
from preprocess import CHEMIN_TRAIN, CHEMIN_TEST
from feature_groups import GROUPE_A

# ============================================================
# CHOIX DES VARIABLES (décision basée sur choix_variables_reseau.py)
#   dnsrecord et redirect n'apportent aucune information : retirées.
#   Les 8 variables du texte de l'URL + sslfinal_state = 9 variables.
# ============================================================
VARIABLES_CHOISIES = GROUPE_A + ["sslfinal_state"]

GRAINE = 42
PHISHING = -1

DOSSIER_MODELES = os.path.join(DOSSIER_ML, "models")
DOSSIER_FIGURES = os.path.join(DOSSIER_ML, "reports", "figures")
DOSSIER_BACKEND = os.path.join(os.path.dirname(DOSSIER_ML),
                               "backend_flask", "models")
CHEMIN_MODELE = os.path.join(DOSSIER_MODELES, "modele_phishing.pkl")
CHEMIN_INFOS = os.path.join(DOSSIER_MODELES, "infos_modele.json")


def creer_modeles():
    """Les 5 algorithmes. Le SVM n'a pas de probabilité : il ne sera pas retenu."""
    return {
        "Decision Tree": DecisionTreeClassifier(random_state=GRAINE),
        "Random Forest": RandomForestClassifier(n_estimators=100,
                                                random_state=GRAINE),
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "KNN": KNeighborsClassifier(n_neighbors=5),
        "SVM": SVC(),
    }


def main():
    os.makedirs(DOSSIER_MODELES, exist_ok=True)
    os.makedirs(DOSSIER_BACKEND, exist_ok=True)

    train = pd.read_csv(CHEMIN_TRAIN)
    test = pd.read_csv(CHEMIN_TEST)
    X_train, y_train = train[VARIABLES_CHOISIES], train[CIBLE]
    X_test, y_test = test[VARIABLES_CHOISIES], test[CIBLE]

    print("Nombre de variables utilisées :", len(VARIABLES_CHOISIES))
    print("Variables :", VARIABLES_CHOISIES)

    # --- 1) Comparaison par validation croisée (sur train seulement) ---
    scoring = {
        "recall": make_scorer(recall_score, pos_label=PHISHING),
        "precision": make_scorer(precision_score, pos_label=PHISHING),
        "f1": make_scorer(f1_score, pos_label=PHISHING),
    }
    validation = StratifiedKFold(n_splits=5, shuffle=True, random_state=GRAINE)

    lignes = []
    for nom, modele in creer_modeles().items():
        res = cross_validate(modele, X_train, y_train, cv=validation,
                             scoring=scoring)
        lignes.append({
            "modele": nom,
            "cv_recall": round(res["test_recall"].mean(), 4),
            "cv_precision": round(res["test_precision"].mean(), 4),
            "cv_f1": round(res["test_f1"].mean(), 4),
            "a_une_probabilite": hasattr(modele, "predict_proba"),
        })
    comparaison = pd.DataFrame(lignes)
    print("\n=== COMPARAISON (validation croisée, classe phishing) ===")
    print(comparaison.to_string(index=False))

    candidats = comparaison[comparaison["a_une_probabilite"]]
    meilleur_nom = candidats.sort_values("cv_f1", ascending=False).iloc[0]["modele"]
    print("\nMeilleur modèle (F1 phishing CV, avec probabilité) :", meilleur_nom)

    # --- 2) Entraînement final et évaluation sur le test ---
    modele = creer_modeles()[meilleur_nom]
    modele.fit(X_train, y_train)
    y_pred = modele.predict(X_test)

    metriques = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_phishing": round(float(precision_score(
            y_test, y_pred, pos_label=PHISHING)), 4),
        "recall_phishing": round(float(recall_score(
            y_test, y_pred, pos_label=PHISHING)), 4),
        "f1_phishing": round(float(f1_score(
            y_test, y_pred, pos_label=PHISHING)), 4),
    }
    print("\n=== ÉVALUATION SUR LE JEU DE TEST ===")
    print(classification_report(y_test, y_pred,
                                target_names=["Phishing (-1)", "Légitime (1)"],
                                digits=4))

    ConfusionMatrixDisplay.from_predictions(
        y_test, y_pred, labels=[-1, 1],
        display_labels=["Phishing", "Légitime"])
    plt.title("Matrice de confusion : " + meilleur_nom)
    plt.tight_layout()
    plt.savefig(os.path.join(DOSSIER_FIGURES, "06_matrice_confusion_finale.png"),
                dpi=120)
    plt.close()

    if hasattr(modele, "feature_importances_"):
        importances = pd.Series(modele.feature_importances_,
                                index=VARIABLES_CHOISIES).sort_values()
        print("=== IMPORTANCE DES VARIABLES ===")
        print(importances.sort_values(ascending=False).round(3))
        importances.plot(kind="barh", figsize=(8, 6), color="steelblue")
        plt.title("Importance des variables : " + meilleur_nom)
        plt.tight_layout()
        plt.savefig(os.path.join(DOSSIER_FIGURES,
                                 "07_importance_variables.png"), dpi=120)
        plt.close()

    # --- 3) Sauvegarde ---
    joblib.dump(modele, CHEMIN_MODELE)

    ligne_cv = comparaison[comparaison["modele"] == meilleur_nom].iloc[0]
    infos = {
        "modele": meilleur_nom,
        "variables_dans_l_ordre": VARIABLES_CHOISIES,
        "cible": CIBLE,
        "encodage_cible": {"-1": "phishing", "1": "legitime"},
        "ordre_des_classes_predict_proba": [int(c) for c in modele.classes_],
        "metriques_test": metriques,
        "validation_croisee": {
            "recall_phishing": float(ligne_cv["cv_recall"]),
            "precision_phishing": float(ligne_cv["cv_precision"]),
            "f1_phishing": float(ligne_cv["cv_f1"]),
        },
        "versions": {
            "python": sys.version.split()[0],
            "scikit-learn": sklearn.__version__,
            "pandas": pd.__version__,
            "joblib": joblib.__version__,
        },
    }
    with open(CHEMIN_INFOS, "w", encoding="utf-8") as f:
        json.dump(infos, f, ensure_ascii=False, indent=2)

    shutil.copy(CHEMIN_MODELE, DOSSIER_BACKEND)
    shutil.copy(CHEMIN_INFOS, DOSSIER_BACKEND)

    # --- 4) Vérification : recharger le fichier et comparer ---
    recharge = joblib.load(CHEMIN_MODELE)
    identique = (recharge.predict(X_test) == y_pred).all()
    print("\nVérification du rechargement (prédictions identiques) :",
          "OK" if identique else "ERREUR")
    print("Modèle enregistré :", CHEMIN_MODELE)
    print("Infos enregistrées :", CHEMIN_INFOS)
    print("Copies dans        :", DOSSIER_BACKEND)


if __name__ == "__main__":
    main()