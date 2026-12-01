# -*- coding: utf-8 -*-
"""
create_admin.py
Cree un compte administrateur. A lancer sur le serveur uniquement :
    python backend_flask\\create_admin.py
Le mot de passe n'est pas affiche pendant la saisie.
"""

import getpass

from services.auth_service import (DonneesInvalides, EmailDejaUtilise,
                                   creer_utilisateur, valider_inscription)
from services.database import initialiser_bdd


def main():
    initialiser_bdd()
    print("=== Creation d'un compte administrateur ===")
    nom = input("Nom : ")
    email = input("Email : ")
    mot_de_passe = getpass.getpass("Mot de passe : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")

    if mot_de_passe != confirmation:
        print("Les deux mots de passe sont differents. Rien n'a ete cree.")
        return
    try:
        nom, email, mot_de_passe = valider_inscription(nom, email, mot_de_passe)
        creer_utilisateur(nom, email, mot_de_passe, "admin")
    except DonneesInvalides as erreur:
        print("Refuse :", erreur)
        return
    except EmailDejaUtilise:
        print("Refuse : un compte existe deja avec cet email.")
        return
    print("Administrateur cree :", email)


if __name__ == "__main__":
    main()