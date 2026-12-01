# -*- coding: utf-8 -*-
"""
train_models.py
Entraîne 5 algorithmes sur deux jeux de variables :
  - les 30 variables du dataset (référence)
  - les 8 variables calculables depuis l'URL
Les modèles sont comparés sur le jeu de test.
Rien n'est sauvegardé ici : le choix du modèle se fait à l'étape suivante.
"""

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, make_scorer, ConfusionMatrixDisplay)

from load_data import CIBLE, DOSSIER_ML
from preprocess import CHEMIN_TRAIN, CHEMIN_TEST, VARIABLES_URL

DOSSIER_FIGURES = os.path.join(DOSSIER_ML, "reports", "figures")
CHEMIN_RESULTATS = os.path.join(DOSSIER_ML, "reports", "resultats_modeles.csv")
GRAINE = 42
PHISHING = -1   # la classe phishing est codée -1 dans le dataset


def charger_train_test():
    """Lit train.csv et test.csv et sépare X et y."""
    if not os.path.exists(CHEMIN_TRAIN) or not os.path.exists(CHEMIN_TEST):
        raise FileNotFoundError(
            "train.csv ou test.csv introuvable : lance d'abord preprocess.py")
    train = pd.read_csv(CHEMIN_TRAIN)
    test = pd.read_csv(CHEMIN_TEST)
    colonnes_x = [c for c in train.columns if c != CIBLE]
    return (train[colonnes_x], train[CIBLE],
            test[colonnes_x], test[CIBLE], colonnes_x)


def creer_modeles():
    """Crée les 5 algorithmes avec leurs paramètres par défaut."""
    return {
        "Decision Tree": DecisionTreeClassifier(random_state=GRAINE),
        "Random Forest": RandomForestClassifier(n_estimators=100,
                                                random_state=GRAINE),
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "KNN": KNeighborsClassifier(n_neighbors=5),
        "SVM": SVC(),
    }


def main():
    X_train, y_train, X_test, y_test, colonnes_x = charger_train_test()
    print("Entraînement :", X_train.shape, "| Test :", X_test.shape)
    print("Classes (train) :", y_train.value_counts().to_dict())
    print("Classes (test)  :", y_test.value_counts().to_dict())

    jeux = {
        "30 variables": colonnes_x,
        "8 variables URL": VARIABLES_URL,
    }

    # Scorer : rappel de la classe phishing (-1) pour la validation croisée
    scorer_recall = make_scorer(recall_score, pos_label=PHISHING)
    validation = StratifiedKFold(n_splits=5, shuffle=True, random_state=GRAINE)

    resultats = []
    fig, axes = plt.subplots(len(jeux), 5, figsize=(22, 8))

    for ligne, (nom_jeu, colonnes) in enumerate(jeux.items()):
        for colonne, (nom_modele, modele) in enumerate(creer_modeles().items()):
            print("Entraînement :", nom_jeu, "-", nom_modele)

            # Rappel phishing moyen en validation croisée (sur train seulement)
            cv_recall = cross_val_score(modele, X_train[colonnes], y_train,
                                        cv=validation, scoring=scorer_recall).mean()

            # Entraînement final puis évaluation sur le test
            modele.fit(X_train[colonnes], y_train)
            y_pred = modele.predict(X_test[colonnes])

            resultats.append({
                "jeu_de_variables": nom_jeu,
                "modele": nom_modele,
                "cv_recall_phishing": round(cv_recall, 4),
                "accuracy": round(accuracy_score(y_test, y_pred), 4),
                "precision_phishing": round(precision_score(
                    y_test, y_pred, pos_label=PHISHING), 4),
                "recall_phishing": round(recall_score(
                    y_test, y_pred, pos_label=PHISHING), 4),
                "f1_phishing": round(f1_score(
                    y_test, y_pred, pos_label=PHISHING), 4),
            })

            # Matrice de confusion (lignes = réalité, colonnes = prédiction)
            ax = axes[ligne][colonne]
            ConfusionMatrixDisplay.from_predictions(
                y_test, y_pred, labels=[-1, 1],
                display_labels=["Phishing", "Légitime"],
                ax=ax, colorbar=False)
            ax.set_title(nom_modele + "\n" + nom_jeu, fontsize=10)

    plt.tight_layout()
    chemin_fig = os.path.join(DOSSIER_FIGURES, "05_matrices_confusion.png")
    plt.savefig(chemin_fig, dpi=100)
    plt.close()

    tableau = pd.DataFrame(resultats)
    tableau.to_csv(CHEMIN_RESULTATS, index=False)

    print("\n=== RÉSULTATS SUR LE JEU DE TEST ===")
    print(tableau.to_string(index=False))
    print("\nTableau enregistré dans :", CHEMIN_RESULTATS)
    print("Matrices de confusion   :", chemin_fig)


if __name__ == "__main__":
    main()