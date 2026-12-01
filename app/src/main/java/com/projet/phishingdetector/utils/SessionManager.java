package com.projet.phishingdetector.utils;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.UUID;

/**
 * Garde la session de l'utilisateur sur le téléphone (SharedPreferences).
 * Trois états possibles :
 *  - aucune session        : l'écran de connexion s'affiche
 *  - mode visiteur         : rôle "visitor", pas de jeton
 *  - utilisateur connecté  : jeton + rôle "user" ou "admin"
 *
 * Limite à noter dans le rapport : le jeton est dans le stockage privé de
 * l'application, mais n'est pas chiffré.
 */
public class SessionManager {

    private static final String FICHIER = "session_phishing_detector";
    private static final String CLE_TOKEN = "token";
    private static final String CLE_ROLE = "role";
    private static final String CLE_NOM = "nom";
    private static final String CLE_EMAIL = "email";
    private static final String CLE_DEVICE_ID = "device_id";

    public static final String ROLE_VISITEUR = "visitor";
    public static final String ROLE_UTILISATEUR = "user";
    public static final String ROLE_ADMIN = "admin";

    private final SharedPreferences preferences;

    public SessionManager(Context contexte) {
        preferences = contexte.getApplicationContext()
                .getSharedPreferences(FICHIER, Context.MODE_PRIVATE);
    }

    /** Identifiant du visiteur, créé une fois et conservé même après déconnexion. */
    public String getDeviceId() {
        String id = preferences.getString(CLE_DEVICE_ID, null);
        if (id == null) {
            id = UUID.randomUUID().toString();
            preferences.edit().putString(CLE_DEVICE_ID, id).apply();
        }
        return id;
    }

    public void ouvrirSession(String token, String role, String nom, String email) {
        preferences.edit()
                .putString(CLE_TOKEN, token)
                .putString(CLE_ROLE, role)
                .putString(CLE_NOM, nom)
                .putString(CLE_EMAIL, email)
                .apply();
    }

    public void ouvrirModeVisiteur() {
        preferences.edit()
                .remove(CLE_TOKEN)
                .putString(CLE_ROLE, ROLE_VISITEUR)
                .remove(CLE_NOM)
                .remove(CLE_EMAIL)
                .apply();
    }

    /** Efface la session mais garde l'identifiant de visiteur (le quota reste). */
    public void fermerSession() {
        preferences.edit()
                .remove(CLE_TOKEN)
                .remove(CLE_ROLE)
                .remove(CLE_NOM)
                .remove(CLE_EMAIL)
                .apply();
    }

    public boolean aUneSession() {
        return preferences.getString(CLE_ROLE, null) != null;
    }

    public boolean estConnecte() {
        return preferences.getString(CLE_TOKEN, null) != null;
    }

    public boolean estVisiteur() {
        return ROLE_VISITEUR.equals(getRole());
    }

    public boolean estAdmin() {
        return estConnecte() && ROLE_ADMIN.equals(getRole());
    }

    public String getToken() {
        return preferences.getString(CLE_TOKEN, null);
    }

    public String getRole() {
        return preferences.getString(CLE_ROLE, null);
    }

    public String getNom() {
        return preferences.getString(CLE_NOM, "");
    }

    public String getEmail() {
        return preferences.getString(CLE_EMAIL, "");
    }
}