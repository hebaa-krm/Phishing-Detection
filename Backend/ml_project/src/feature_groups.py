# -*- coding: utf-8 -*-
"""
feature_groups.py
Mesure l'apport de chaque famille de variables avec un Random Forest.
Les groupes sont cumulés : A, A+B, A+B+C, A+B+C+D, puis les 30 variables.
"""

import os
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, make_scorer)

from load_data import CIBLE, DOSSIER_ML
from preprocess import CHEMIN_TRAIN, CHEMIN_TEST, VARIABLES_URL

CHEMIN_RESULTATS = os.path.join(DOSSIER_ML, "reports", "resultats_groupes.csv")
GRAINE = 42
PHISHING = -1

# Groupe A : variables calculables depuis le texte de l'URL
GROUPE_A = VARIABLES_URL
# Groupe B : DNS, certificat SSL, redirections
GROUPE_B = ["sslfinal_state", "dnsrecord", "redirect"]
# Groupe C : informations WHOIS
GROUPE_C = ["domain_registration_length", "age_of_domain", "abnormal_url"]
# Groupe D : contenu HTML de la page
GROUPE_D = ["favicon", "request_url", "url_of_anchor", "links_in_tags", "sfh",
            "submitting_to_email", "on_mouseover", "rightclick",
            "popupwindow", "iframe"]
# Groupe E : ports et services externes
GROUPE_E = ["port", "web_traffic", "page_rank", "google_index",
            "links_pointing_to_page", "statistical_report"]


def main():
    train = pd.read_csv(CHEMIN_TRAIN)
    test = pd.read_csv(CHEMIN_TEST)
    toutes = [c for c in train.columns if c != CIBLE]

    # Vérification : les 5 groupes doivent couvrir exactement les 30 variables
    union = GROUPE_A + GROUPE_B + GROUPE_C + GROUPE_D + GROUPE_E
    assert len(union) == len(set(union)), "Une variable est dans deux groupes"
    assert sorted(union) == sorted(toutes), "Les groupes ne couvrent pas les 30 variables"
    print("Vérification des groupes : OK (30 variables, aucun doublon)")

    jeux = {
        "A : URL": GROUPE_A,
        "A+B : + DNS/SSL/redirect": GROUPE_A + GROUPE_B,
        "A+B+C : + WHOIS": GROUPE_A + GROUPE_B + GROUPE_C,
        "A+B+C+D : + HTML": GROUPE_A + GROUPE_B + GROUPE_C + GROUPE_D,
        "A+B+C+D+E : 30 variables": union,
    }

    scorer_recall = make_scorer(recall_score, pos_label=PHISHING)
    validation = StratifiedKFold(n_splits=5, shuffle=True, random_state=GRAINE)

    resultats = []
    for nom, colonnes in jeux.items():
        print("Entraînement :", nom)
        modele = RandomForestClassifier(n_estimators=100, random_state=GRAINE)
        cv_recall = cross_val_score(modele, train[colonnes], train[CIBLE],
                                    cv=validation, scoring=scorer_recall).mean()
        modele.fit(train[colonnes], train[CIBLE])
        y_pred = modele.predict(test[colonnes])
        y_test = test[CIBLE]
        resultats.append({
            "groupes": nom,
            "nb_variables": len(colonnes),
            "cv_recall_phishing": round(cv_recall, 4),
            "accuracy": round(accuracy_score(y_test, y_pred), 4),
            "precision_phishing": round(precision_score(y_test, y_pred, pos_label=PHISHING), 4),
            "recall_phishing": round(recall_score(y_test, y_pred, pos_label=PHISHING), 4),
            "f1_phishing": round(f1_score(y_test, y_pred, pos_label=PHISHING), 4),
        })

    tableau = pd.DataFrame(resultats)
    tableau.to_csv(CHEMIN_RESULTATS, index=False)
    print("\n=== APPORT DE CHAQUE GROUPE (Random Forest, jeu de test) ===")
    print(tableau.to_string(index=False))
    print("\nTableau enregistré dans :", CHEMIN_RESULTATS)


if __name__ == "__main__":
    main()