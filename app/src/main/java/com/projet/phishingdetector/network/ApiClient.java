package com.projet.phishingdetector.network;

import android.os.Handler;
import android.os.Looper;

import com.projet.phishingdetector.utils.Constantes;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Envoie des requêtes JSON au serveur Flask.
 * Android interdit le réseau sur le thread principal : la requête s'exécute
 * donc sur un thread séparé, puis le résultat est renvoyé sur le thread
 * principal (celui de l'écran) grâce à un Handler.
 */
public class ApiClient {

    /** Ce que l'écran reçoit à la fin d'une requête. */
    public static class ReponseApi {
        /** Code HTTP (200, 401...), ou -1 si le serveur n'a pas pu être joint. */
        public final int codeHttp;
        /** Corps JSON de la réponse (peut être null). */
        public final JSONObject corps;

        ReponseApi(int codeHttp, JSONObject corps) {
            this.codeHttp = codeHttp;
            this.corps = corps;
        }

        public boolean erreurReseau() {
            return codeHttp == -1;
        }

        public boolean reussie() {
            return codeHttp >= 200 && codeHttp < 300;
        }

        /** Le message d'erreur du serveur, ou une valeur par défaut. */
        public String message(String parDefaut) {
            if (corps != null) {
                String message = corps.optString("message", "");
                if (!message.isEmpty()) {
                    return message;
                }
            }
            return parDefaut;
        }
    }

    /** Fonction appelée avec le résultat, sur le thread principal. */
    public interface Rappel {
        void surReponse(ReponseApi reponse);
    }

    private static final ExecutorService THREADS = Executors.newFixedThreadPool(3);
    private static final Handler THREAD_PRINCIPAL = new Handler(Looper.getMainLooper());

    private ApiClient() {
    }

    /**
     * Lance une requête sans bloquer l'écran.
     *
     * @param methode  "GET", "POST" ou "DELETE"
     * @param chemin   par exemple "/auth/login"
     * @param corps    JSON à envoyer (ou null)
     * @param token    jeton de connexion (ou null)
     * @param deviceId identifiant de visiteur (ou null)
     * @param rappel   reçoit le résultat
     */
    public static void appeler(String methode, String chemin, JSONObject corps,
                               String token, String deviceId, Rappel rappel) {
        THREADS.execute(() -> {
            ReponseApi reponse = executer(methode, chemin, corps, token, deviceId);
            THREAD_PRINCIPAL.post(() -> rappel.surReponse(reponse));
        });
    }

    private static ReponseApi executer(String methode, String chemin, JSONObject corps,
                                       String token, String deviceId) {
        HttpURLConnection connexion = null;
        try {
            URL url = new URL(Constantes.BASE_URL + chemin);
            connexion = (HttpURLConnection) url.openConnection();
            connexion.setRequestMethod(methode);
            connexion.setConnectTimeout(Constantes.DELAI_CONNEXION_MS);
            connexion.setReadTimeout(Constantes.DELAI_LECTURE_MS);
            connexion.setRequestProperty("Accept", "application/json");
            if (token != null) {
                connexion.setRequestProperty("Authorization", "Bearer " + token);
            }
            if (deviceId != null) {
                connexion.setRequestProperty("X-Device-Id", deviceId);
            }

            if (corps != null) {
                byte[] donnees = corps.toString().getBytes(StandardCharsets.UTF_8);
                connexion.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                connexion.setDoOutput(true);
                try (OutputStream sortie = connexion.getOutputStream()) {
                    sortie.write(donnees);
                }
            }

            int code = connexion.getResponseCode();
            // En cas d'erreur (401, 422...), la réponse est dans le flux d'erreur
            InputStream flux = code >= 400 ? connexion.getErrorStream()
                    : connexion.getInputStream();
            String texte = lire(flux);
            return new ReponseApi(code, convertirEnJson(texte));

        } catch (IOException e) {
            return new ReponseApi(-1, null);
        } finally {
            if (connexion != null) {
                connexion.disconnect();
            }
        }
    }

    private static String lire(InputStream flux) throws IOException {
        if (flux == null) {
            return "";
        }
        StringBuilder resultat = new StringBuilder();
        try (BufferedReader lecteur = new BufferedReader(
                new InputStreamReader(flux, StandardCharsets.UTF_8))) {
            String ligne;
            while ((ligne = lecteur.readLine()) != null) {
                resultat.append(ligne);
            }
        }
        return resultat.toString();
    }

    private static JSONObject convertirEnJson(String texte) {
        if (texte == null || texte.isEmpty()) {
            return null;
        }
        try {
            return new JSONObject(texte);
        } catch (JSONException e) {
            return null;
        }
    }
}