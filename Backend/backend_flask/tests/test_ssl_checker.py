# -*- coding: utf-8 -*-
"""
test_ssl_checker.py
Teste le calcul de sslfinal_state.
 - Partie A : sans réseau (règles et sécurité)
 - Partie B : avec Internet (sites de test publics)
Un résultat "analyse impossible" en partie B est IGNORÉ, pas compté en erreur.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ssl_checker import calculer_sslfinal_state

echecs = 0
ignores = 0


def verifier(nom, condition):
    global echecs
    if not condition:
        echecs += 1
    print(("OK      " if condition else "ERREUR  ") + nom)


def verifier_reseau(hote, attendu):
    """Appelle le vrai site et compare avec la valeur attendue."""
    global ignores
    r = calculer_sslfinal_state("https", hote)
    if r["valeur"] is None:
        ignores += 1
        print("IGNORÉ  " + hote + " -> analyse impossible : " + r["detail"])
    else:
        verifier(hote + " -> " + str(r["valeur"]) + " (attendu " + str(attendu)
                 + ") : " + r["detail"][:70], r["valeur"] == attendu)


print("=== A. Sans réseau ===")
r = calculer_sslfinal_state("http", "example.com")
verifier("http -> -1 sans connexion", r["valeur"] == -1)

for hote in ["127.0.0.1", "localhost", "10.0.0.5", "169.254.169.254", "::1"]:
    r = calculer_sslfinal_state("https", hote)
    verifier("https://" + hote + " -> refusé par sécurité, aucune valeur",
             r["valeur"] is None and "refus" in r["detail"].lower())

r = calculer_sslfinal_state("https", "ce-domaine-n-existe-pas-xyz123.com")
verifier("domaine inexistant -> analyse impossible", r["valeur"] is None)

print("\n=== B. Avec Internet ===")
verifier_reseau("example.com", 1)
print("(badssl.com est un site public de test pour ces cas de certificats)")
verifier_reseau("expired.badssl.com", 0)
verifier_reseau("self-signed.badssl.com", 0)
verifier_reseau("wrong.host.badssl.com", 0)
verifier_reseau("untrusted-root.badssl.com", 0)

print("\n=== RÉSUMÉ ===")
print(("Tous les tests sont OK" if echecs == 0
       else str(echecs) + " test(s) en échec")
      + " | ignorés faute de réseau : " + str(ignores))