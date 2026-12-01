# -*- coding: utf-8 -*-
"""
predictor.py
Charge le modèle sauvegardé et réalise les prédictions.
Le modèle attend exactement les variables listées dans infos_modele.json,
dans le même ordre qu'à l'entraînement.
"""

import json
import joblib
import pandas as pd

from config import CHEMIN_MODELE, CHEMIN_INFOS


class Predictor:

    def __init__(self):
        """Charge le modèle et ses informations une seule fois."""
        with open(CHEMIN_INFOS, "r", encoding="utf-8") as f:
            self.infos = json.load(f)
        self.modele = joblib.load(CHEMIN_MODELE)
        self.variables = self.infos["variables_dans_l_ordre"]

        # L'ordre des classes du modèle doit correspondre à celui enregistré
        classes = [int(c) for c in self.modele.classes_]
        if classes != self.infos["ordre_des_classes_predict_proba"]:
            raise RuntimeError("L'ordre des classes du modèle est incohérent")
        self.index_phishing = classes.index(-1)
        self.index_legitime = classes.index(1)

    def verifier_valeurs(self, valeurs):
        """
        Vérifie que toutes les variables attendues sont présentes
        et valent -1, 0 ou 1. Aucune valeur n'est inventée :
        si une variable manque, on refuse la prédiction.
        """
        if not isinstance(valeurs, dict):
            raise ValueError("Les caractéristiques doivent être un dictionnaire")

        manquantes = [v for v in self.variables
                      if v not in valeurs or valeurs[v] is None]
        if manquantes:
            raise ValueError("Variables manquantes : " + ", ".join(manquantes))

        for nom in self.variables:
            x = valeurs[nom]
            if isinstance(x, bool) or x not in (-1, 0, 1):
                raise ValueError("Valeur invalide pour " + nom
                                 + " (attendu -1, 0 ou 1) : " + str(x))

    def predire(self, valeurs):
        """
        Retourne la prédiction et les probabilités.
        phishing_probability = probabilité estimée par le modèle que le site
        soit du phishing. Ce n'est pas une garantie.
        """
        self.verifier_valeurs(valeurs)

        # Une seule ligne, colonnes dans l'ordre de l'entraînement
        ligne = pd.DataFrame([[int(valeurs[v]) for v in self.variables]],
                             columns=self.variables)

        classe = int(self.modele.predict(ligne)[0])
        probas = self.modele.predict_proba(ligne)[0]

        return {
            "prediction": "Phishing" if classe == -1 else "Legitimate",
            "phishing_probability": round(float(probas[self.index_phishing]), 4),
            "legitimate_probability": round(float(probas[self.index_legitime]), 4),
        }