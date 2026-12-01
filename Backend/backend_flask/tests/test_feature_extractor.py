# -*- coding: utf-8 -*-
"""
test_feature_extractor.py
Vérifie les 8 caractéristiques calculées à partir du texte de l'URL.
Chaque résultat attendu vient des règles, pas du code testé.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import CHEMIN_INFOS
from services.url_validator import valider_url
from services.feature_extractor import extraire_caracteristiques_url

echecs = 0


def verifier(nom, condition):
    global echecs
    if not condition:
        echecs += 1
    print(("OK      " if condition else "ERREUR  ") + nom)


def calculer(url):
    infos = valider_url(url)
    return extraire_caracteristiques_url(infos["url"], infos["hote"])


def verifier_cas(url, attendu):
    """Compare seulement les variables indiquées dans 'attendu'."""
    obtenu = calculer(url)
    ecarts = {k: (v, obtenu[k]) for k, v in attendu.items() if obtenu[k] != v}
    verifier(url if len(url) < 70 else url[:67] + "...", not ecarts)
    if ecarts:
        print("         (attendu, obtenu) :", ecarts)


TOUT_A_1 = {"having_ip_address": 1, "url_length": 1, "shortining_service": 1,
            "having_at_symbol": 1, "double_slash_redirecting": 1,
            "prefix_suffix": 1, "having_sub_domain": 1, "https_token": 1}

print("=== A. Structure du résultat ===")
res = calculer("https://example.com/")
infos_modele = json.load(open(CHEMIN_INFOS, encoding="utf-8"))
verifier("8 variables calculées", len(res) == 8)
verifier("noms présents dans le modèle",
         all(nom in infos_modele["variables_dans_l_ordre"] for nom in res))
verifier("ordre identique à celui du modèle",
         list(res) == infos_modele["variables_dans_l_ordre"][:8])
verifier("valeurs dans {-1, 0, 1}", all(v in (-1, 0, 1) for v in res.values()))

print("\n=== B. Exemples complets ===")
verifier_cas("https://www.google.com/", TOUT_A_1)
verifier_cas("http://https-www-paypal-it-mpp-home.soft-hair.com/",
             {**TOUT_A_1, "prefix_suffix": -1, "having_sub_domain": 0,
              "https_token": -1})
verifier_cas("http://google.com@evil.com/",
             {**TOUT_A_1, "having_at_symbol": -1})

print("\n=== C. having_ip_address ===")
for url in ["http://125.98.3.123/fake.html", "http://127.0.0.1/",
            "http://2130706433/", "http://0x7f.0.0.1/", "http://127.1/",
            "http://[::1]/"]:
    verifier_cas(url, {"having_ip_address": -1})
for url in ["https://123.com/", "https://example.com/"]:
    verifier_cas(url, {"having_ip_address": 1})
verifier_cas("http://125.98.3.123/fake.html", {"url_length": 1})

print("\n=== D. url_length (frontières 53 / 54 / 75 / 76) ===")
base = "http://example.com/"   # 19 caractères
for n, attendu in [(34, 1), (35, 0), (56, 0), (57, -1)]:
    url = base + "a" * n
    print("   longueur", len(url), "-> attendu", attendu)
    verifier_cas(url, {"url_length": attendu})

print("\n=== E. shortining_service ===")
verifier_cas("https://bit.ly/abc123", {"shortining_service": -1})
verifier_cas("https://tinyurl.com/abc", {"shortining_service": -1})
verifier_cas("https://www.bit.ly/x", {"shortining_service": -1})
verifier_cas("https://notbit.ly/x", {"shortining_service": 1})
verifier_cas("https://example.com/", {"shortining_service": 1})

print("\n=== F. having_at_symbol ===")
verifier_cas("https://example.com/a@b", {"having_at_symbol": -1})
verifier_cas("https://example.com/a", {"having_at_symbol": 1})

print("\n=== G. double_slash_redirecting ===")
verifier_cas("https://example.com/", {"double_slash_redirecting": 1})
verifier_cas("http://example.com/a/b", {"double_slash_redirecting": 1})
verifier_cas("http://example.com//x", {"double_slash_redirecting": -1})
verifier_cas("http://example.com/go=http://evil.com",
             {"double_slash_redirecting": -1})

print("\n=== H. prefix_suffix (tiret dans le domaine seulement) ===")
verifier_cas("https://my-bank.com/", {"prefix_suffix": -1})
verifier_cas("https://example.com/my-page", {"prefix_suffix": 1})

print("\n=== I. having_sub_domain ===")
for url, attendu in [
    ("https://example.com/", 1),
    ("https://www.example.com/", 1),
    ("https://login.example.com/", 0),
    ("https://www.login.example.com/", 0),
    ("https://a.b.example.com/", -1),
    ("https://example.co.uk/", 1),
    ("https://www.example.co.uk/", 1),
    ("https://shop.example.co.uk/", 0),
]:
    verifier_cas(url, {"having_sub_domain": attendu})

print("\n=== J. https_token (domaine seulement) ===")
verifier_cas("https://www.example.com/", {"https_token": 1})
verifier_cas("https://example.com/https", {"https_token": 1})
verifier_cas("http://https-secure.example.com/", {"https_token": -1})

print("\n=== K. Informatif : exemples affichés ===")
for url in ["https://www.google.com/",
            "http://https-www-paypal-it-mpp-home.soft-hair.com/",
            "http://125.98.3.123/fake.html"]:
    print(url)
    print("  ", calculer(url))

print("\n=== RÉSUMÉ ===")
print("Tous les tests sont OK" if echecs == 0
      else str(echecs) + " test(s) en échec")