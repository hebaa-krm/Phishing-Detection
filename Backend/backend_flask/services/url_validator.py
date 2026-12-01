# -*- coding: utf-8 -*-
"""
url_validator.py
1) valider_url      : vérifie la forme de l'URL (sans aucune connexion réseau)
2) verifier_hote    : résout le nom de domaine et vérifie que TOUTES les
                      adresses sont publiques (protection SSRF)
3) controler_url    : enchaîne les deux
"""

import ipaddress
import socket
from urllib.parse import urlsplit

LONGUEUR_MAX_URL = 2048
LONGUEUR_MAX_HOTE = 253
SCHEMAS_AUTORISES = ("http", "https")


class UrlInvalide(ValueError):
    """URL refusée. Le message est lisible par l'utilisateur."""


def valider_url(texte):
    """
    Vérifie la forme de l'URL. Retourne un dictionnaire :
    {"url", "schema", "hote", "port"}.
    Lève UrlInvalide si l'URL est refusée.
    """
    if not isinstance(texte, str):
        raise UrlInvalide("L'URL doit être du texte")

    url = texte.strip()
    if url == "":
        raise UrlInvalide("L'URL est vide")
    if len(url) > LONGUEUR_MAX_URL:
        raise UrlInvalide("L'URL est trop longue (maximum "
                          + str(LONGUEUR_MAX_URL) + " caractères)")

    # Espaces ou caractères de contrôle à l'intérieur de l'URL
    for caractere in url:
        if caractere.isspace() or ord(caractere) < 32 or ord(caractere) == 127:
            raise UrlInvalide("L'URL contient des espaces ou des caractères interdits")

    try:
        morceaux = urlsplit(url)
        hote = morceaux.hostname   # l'hôte réel (après un éventuel @)
        port = morceaux.port       # lève ValueError si le port est invalide
    except ValueError:
        raise UrlInvalide("L'URL est mal formée") from None

    if morceaux.scheme not in SCHEMAS_AUTORISES:
        raise UrlInvalide("L'URL doit commencer par http:// ou https://")
    if not hote:
        raise UrlInvalide("L'URL ne contient pas de nom de domaine")
    if len(hote) > LONGUEUR_MAX_HOTE:
        raise UrlInvalide("Le nom de domaine est trop long")

    return {"url": url, "schema": morceaux.scheme, "hote": hote, "port": port}


def _est_publique(adresse):
    """True si l'adresse IP est une adresse publique routable sur Internet."""
    ip = ipaddress.ip_address(adresse)
    # Une IPv6 de la forme ::ffff:127.0.0.1 cache une IPv4 : on la démasque
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def verifier_hote(hote):
    """
    Résout le nom de domaine et classe le résultat :
      - "public"     : toutes les adresses sont publiques (connexion autorisée)
      - "interdit"   : au moins une adresse est interne ou réservée
      - "non_resolu" : le nom n'a pas pu être résolu par le DNS
    Retourne {"statut", "adresses", "motif"}.
    """
    try:
        resultats = socket.getaddrinfo(hote, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return {"statut": "non_resolu", "adresses": [],
                "motif": "Le nom de domaine n'a pas pu être résolu"}
    except UnicodeError:
        raise UrlInvalide("Le nom de domaine est invalide") from None

    # On retire l'éventuel identifiant de zone IPv6 (ex. fe80::1%eth0)
    adresses = sorted({r[4][0].split("%")[0] for r in resultats})

    interdites = [a for a in adresses if not _est_publique(a)]
    if interdites:
        return {"statut": "interdit", "adresses": adresses,
                "motif": "Adresse interne ou réservée refusée : "
                         + ", ".join(interdites)}

    return {"statut": "public", "adresses": adresses, "motif": ""}


def controler_url(texte):
    """
    Valide l'URL puis vérifie son hôte.
    Retourne le dictionnaire de valider_url avec une clé "controle_hote".
    """
    infos = valider_url(texte)
    infos["controle_hote"] = verifier_hote(infos["hote"])
    return infos