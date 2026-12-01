# -*- coding: utf-8 -*-
"""
test_auth.py
Teste les rôles (visiteur / utilisateur / admin), la connexion, les jetons,
la limitation des tentatives et le quota des visiteurs.
Utilise une base de données temporaire.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
# Base et clé temporaires : AVANT d'importer l'application
dossier_temp = tempfile.mkdtemp()
config.CHEMIN_BDD = os.path.join(dossier_temp, "test.db")
config.CHEMIN_SECRET = os.path.join(dossier_temp, "secret.key")

from app import app
from services import auth_service
from services.database import executer

client = app.test_client()
echecs = 0
MDP = "Motdepasse123"
URL_TEST = "http://https-www-paypal-it-mpp-home.soft-hair.com/login"


def verifier(nom, condition):
    global echecs
    if not condition:
        echecs += 1
    print(("OK      " if condition else "ERREUR  ") + nom)


def requete(methode, url, corps=None, jeton=None, device=None):
    en_tetes = {}
    if jeton:
        en_tetes["Authorization"] = "Bearer " + jeton
    if device:
        en_tetes["X-Device-Id"] = device
    if methode == "GET":
        return client.get(url, headers=en_tetes)
    if methode == "DELETE":
        return client.delete(url, headers=en_tetes)
    return client.post(url, json=corps, headers=en_tetes)


def code(reponse):
    return reponse.get_json().get("error_code")


def connecter(email):
    r = requete("POST", "/auth/login", {"email": email, "password": MDP})
    return r.get_json()["token"]


print("=== A. Pas d'inscription publique ===")
r = requete("POST", "/auth/register",
            {"name": "Pirate", "email": "pirate@test.com", "password": MDP})
verifier("POST /auth/register n'existe pas -> 404", r.status_code == 404)

print("\n=== B. Connexion ===")
auth_service.creer_utilisateur("Admin Test", "admin@test.com", MDP, "admin")
r = requete("POST", "/auth/login", {"email": "admin@test.com", "password": MDP})
verifier("connexion admin -> 200, rôle admin",
         r.status_code == 200 and r.get_json()["user"]["role"] == "admin")
jeton_admin = r.get_json()["token"]
r = requete("POST", "/auth/login", {"email": "  ADMIN@test.com ", "password": MDP})
verifier("email insensible à la casse et aux espaces", r.status_code == 200)
r_faux = requete("POST", "/auth/login", {"email": "admin@test.com", "password": "Mauvais123"})
r_inconnu = requete("POST", "/auth/login", {"email": "inconnu@test.com", "password": MDP})
verifier("mauvais mot de passe -> 401",
         r_faux.status_code == 401 and code(r_faux) == "invalid_credentials")
verifier("email inconnu -> 401 avec le MÊME message",
         r_inconnu.status_code == 401
         and r_inconnu.get_json()["message"] == r_faux.get_json()["message"])
r = requete("POST", "/auth/login", {"email": "admin@test.com"})
verifier("mot de passe absent -> 400", r.status_code == 400)

print("\n=== C. Jetons ===")
r = requete("GET", "/auth/me", jeton=jeton_admin)
verifier("/auth/me avec jeton valide -> 200",
         r.status_code == 200 and r.get_json()["user"]["email"] == "admin@test.com")
verifier("/auth/me sans jeton -> 401", requete("GET", "/auth/me").status_code == 401)
verifier("/auth/me jeton inventé -> 401",
         requete("GET", "/auth/me", jeton="abc.def.ghi").status_code == 401)
verifier("/auth/me jeton modifié -> 401",
         requete("GET", "/auth/me", jeton=jeton_admin + "x").status_code == 401)
duree = auth_service.DUREE_JETON_SECONDES
auth_service.DUREE_JETON_SECONDES = -1
verifier("jeton expiré -> 401",
         requete("GET", "/auth/me", jeton=jeton_admin).status_code == 401)
auth_service.DUREE_JETON_SECONDES = duree

print("\n=== D. L'admin crée des utilisateurs ===")
r = requete("POST", "/admin/users",
            {"name": "Alice Test", "email": "Alice@Test.com", "password": MDP},
            jeton=jeton_admin)
verifier("admin crée un utilisateur -> 201, rôle user, email en minuscules",
         r.status_code == 201 and r.get_json()["user"]["role"] == "user"
         and r.get_json()["user"]["email"] == "alice@test.com")
verifier("le mot de passe n'est pas renvoyé",
         MDP not in r.get_data(as_text=True) and "hash" not in r.get_data(as_text=True))
id_alice = r.get_json()["user"]["id"]

r = requete("POST", "/admin/users",
            {"name": "Faux Admin", "email": "faux@test.com", "password": MDP,
             "role": "admin"}, jeton=jeton_admin)
verifier("le champ role est ignoré : le compte créé reste user",
         r.status_code == 201 and r.get_json()["user"]["role"] == "user")
id_faux = r.get_json()["user"]["id"]

r = requete("POST", "/admin/users",
            {"name": "Alice 2", "email": "alice@test.com", "password": MDP},
            jeton=jeton_admin)
verifier("email déjà utilisé -> 409", r.status_code == 409 and code(r) == "email_taken")

for nom, corps_invalide in [
    ("email invalide", {"name": "Bob", "email": "pas-un-email", "password": MDP}),
    ("mot de passe trop court", {"name": "Bob", "email": "bob@test.com", "password": "abc1"}),
    ("mot de passe sans chiffre", {"name": "Bob", "email": "bob@test.com", "password": "Motdepassesans"}),
    ("nom manquant", {"email": "bob@test.com", "password": MDP}),
]:
    r = requete("POST", "/admin/users", corps_invalide, jeton=jeton_admin)
    verifier("refusé : " + nom, r.status_code == 400 and code(r) == "invalid_data")

r = requete("GET", "/admin/users", jeton=jeton_admin)
verifier("admin liste les comptes sans mot de passe haché",
         r.status_code == 200 and len(r.get_json()["users"]) == 3
         and "hash" not in r.get_data(as_text=True))

print("\n=== E. Un utilisateur simple n'a pas les droits d'admin ===")
jeton_alice = connecter("alice@test.com")
r = requete("POST", "/admin/users",
            {"name": "Intrus", "email": "intrus@test.com", "password": MDP},
            jeton=jeton_alice)
verifier("user : créer un compte -> 403", r.status_code == 403)
verifier("user : lister les comptes -> 403",
         requete("GET", "/admin/users", jeton=jeton_alice).status_code == 403)
verifier("user : supprimer un compte -> 403",
         requete("DELETE", "/admin/users/" + str(id_faux), jeton=jeton_alice).status_code == 403)
verifier("sans jeton : créer un compte -> 401",
         requete("POST", "/admin/users", {"name": "X Y", "email": "x@test.com",
                                          "password": MDP}).status_code == 401)
verifier("sans jeton : supprimer un compte -> 401",
         requete("DELETE", "/admin/users/" + str(id_faux)).status_code == 401)

print("\n=== F. Suppression de comptes ===")
verifier("admin supprime un utilisateur -> 200",
         requete("DELETE", "/admin/users/" + str(id_faux), jeton=jeton_admin).status_code == 200)
verifier("le compte supprimé n'existe plus",
         auth_service.trouver_par_id(id_faux) is None)
verifier("supprimer un compte inexistant -> 404",
         requete("DELETE", "/admin/users/99999", jeton=jeton_admin).status_code == 404)
id_admin = auth_service.trouver_par_email("admin@test.com")["id"]
r = requete("DELETE", "/admin/users/" + str(id_admin), jeton=jeton_admin)
verifier("l'admin ne peut pas se supprimer lui-même -> 400", r.status_code == 400)
auth_service.creer_utilisateur("Admin Deux", "admin2@test.com", MDP, "admin")
id_admin2 = auth_service.trouver_par_email("admin2@test.com")["id"]
r = requete("DELETE", "/admin/users/" + str(id_admin2), jeton=jeton_admin)
verifier("on ne peut pas supprimer un autre admin -> 403", r.status_code == 403)

id_dave = requete("POST", "/admin/users",
                  {"name": "Dave Test", "email": "dave@test.com", "password": MDP},
                  jeton=jeton_admin).get_json()["user"]["id"]
jeton_dave = connecter("dave@test.com")
requete("DELETE", "/admin/users/" + str(id_dave), jeton=jeton_admin)
verifier("le jeton d'un compte supprimé est refusé -> 401",
         requete("GET", "/auth/me", jeton=jeton_dave).status_code == 401)

print("\n=== G. Mot de passe stocké haché ===")
ligne = executer("SELECT mot_de_passe_hash FROM utilisateur WHERE email = ?",
                 ("alice@test.com",), "un")
verifier("le mot de passe n'est pas stocké en clair",
         ligne is not None and MDP not in ligne["mot_de_passe_hash"]
         and ligne["mot_de_passe_hash"].startswith("pbkdf2:"))

print("\n=== H. Limitation des tentatives de connexion ===")
for _ in range(5):
    requete("POST", "/auth/login", {"email": "alice@test.com", "password": "Mauvais123"})
r = requete("POST", "/auth/login", {"email": "alice@test.com", "password": MDP})
verifier("après 5 échecs : bloqué (429) même avec le bon mot de passe",
         r.status_code == 429 and code(r) == "too_many_attempts")

print("\n=== I. Visiteurs : 2 analyses maximum ===")
v1 = "visiteur-aaaaaaaaaaaa-1"
v2 = "visiteur-bbbbbbbbbbbb-2"
v3 = "visiteur-cccccccccccc-3"

r = client.post("/analyze", json={"url": URL_TEST})
verifier("sans jeton ni identifiant -> 401", r.status_code == 401 and code(r) == "login_required")
r = requete("POST", "/analyze", {"url": URL_TEST}, device="trop court")
verifier("identifiant de visiteur invalide -> 401", r.status_code == 401)
r = requete("POST", "/analyze", {"url": URL_TEST}, jeton="abc.def.ghi", device=v1)
verifier("jeton invalide + identifiant de visiteur -> 401 (pas de repli en visiteur)",
         r.status_code == 401)

r = requete("GET", "/visitor/status", device=v1)
verifier("visiteur neuf : 2 analyses restantes",
         r.status_code == 200 and r.get_json()["remaining"] == 2)

r = requete("POST", "/analyze", {"url": URL_TEST}, device=v1)
verifier("analyse 1 -> 200, 1 restante",
         r.status_code == 200 and r.get_json()["visitor_remaining"] == 1
         and r.get_json()["role"] == "visitor")
r = requete("POST", "/analyze", {"url": URL_TEST}, device=v1)
verifier("analyse 2 -> 200, 0 restante",
         r.status_code == 200 and r.get_json()["visitor_remaining"] == 0)
r = requete("POST", "/analyze", {"url": URL_TEST}, device=v1)
verifier("analyse 3 -> 403 visitor_limit", r.status_code == 403 and code(r) == "visitor_limit")
verifier("le statut confirme 0 restante",
         requete("GET", "/visitor/status", device=v1).get_json()["remaining"] == 0)

r = requete("POST", "/analyze", {"url": URL_TEST}, device=v2)
verifier("un autre visiteur a son propre quota", r.status_code == 200)

print("   (les cas suivants ne doivent PAS consommer le quota)")
for url in ["", "ftp://exemple.com", "http://127.0.0.1/"]:
    requete("POST", "/analyze", {"url": url}, device=v3)
requete("POST", "/analyze", {"url": "https://ce-domaine-n-existe-pas-xyz123.com/"}, device=v3)
verifier("URL invalides ou analyse impossible : quota intact (2 restantes)",
         requete("GET", "/visitor/status", device=v3).get_json()["remaining"] == 2)

print("\n=== J. Utilisateur connecté : analyses illimitées ===")
jeton_alice2 = connecter("alice@test.com") if False else auth_service.creer_jeton(id_alice)
reussies = 0
for _ in range(3):
    r = requete("POST", "/analyze", {"url": URL_TEST}, jeton=jeton_alice2)
    if r.status_code == 200 and r.get_json()["role"] == "user":
        reussies += 1
verifier("3 analyses de suite (plus que le quota visiteur)", reussies == 3)

print("\n=== K. Le reste de l'API fonctionne toujours ===")
verifier("GET /health -> 200", client.get("/health").status_code == 200)

print("\n=== RÉSUMÉ ===")
print("Tous les tests sont OK" if echecs == 0
      else str(echecs) + " test(s) en échec")