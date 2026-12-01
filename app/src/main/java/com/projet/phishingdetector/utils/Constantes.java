package com.projet.phishingdetector.utils;

/**
 * Valeurs partagées par toute l'application.
 */
public class Constantes {

    /**
     * Adresse du serveur Flask.
     *  - Émulateur Android : http://10.0.2.2:5000
     *  - Téléphone en USB avec "adb reverse" : http://127.0.0.1:5000
     * En production, il faudra une adresse en HTTPS.
     */
    public static final String BASE_URL = "http://10.0.2.2:5000";

    /** Délai maximal pour établir la connexion (millisecondes). */
    public static final int DELAI_CONNEXION_MS = 10000;

    /** Délai maximal pour recevoir la réponse (millisecondes).
     *  Une analyse HTTPS peut durer plusieurs secondes côté serveur. */
    public static final int DELAI_LECTURE_MS = 30000;

    private Constantes() {
        // Classe d'outils : on ne crée jamais d'objet de ce type
    }
}