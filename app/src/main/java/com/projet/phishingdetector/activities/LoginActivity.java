package com.projet.phishingdetector.activities;

import android.content.Intent;
import android.os.Bundle;
import android.text.method.HideReturnsTransformationMethod;
import android.text.method.PasswordTransformationMethod;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import com.projet.phishingdetector.R;
import com.projet.phishingdetector.network.ApiClient;
import com.projet.phishingdetector.utils.SessionManager;
import com.projet.phishingdetector.utils.UiUtils;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * Écran de connexion, affiché après le logo à chaque lancement.
 * Il propose de se connecter ou de continuer en visiteur.
 */
public class LoginActivity extends AppCompatActivity {

    /**
     * false : la page de connexion s'affiche TOUJOURS après le logo
     *         (comportement d'une application bancaire).
     * true  : un compte déjà connecté ouvre directement l'accueil.
     * Le mode visiteur, lui, ne saute jamais cette page.
     */
    private static final boolean OUVRIR_ACCUEIL_SI_CONNECTE = false;

    private SessionManager session;
    private EditText edtEmail;
    private EditText edtMotDePasse;
    private ImageView imgVoirMdp;
    private TextView txtErreur;
    private ProgressBar progressConnexion;
    private Button btnConnexion;
    private Button btnVisiteur;
    private boolean motDePasseVisible = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        session = new SessionManager(this);

        // Seul un compte connecté peut sauter cette page, et seulement si on le souhaite
        if (OUVRIR_ACCUEIL_SI_CONNECTE && session.estConnecte()) {
            ouvrirAccueil();
            return;
        }

        UiUtils.barresSurDegrade(this);
        setContentView(R.layout.activity_login);
        View racine = findViewById(R.id.loginRoot);
        UiUtils.gererBarres(racine, null);
        UiUtils.demarrerDegradeAnime(racine);

        initialiserVues();
        configurerBoutons();
    }

    private void initialiserVues() {
        edtEmail = findViewById(R.id.edtEmail);
        edtMotDePasse = findViewById(R.id.edtMotDePasse);
        imgVoirMdp = findViewById(R.id.imgVoirMdp);
        txtErreur = findViewById(R.id.txtErreur);
        progressConnexion = findViewById(R.id.progressConnexion);
        btnConnexion = findViewById(R.id.btnConnexion);
        btnVisiteur = findViewById(R.id.btnVisiteur);
    }

    private void configurerBoutons() {
        btnConnexion.setOnClickListener(vue -> tenterConnexion());
        btnVisiteur.setOnClickListener(vue -> {
            session.ouvrirModeVisiteur();
            ouvrirAccueil();
        });
        imgVoirMdp.setOnClickListener(vue -> basculerMotDePasse());
    }

    /** Affiche ou masque le mot de passe saisi. */
    private void basculerMotDePasse() {
        motDePasseVisible = !motDePasseVisible;
        edtMotDePasse.setTransformationMethod(motDePasseVisible
                ? HideReturnsTransformationMethod.getInstance()
                : PasswordTransformationMethod.getInstance());
        edtMotDePasse.setSelection(edtMotDePasse.getText().length());
    }

    /** Vérifie les champs, puis envoie l'email et le mot de passe au serveur. */
    private void tenterConnexion() {
        String email = edtEmail.getText().toString().trim();
        String motDePasse = edtMotDePasse.getText().toString();

        if (email.isEmpty() || motDePasse.isEmpty()) {
            afficherErreur(getString(R.string.erreur_champs_vides));
            return;
        }

        JSONObject corps = new JSONObject();
        try {
            corps.put("email", email);
            corps.put("password", motDePasse);
        } catch (JSONException e) {
            afficherErreur(getString(R.string.erreur_reponse));
            return;
        }

        definirEnCours(true);
        ApiClient.appeler("POST", "/auth/login", corps, null, null, reponse -> {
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
        if (!reponse.reussie()) {
            // Le serveur envoie déjà un message clair (identifiants incorrects, trop de tentatives...)
            afficherErreur(reponse.message(getString(R.string.erreur_reponse)));
            return;
        }
        try {
            JSONObject utilisateur = reponse.corps.getJSONObject("user");
            session.ouvrirSession(
                    reponse.corps.getString("token"),
                    utilisateur.getString("role"),
                    utilisateur.getString("name"),
                    utilisateur.getString("email"));
            ouvrirAccueil();
        } catch (JSONException | NullPointerException e) {
            afficherErreur(getString(R.string.erreur_reponse));
        }
    }

    private void definirEnCours(boolean enCours) {
        progressConnexion.setVisibility(enCours ? View.VISIBLE : View.GONE);
        btnConnexion.setEnabled(!enCours);
        btnVisiteur.setEnabled(!enCours);
        if (enCours) {
            txtErreur.setVisibility(View.GONE);
        }
    }

    private void afficherErreur(String message) {
        txtErreur.setText(message);
        txtErreur.setVisibility(View.VISIBLE);
    }

    private void ouvrirAccueil() {
        startActivity(new Intent(this, MainActivity.class));
        finish();   // on ne revient pas à l'écran de connexion avec le bouton retour
    }
}