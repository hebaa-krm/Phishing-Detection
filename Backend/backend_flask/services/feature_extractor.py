# -*- coding: utf-8 -*-
"""
feature_extractor.py
Calcule les 8 caractéristiques du dataset qui dépendent uniquement du
TEXTE de l'URL. Aucune connexion réseau n'est faite ici.

Encodage identique au dataset :
   1 = signe de légitimité, 0 = suspect, -1 = signe de phishing.
"""

import ipaddress
import re

# Services de raccourcissement connus (liste non exhaustive)
SERVICES_RACCOURCISSEMENT = (
    "bit.ly", "goo.gl", "tinyurl.com", "ow.ly", "t.co", "is.gd", "buff.ly",
    "adf.ly", "bit.do", "tr.im", "cli.gs", "tiny.cc", "rebrand.ly",
    "cutt.ly", "shorturl.at", "lnkd.in", "db.tt", "qr.ae", "v.gd", "x.co",
    "1url.com", "tweez.me", "vzturl.com", "qr.net", "scrnch.me",
)

# Suffixes à deux niveaux courants : "example.co.uk" n'a pas de sous-domaine
SUFFIXES_DEUX_NIVEAUX = (
    "co.uk", "ac.uk", "org.uk", "gov.uk", "com.au", "co.jp", "co.in",
    "com.br", "co.za", "com.tr", "com.cn", "co.nz", "com.mx",
    "ac.ma", "gov.ma", "co.ma", "org.ma",
)

# IP écrite en entier (2130706433), en hexadécimal (0x7f.0.0.1) ou raccourcie (127.1)
MOTIF_IP_DETOURNEE = re.compile(r"^(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+)){0,3}$")


def calculer_having_ip_address(hote):
    """-1 si l'hôte est une adresse IP, sinon 1."""
    hote = hote.lower()
    try:
        ipaddress.ip_address(hote)      # IPv4 ou IPv6 classique
        return -1
    except ValueError:
        pass
    if MOTIF_IP_DETOURNEE.match(hote):  # écritures détournées
        return -1
    return 1


def calculer_url_length(url):
    """1 si moins de 54 caractères, 0 de 54 à 75, -1 au-delà."""
    longueur = len(url)
    if longueur < 54:
        return 1
    if longueur <= 75:
        return 0
    return -1


def calculer_shortining_service(hote):
    """-1 si l'hôte est un service de raccourcissement connu, sinon 1."""
    hote = hote.lower()
    for service in SERVICES_RACCOURCISSEMENT:
        if hote == service or hote.endswith("." + service):
            return -1
    return 1


def calculer_having_at_symbol(url):
    """-1 si l'URL contient @, sinon 1."""
    return -1 if "@" in url else 1


def calculer_double_slash_redirecting(url):
    """-1 si le dernier // se trouve après la position 7, sinon 1."""
    return -1 if url.rfind("//") > 7 else 1


def calculer_prefix_suffix(hote):
    """-1 si le nom de domaine contient un tiret, sinon 1."""
    return -1 if "-" in hote else 1


def calculer_having_sub_domain(hote):
    """1 si 1 point (ou moins), 0 si 2 points, -1 si 3 points ou plus."""
    hote = hote.lower()
    if hote.startswith("www."):
        hote = hote[4:]
    nb_points = hote.count(".")
    for suffixe in SUFFIXES_DEUX_NIVEAUX:
        if hote.endswith("." + suffixe):
            nb_points -= 1
            break
    if nb_points <= 1:
        return 1
    if nb_points == 2:
        return 0
    return -1


def calculer_https_token(hote):
    """-1 si le mot 'https' apparaît dans le nom de domaine, sinon 1."""
    return -1 if "https" in hote.lower() else 1


def extraire_caracteristiques_url(url, hote):
    """
    url  : l'URL validée (texte complet)
    hote : le nom de domaine, fourni par valider_url()
    Retourne les 8 caractéristiques, avec les noms exacts du dataset,
    dans l'ordre attendu par le modèle.
    """
    return {
        "having_ip_address": calculer_having_ip_address(hote),
        "url_length": calculer_url_length(url),
        "shortining_service": calculer_shortining_service(hote),
        "having_at_symbol": calculer_having_at_symbol(url),
        "double_slash_redirecting": calculer_double_slash_redirecting(url),
        "prefix_suffix": calculer_prefix_suffix(hote),
        "having_sub_domain": calculer_having_sub_domain(hote),
        "https_token": calculer_https_token(hote),
    }