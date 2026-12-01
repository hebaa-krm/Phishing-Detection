package com.projet.phishingdetector.activities;

import android.content.Intent;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.projet.phishingdetector.R;
import com.projet.phishingdetector.network.ApiClient;
import com.projet.phishingdetector.utils.SessionManager;
import com.projet.phishingdetector.utils.UiUtils;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * Analyse d'une URL.
 * - Envoie l'URL au serveur Flask (route /analyze).
 * - Affiche le verdict, le niveau de risque, le score et l'avertissement.
 * - N'ouvre JAMAIS l'URL analysée.
 * - Un visiteur qui a utilisé toutes ses analyses est bloqué : le champ et le
 *   bouton sont désactivés et un bouton "Se connecter" apparaît.
 * Peut recevoir une URL par Intent (scanner QR) : elle est alors analysée
 * directement, avec la source "QR code".
 */
public class AnalyseUrlActivity extends AppCompatActivity {

    public static final String EXTRA_URL = "url";
    public static final String EXTRA_SOURCE = "source";
    public static final String SOURCE_URL = "URL saisie";
    public static final String SOURCE_QR = "QR code";

    private SessionManager session;
    private String source = SOURCE_URL;
    private int maxVisiteur = 2;
    private boolean visiteurBloque = false;

    private EditText edtUrl;
    private Button btnAnalyser;
    private ProgressBar progressAnalyse;
    private TextView txtErreur;
    private TextView txtVisiteurRestantes;
    private LinearLayout blocLimite;
    private TextView txtLimite;
    private Button btnSeConnecter;
    private LinearLayout carteResultat;
    private TextView txtUrlAnalysee;
    private TextView txtVerdict;
    private TextView txtRisque;
    private TextView txtConfiance;
    private TextView txtConseil;
    private TextView txtDisclaimer;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        session = new SessionManager(this);
        if (!session.aUneSession()) {
            ouvrirConnexion();
            return;
        }

        UiUtils.barresEnteteDegrade(this);
        setContentView(R.layout.activity_analyse_url);
        UiUtils.gererBarres(findViewById(R.id.analyseRoot), findViewById(R.id.header));
        UiUtils.demarrerDegradeAnime(findViewById(R.id.header));

        initialiserVues();

        // URL transmise par un autre écran (scanner QR) : on la remplit avant
        // d'activer la surveillance du champ, pour garder la source "QR code"
        String urlRecue = getIntent().getStringExtra(EXTRA_URL);
        boolean urlTransmise = urlRecue != null && !urlRecue.trim().isEmpty();
        if (urlTransmise) {
            String sourceRecue = getIntent().getStringExtra(EXTRA_SOURCE);
            source = sourceRecue != null ? sourceRecue : SOURCE_URL;
            edtUrl.setText(urlRecue);
        }

        configurerActions();

        if (session.estVisiteur()) {
            chargerAnalysesRestantes();
        }
        if (urlTransmise) {
            lancerAnalyse();
        }
    }

    private void initialiserVues() {
        edtUrl = findViewById(R.id.edtUrl);
        btnAnalyser = findViewById(R.id.btnAnalyser);
        progressAnalyse = findViewById(R.id.progressAnalyse);
        txtErreur = findViewById(R.id.txtErreur);
        txtVisiteurRestantes = findViewById(R.id.txtVisiteurRestantes);
        blocLimite = findViewById(R.id.blocLimite);
        txtLimite = findViewById(R.id.txtLimite);
        btnSeConnecter = findViewById(R.id.btnSeConnecter);
        carteResultat = findViewById(R.id.carteResultat);
        txtUrlAnalysee = findViewById(R.id.txtUrlAnalysee);
        txtVerdict = findViewById(R.id.txtVerdict);
        txtRisque = findViewById(R.id.txtRisque);
        txtConfiance = findViewById(R.id.txtConfiance);
        txtConseil = findViewById(R.id.txtConseil);
        txtDisclaimer = findViewById(R.id.txtDisclaimer);
    }

    private void configurerActions() {
        btnAnalyser.setOnClickListener(vue -> lancerAnalyse());

        // Le visiteur bloqué choisit de se connecter : retour à la page de connexion
        btnSeConnecter.setOnClickListener(vue -> {
            session.fermerSession();
            ouvrirConnexion();
        });

        // La touche "Aller" du clavier lance aussi l'analyse
        edtUrl.setOnEditorActionListener((vue, action, evenement) -> {
            if (action == EditorInfo.IME_ACTION_GO) {
                lancerAnalyse();
                return true;
            }
            return false;
        });

        // Si l'utilisateur modifie l'URL, ce n'est plus une URL venue d'un QR code
        edtUrl.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
                source = SOURCE_URL;
            }

            @Override
            public void afterTextChanged(Editable s) {
            }
        });
    }

    /** Pour un visiteur : demande au serveur combien d'analyses lui restent. */
    private void chargerAnalysesRestantes() {
        ApiClient.appeler("GET", "/visitor/status", null, null, session.getDeviceId(), reponse -> {
            if (isFinishing() || isDestroyed() || !reponse.reussie() || reponse.corps == null) {
                return;
            }
            afficherRestantes(reponse.corps.optInt("remaining", -1),
                    reponse.corps.optInt("max", -1));
        });
    }

    /** Affiche le compteur. À 0, le visiteur est bloqué. */
    private void afficherRestantes(int restantes, int maximum) {
        if (maximum >= 0) {
            maxVisiteur = maximum;
        }
        if (restantes < 0) {
            return;
        }
        txtVisiteurRestantes.setText(
                getString(R.string.analyse_visiteur_restantes, restantes, maxVisiteur));
        txtVisiteurRestantes.setVisibility(View.VISIBLE);

        if (restantes == 0 && session.estVisiteur()) {
            bloquerVisiteur();
        }
    }

    /** Plus d'analyse possible : on désactive la saisie et on propose de se connecter. */
    private void bloquerVisiteur() {
        visiteurBloque = true;
        btnAnalyser.setEnabled(false);
        edtUrl.setEnabled(false);
        txtLimite.setText(getString(R.string.visiteur_limite_message, maxVisiteur));
        blocLimite.setVisibility(View.VISIBLE);
    }

    /** Vérifie la saisie, puis envoie l'URL au serveur. */
    private void lancerAnalyse() {
        if (visiteurBloque) {
            return;
        }
        String url = edtUrl.getText().toString().trim();
        if (url.isEmpty()) {
            afficherErreur(getString(R.string.analyse_url_vide));
            return;
        }

        JSONObject corps = new JSONObject();
        try {
            corps.put("url", url);
        } catch (JSONException e) {
            afficherErreur(getString(R.string.erreur_reponse));
            return;
        }

        definirEnCours(true);
        // Compte connecté : jeton. Visiteur : identifiant de l'appareil.
        String token = session.estConnecte() ? session.getToken() : null;
        String deviceId = session.estConnecte() ? null : session.getDeviceId();

        ApiClient.appeler("POST", "/analyze", corps, token, deviceId, reponse -> {
            if (isFinishing() || isDestroyed()) {
                return;   // l'écran a été fermé pendant l'attente
            }
            definirEnCours(false);
            traiterReponse(reponse);
        });
    }

    private void traiterReponse(ApiClient.ReponseApi reponse) {
        if (reponse.erreurReseau()) {
            afficherErreur(getString(R.string.erreur_reseau));
            return;
        }

        // Session d'un compte expirée ou compte supprimé : retour à la connexion
        if (reponse.codeHttp == 401 && session.estConnecte()) {
            session.fermerSession();
            Toast.makeText(this, R.string.session_expiree, Toast.LENGTH_LONG).show();
            ouvrirConnexion();
            return;
        }

        // 422 : le serveur n'a pas pu analyser le site. Aucun verdict n'est donné.
        if (reponse.codeHttp == 422) {
            afficherErreur(reponse.message(getString(R.string.analyse_impossible_titre))
                    + "\n" + getString(R.string.analyse_impossible_conseil));
            return;
        }

        if (!reponse.reussie()) {
            // Quota de visiteur épuisé : on bloque l'écran (pas de message rouge)
            if (reponse.corps != null
                    && "visitor_limit".equals(reponse.corps.optString("error_code"))) {
                txtErreur.setVisibility(View.GONE);
                carteResultat.setVisibility(View.GONE);
                afficherRestantes(0, -1);
                return;
            }
            // Autres refus du serveur (URL invalide, adresse interdite...) : message clair
            afficherErreur(reponse.message(getString(R.string.erreur_reponse)));
            return;
        }

        if (reponse.corps == null) {
            afficherErreur(getString(R.string.erreur_reponse));
            return;
        }
        afficherResultat(reponse.corps);
    }

    /** Affiche le verdict, le niveau de risque, le score et les conseils. */
    private void afficherResultat(JSONObject r) {
        boolean phishing = "Phishing".equals(r.optString("prediction"));
        String risque = r.optString("risk_level", "");

        int couleur;
        String conseil;
        if (phishing || "High".equals(risque)) {
            couleur = R.color.pd_danger;
            conseil = getString(R.string.conseil_phishing);
        } else if ("Medium".equals(risque)) {
            couleur = R.color.pd_alerte;
            conseil = getString(R.string.conseil_moyen);
        } else {
            couleur = R.color.pd_ok;
            conseil = getString(R.string.conseil_legitime);
        }

        txtUrlAnalysee.setText(r.optString("url", ""));
        txtVerdict.setText(phishing ? R.string.verdict_phishing : R.string.verdict_legitime);
        txtVerdict.setTextColor(ContextCompat.getColor(this, couleur));
        txtRisque.setText(getString(R.string.risque_label, libelleRisque(risque)));

        double confiance = r.optDouble("confidence", -1);
        if (confiance >= 0) {
            txtConfiance.setText(getString(R.string.confiance_label,
                    Math.round(confiance * 100) + " %"));
            txtConfiance.setVisibility(View.VISIBLE);
        } else {
            txtConfiance.setVisibility(View.GONE);
        }

        txtConseil.setText(conseil);
        txtDisclaimer.setText(r.optString("disclaimer", ""));

        txtErreur.setVisibility(View.GONE);
        carteResultat.setVisibility(View.VISIBLE);

        // Mise à jour du compteur du visiteur (le résultat reste affiché)
        if (r.has("visitor_remaining")) {
            afficherRestantes(r.optInt("visitor_remaining", 0), -1);
        }
    }

    private String libelleRisque(String risque) {
        switch (risque) {
            case "Low":
                return getString(R.string.risque_faible);
            case "Medium":
                return getString(R.string.risque_moyen);
            case "High":
                return getString(R.string.risque_eleve);
            default:
                return risque;
        }
    }

    private void definirEnCours(boolean enCours) {
        progressAnalyse.setVisibility(enCours ? View.VISIBLE : View.GONE);
        btnAnalyser.setEnabled(!enCours && !visiteurBloque);
        if (enCours) {
            txtErreur.setVisibility(View.GONE);
            carteResultat.setVisibility(View.GONE);
        }
    }

    private void afficherErreur(String message) {
        carteResultat.setVisibility(View.GONE);
        txtErreur.setText(message);
        txtErreur.setVisibility(View.VISIBLE);
    }

    /** Retour à la connexion en vidant la pile d'écrans (plus de retour vers l'ancien accueil). */
    private void ouvrirConnexion() {
        Intent intent = new Intent(this, LoginActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }
}