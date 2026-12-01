# -*- coding: utf-8 -*-
"""
test_api.py
Teste l'API avec le client de test de Flask (pas besoin de lancer le serveur).
Les analyses se font en tant que visiteur, avec une base temporaire
et un quota élargi pour ne pas être limité pendant le test.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
dossier_temp = tempfile.mkdtemp()
config.CHEMIN_BDD = os.path.join(dossier_temp, "test.db")
config.CHEMIN_SECRET = os.path.join(dossier_temp, "secret.key")
config.VISITEUR_MAX_ANALYSES = 100

from app import app

client = app.test_client()
echecs = 0
ignores = 0
EN_TETES = {"X-Device-Id": "visiteur-test-api-0001"}


def verifier(nom, condition):
    global echecs
    if not condition:
        echecs += 1
    print(("OK      " if condition else "ERREUR  ") + nom)


def analyser(url):
    return client.post("/analyze", json={"url": url}, headers=EN_TETES)


print("=== A. Santé et erreurs de requête ===")
r = client.get("/health")
verifier("GET /health -> 200 et status ok",
         r.status_code == 200 and r.get_json()["status"] == "ok")

r = client.get("/analyze")
verifier("GET /analyze -> 405 en JSON",
         r.status_code == 405 and r.get_json()["status"] == "error")

r = client.get("/nimporte-quoi")
verifier("route inconnue -> 404 en JSON", r.status_code == 404)

r = client.post("/analyze", json={"url": "https://example.com"})
verifier("analyse sans identité -> 401 login_required",
         r.status_code == 401 and r.get_json()["error_code"] == "login_required")

r = client.post("/analyze", data="ceci n'est pas du json",
                content_type="application/json", headers=EN_TETES)
verifier("JSON invalide -> 400 invalid_request",
         r.status_code == 400 and r.get_json()["error_code"] == "invalid_request")

r = client.post("/analyze", json={"autre": "x"}, headers=EN_TETES)
verifier("champ 'url' absent -> 400 invalid_request",
         r.status_code == 400 and r.get_json()["error_code"] == "invalid_request")

r = client.post("/analyze", json={"url": 12345}, headers=EN_TETES)
verifier("url n'est pas du texte -> 400 invalid_url",
         r.status_code == 400 and r.get_json()["error_code"] == "invalid_url")

r = client.post("/analyze", data="x" * 20000, content_type="application/json",
                headers=EN_TETES)
verifier("corps trop gros -> 413", r.status_code == 413)

print("\n=== B. URL refusées ===")
for url in ["", "example.com", "ftp://example.com", "javascript:alert(1)"]:
    r = analyser(url)
    verifier("invalid_url : " + repr(url),
             r.status_code == 400 and r.get_json()["error_code"] == "invalid_url")

for url in ["http://127.0.0.1/", "http://localhost/", "https://10.0.0.5/",
            "http://169.254.169.254/latest/meta-data/"]:
    r = analyser(url)
    verifier("forbidden_host : " + url,
             r.status_code == 400 and r.get_json()["error_code"] == "forbidden_host")

print("\n=== C. Analyses réussies ===")
CLES = ["status", "url", "prediction", "risk_level", "phishing_probability",
        "confidence", "model", "features", "notes", "disclaimer", "role"]

r = analyser("http://https-www-paypal-it-mpp-home.soft-hair.com/login")
corps = r.get_json()
verifier("URL http:// -> 200 avec toutes les clés",
         r.status_code == 200 and all(c in corps for c in CLES))
if r.status_code == 200:
    verifier("sslfinal_state = -1 pour une URL http",
             corps["features"]["sslfinal_state"] == -1)
    verifier("9 caractéristiques envoyées au modèle",
             len(corps["features"]) == 9)
    verifier("prédiction Phishing ou Legitimate",
             corps["prediction"] in ("Phishing", "Legitimate"))
    verifier("risk_level Low, Medium ou High",
             corps["risk_level"] in ("Low", "Medium", "High"))
    verifier("probabilités entre 0 et 1",
             0 <= corps["phishing_probability"] <= 1
             and 0 <= corps["confidence"] <= 1)
    print("   Résultat :", corps["prediction"], "|", corps["risk_level"],
          "| proba phishing :", corps["phishing_probability"])

print("\n=== D. Avec Internet ===")
r = analyser("https://example.com/")
if r.status_code == 200:
    corps = r.get_json()
    verifier("https://example.com/ -> 200", True)
    print("   Résultat :", corps["prediction"], "|", corps["risk_level"],
          "| proba phishing :", corps["phishing_probability"],
          "| sslfinal_state :", corps["features"]["sslfinal_state"])
else:
    ignores += 1
    print("IGNORÉ  https://example.com/ ->", r.status_code, r.get_json().get("message"))

r = analyser("https://ce-domaine-n-existe-pas-xyz123.com/")
corps = r.get_json()
verifier("domaine https inexistant -> 422, status unable, aucune prédiction",
         r.status_code == 422 and corps["status"] == "unable"
         and "prediction" not in corps)
print("   Message :", corps.get("message"))

print("\n=== RÉSUMÉ ===")
print(("Tous les tests sont OK" if echecs == 0
       else str(echecs) + " test(s) en échec")
      + " | ignorés faute de réseau : " + str(ignores))