# -*- coding: utf-8 -*-
"""
test_url_validator.py
Teste la validation des URL et la protection SSRF.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.url_validator import valider_url, verifier_hote, controler_url, UrlInvalide

echecs = 0


def verifier(nom, condition):
    global echecs
    if not condition:
        echecs += 1
    print(("OK      " if condition else "ERREUR  ") + nom)


print("=== A. URL qui doivent être refusées (forme invalide) ===")
a_refuser = [
    ("", "vide"),
    ("     ", "espaces seulement"),
    ("example.com", "sans http:// ni https://"),
    ("ftp://example.com", "schéma ftp"),
    ("file:///etc/passwd", "schéma file"),
    ("javascript:alert(1)", "schéma javascript"),
    ("http://", "sans nom de domaine"),
    ("http://exa mple.com", "espace dans l'URL"),
    ("http://[::1/", "crochet non fermé"),
    ("http://example.com:99999", "port invalide"),
    ("https://example.com/" + "a" * 2100, "trop longue"),
]
for texte, description in a_refuser:
    try:
        valider_url(texte)
        verifier("refusée : " + description, False)
    except UrlInvalide:
        verifier("refusée : " + description, True)

print("\n=== B. URL valides : lecture correcte de l'hôte ===")
r = valider_url("https://example.com/login?x=1")
verifier("hôte = example.com", r["hote"] == "example.com")
r = valider_url("http://google.com@evil.com/")
verifier("avec @ : l'hôte réel est evil.com", r["hote"] == "evil.com")
r = valider_url("HTTPS://Example.COM:8443/a")
verifier("schéma https, port 8443, hôte en minuscules",
         r["schema"] == "https" and r["port"] == 8443 and r["hote"] == "example.com")

print("\n=== C. Hôtes qui doivent être INTERDITS (SSRF) ===")
interdits = [
    "http://127.0.0.1/", "http://localhost/", "http://0.0.0.0/",
    "http://10.0.0.5/", "http://192.168.1.1/", "http://172.16.0.1/",
    "http://169.254.169.254/latest/meta-data/", "http://100.64.0.1/",
    "http://[::1]/", "http://[::ffff:127.0.0.1]/",
]
for texte in interdits:
    infos = controler_url(texte)
    statut = infos["controle_hote"]["statut"]
    verifier("interdit : " + texte + "  (statut : " + statut + ")",
             statut == "interdit")

print("\n=== D. Écritures détournées : ne doivent JAMAIS être 'public' ===")
detournees = ["http://2130706433/", "http://0x7f.0.0.1/",
              "http://017700000001/", "http://127.1/"]
for texte in detournees:
    infos = controler_url(texte)
    statut = infos["controle_hote"]["statut"]
    verifier("pas public : " + texte + "  (statut : " + statut + ")",
             statut != "public")

print("\n=== E. Informatif (nécessite Internet, rien n'est compté) ===")
for texte in ["https://example.com/",
              "https://ce-domaine-n-existe-pas-xyz123.com/"]:
    infos = controler_url(texte)
    print(texte, "->", infos["controle_hote"]["statut"],
          infos["controle_hote"]["adresses"])

print("\n=== RÉSUMÉ ===")
print("Tous les tests sont OK" if echecs == 0
      else str(echecs) + " test(s) en échec")
