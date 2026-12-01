# -*- coding: utf-8 -*-
"""
test_predictor.py
Teste le chargement du modèle, la prédiction et la gestion des erreurs.
"""

import os
import sys

# Permet d'importer config.py et services/ depuis le dossier tests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sklearn
from services.predictor import Predictor

p = Predictor()
print("Modèle chargé :", p.infos["modele"])
print("Variables attendues :", p.variables)

# Vérification des versions (un écart peut rendre le .pkl incompatible)
v_entrainement = p.infos["versions"]["scikit-learn"]
print("scikit-learn : entraînement", v_entrainement,
      "| backend", sklearn.__version__,
      "-> OK" if v_entrainement == sklearn.__version__ else "-> DIFFÉRENT !")

# Cas 1 : toutes les variables à 1 (signes habituels de légitimité)
cas1 = {v: 1 for v in p.variables}
print("\nCas 1 (tout à 1)  :", p.predire(cas1))

# Cas 2 : toutes à -1, sauf redirect = 0 (redirect ne prend que 0 ou 1 dans le dataset)
cas2 = {v: -1 for v in p.variables}
cas2["redirect"] = 0
print("Cas 2 (tout à -1) :", p.predire(cas2))

# Cas 3 : une variable manquante -> erreur attendue
cas3 = {v: 1 for v in p.variables}
del cas3["sslfinal_state"]
try:
    p.predire(cas3)
    print("Cas 3 : ERREUR, aucune exception levée")
except ValueError as e:
    print("Cas 3 (variable manquante) -> refusé :", e)

# Cas 4 : valeur invalide -> erreur attendue
cas4 = {v: 1 for v in p.variables}
cas4["url_length"] = 5
try:
    p.predire(cas4)
    print("Cas 4 : ERREUR, aucune exception levée")
except ValueError as e:
    print("Cas 4 (valeur invalide) -> refusé :", e)