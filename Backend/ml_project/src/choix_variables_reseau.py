# -*- coding: utf-8 -*-
"""
choix_variables_reseau.py
Aide à décider quelles variables "réseau" garder :
  - croisement de dnsrecord, redirect et sslfinal_state avec la cible
  - comparaison de plusieurs jeux de variables avec un Random Forest
"""

import os
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, make_scorer)

from load_data import CIBLE, DOSSIER_ML
from preprocess import CHEMIN_TRAIN, CHEMIN_TEST
from feature_groups import GROUPE_A

CHEMIN_RESULTATS = os.path.join(DOSSIER_ML, "reports",
                                "resultats_choix_reseau.csv")
GRAINE = 42
PHISHING = -1


def afficher_croisement(train, variable):
    """Compte les sites par valeur de la variable et par classe."""
    print("\n--- " + variable + " selon result (jeu d'entraînement) ---")
    comptes = pd.crosstab(train[variable], train[CIBLE])
    print(comptes)
    print("Part de phishing (-1) pour chaque valeur :")
    print((comptes[-1] / comptes.sum(axis=1)).round(3))


def main():
    train = pd.read_csv(CHEMIN_TRAIN)
    test = pd.read_csv(CHEMIN_TEST)

    for variable in ["sslfinal_state", "redirect", "dnsrecord"]:
        afficher_croisement(train, variable)

    jeux = {
        "A seul (8)": GROUPE_A,
        "A + dnsrecord (9)": GROUPE_A + ["dnsrecord"],
        "A + dnsrecord + redirect (10)": GROUPE_A + ["dnsrecord", "redirect"],
        "A + dnsrecord + sslfinal_state (10)":
            GROUPE_A + ["dnsrecord", "sslfinal_state"],
        "A + les 3 (11, modèle actuel)":
            GROUPE_A + ["sslfinal_state", "dnsrecord", "redirect"],
    }

    scorer_f1 = make_scorer(f1_score, pos_label=PHISHING)
    validation = StratifiedKFold(n_splits=5, shuffle=True, random_state=GRAINE)

    resultats = []
    for nom, colonnes in jeux.items():
        modele = RandomForestClassifier(n_estimators=100, random_state=GRAINE)
        cv_f1 = cross_val_score(modele, train[colonnes], train[CIBLE],
                                cv=validation, scoring=scorer_f1).mean()
        modele.fit(train[colonnes], train[CIBLE])
        y_pred = modele.predict(test[colonnes])
        y_test = test[CIBLE]
        resultats.append({
            "jeu_de_variables": nom,
            "cv_f1_phishing": round(cv_f1, 4),
            "accuracy": round(accuracy_score(y_test, y_pred), 4),
            "precision_phishing": round(precision_score(
                y_test, y_pred, pos_label=PHISHING), 4),
            "recall_phishing": round(recall_score(
                y_test, y_pred, pos_label=PHISHING), 4),
            "f1_phishing": round(f1_score(
                y_test, y_pred, pos_label=PHISHING), 4),
        })

    tableau = pd.DataFrame(resultats)
    tableau.to_csv(CHEMIN_RESULTATS, index=False)
    print("\n=== COMPARAISON (Random Forest, jeu de test) ===")
    print(tableau.to_string(index=False))
    print("\nTableau enregistré dans :", CHEMIN_RESULTATS)


if __name__ == "__main__":
    main()