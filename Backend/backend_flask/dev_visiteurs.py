# -*- coding: utf-8 -*-
"""
dev_visiteurs.py
Outil de DÉVELOPPEMENT : affiche ou remet à zéro le quota des visiteurs.
    python backend_flask\dev_visiteurs.py          -> affiche les visiteurs
    python backend_flask\dev_visiteurs.py reset    -> remet tous les quotas à zéro
À ne pas utiliser en production.
"""

import sys

import config
from services.database import executer, initialiser_bdd


def main():
    initialiser_bdd()
    lignes = executer("SELECT device_id, nb_analyses, date_premiere FROM visiteur "
                      "ORDER BY date_premiere", (), "tous")
    print("Quota par visiteur :", config.VISITEUR_MAX_ANALYSES, "analyses")
    if not lignes:
        print("Aucun visiteur enregistré.")
    for ligne in lignes:
        print(ligne["device_id"][:8] + "...", "| analyses utilisées :",
              ligne["nb_analyses"], "| depuis :", ligne["date_premiere"])

    if len(sys.argv) > 1 and sys.argv[1] == "reset":
        executer("DELETE FROM visiteur")
        print("Tous les visiteurs ont été remis à zéro.")


if __name__ == "__main__":
    main()