# -*- coding: utf-8 -*-
"""
ssl_checker.py
Calcule la variable sslfinal_state avec une règle ADAPTÉE à aujourd'hui :
   http://                         -> -1  (aucune connexion)
   https:// + certificat valide    ->  1
   https:// + certificat invalide  ->  0
   https:// + connexion impossible -> None (analyse impossible, rien n'est deviné)

Sécurité (SSRF) :
 - l'hôte est vérifié avant toute connexion
 - on se connecte directement à l'adresse IP vérifiée (pas au nom)
 - port 443 uniquement, délais courts, aucune requête HTTP envoyée

Les certificats sont vérifiés avec la liste d'autorités de confiance de
certifi (Mozilla), pour ne pas dépendre du magasin de certificats de Windows.
"""

import socket
import ssl

import certifi

from services.url_validator import verifier_hote, UrlInvalide

PORT_HTTPS = 443
DELAI_SECONDES = 4
NB_ADRESSES_MAX = 2

# Contexte TLS : vérifie la chaîne de certificats ET le nom d'hôte,
# avec la liste d'autorités de confiance de certifi
CONTEXTE_SSL = ssl.create_default_context(cafile=certifi.where())


def calculer_sslfinal_state(schema, hote):
    """
    Retourne un dictionnaire {"valeur": 1 | 0 | -1 | None, "detail": "texte"}.
    valeur = None signifie : analyse impossible.
    """
    # Cas 1 : l'URL n'utilise pas HTTPS -> aucune connexion nécessaire
    if schema != "https":
        return {"valeur": -1, "detail": "L'URL n'utilise pas HTTPS"}

    # Cas 2 : vérification de sécurité avant toute connexion
    try:
        controle = verifier_hote(hote)
    except UrlInvalide as erreur:
        return {"valeur": None, "detail": str(erreur)}

    if controle["statut"] == "interdit":
        return {"valeur": None,
                "detail": "Connexion refusée par sécurité : " + controle["motif"]}
    if controle["statut"] == "non_resolu":
        return {"valeur": None, "detail": controle["motif"]}

    # Nom envoyé au serveur pour choisir le certificat (SNI) et le vérifier
    try:
        nom_serveur = hote.encode("idna").decode("ascii")
    except UnicodeError:
        return {"valeur": None, "detail": "Nom de domaine invalide"}

    # Cas 3 : négociation TLS avec l'adresse IP déjà vérifiée
    derniere_erreur = "Connexion impossible"
    for adresse in controle["adresses"][:NB_ADRESSES_MAX]:
        try:
            with socket.create_connection((adresse, PORT_HTTPS),
                                          timeout=DELAI_SECONDES) as connexion:
                with CONTEXTE_SSL.wrap_socket(connexion,
                                              server_hostname=nom_serveur):
                    return {"valeur": 1, "detail": "Certificat valide"}
        except ssl.SSLCertVerificationError as erreur:
            message = erreur.verify_message or str(erreur)
            return {"valeur": 0, "detail": "Certificat invalide : " + message}
        except ssl.SSLError:
            derniere_erreur = "Échec de la négociation TLS"
        except TimeoutError:
            derniere_erreur = "Délai dépassé"
        except OSError:
            derniere_erreur = "Connexion impossible"

    return {"valeur": None, "detail": derniere_erreur}