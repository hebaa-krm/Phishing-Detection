package com.projet.phishingdetector.activities;

import android.content.Intent;
import android.os.Bundle;
import android.util.Patterns;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.projet.phishingdetector.R;
import com.projet.phishingdetector.network.ApiClient;
import com.projet.phishingdetector.utils.SessionManager;
import com.projet.phishingdetector.utils.UiUtils;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Gestion des utilisateurs (réservée à l'administrateur).
 * - Crée un compte : prénom, nom, email et mot de passe définis par l'admin.
 * - Liste les comptes existants.
 * - Supprime un compte utilisateur.
 * Le serveur vérifie lui-même que l'appelant est admin : cet écran n'est
 * qu'une interface.
 */
public class GestionUtilisateursActivity extends AppCompatActivity {

    private SessionManager session;
    private EditText edtPrenom;
    private EditText edtNom;
    private EditText edtEmail;
    private EditText edtMdp;
    private Button btnCreer;
    private ProgressBar progressCreation;
    private TextView txtMessage;
    private TextView txtListeEtat;
    private LinearLayout listeUtilisateurs;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        session = new SessionManager(this);

        if (!session.aUneSession()) {
            ouvrirConnexion();
            return;
        }
        if (!session.estAdmin()) {
            Toast.makeText(this, R.string.gestion_acces_refuse, Toast.LENGTH_LONG).show();
            finish();
            return;
        }

        UiUtils.barresEnteteDegrade(this);
        setContentView(R.layout.activity_gestion_utilisateurs);
        UiUtils.gererBarres(findViewById(R.id.gestionRoot), findViewById(R.id.header));
        UiUtils.demarrerDegradeAnime(findViewById(R.id.header));

        initialiserVues();
        btnCreer.setOnClickListener(vue -> creerCompte());
        chargerUtilisateurs();
    }

    private void initialiserVues() {
        edtPrenom = findViewById(R.id.edtPrenom);
        edtNom = findViewById(R.id.edtNom);
        edtEmail = findViewById(R.id.edtEmail);
        edtMdp = findViewById(R.id.edtMdp);
        btnCreer = findViewById(R.id.btnCreer);
        progressCreation = findViewById(R.id.progressCreation);
        txtMessage = findViewById(R.id.txtMessage);
        txtListeEtat = findViewById(R.id.txtListeEtat);
        listeUtilisateurs = findViewById(R.id.listeUtilisateurs);
    }

    // ---------- Création d'un compte ----------

    /** Vérifie la saisie, puis demande au serveur de créer le compte. */
    private void creerCompte() {
        String prenom = nettoyer(edtPrenom.getText().toString());
        String nom = nettoyer(edtNom.getText().toString());
        String email = edtEmail.getText().toString().trim();
        String motDePasse = edtMdp.getText().toString();

        if (prenom.isEmpty() || nom.isEmpty() || email.isEmpty() || motDePasse.isEmpty()) {
            afficherMessage(getString(R.string.gestion_champs_vides), false);
            return;
        }
        if (!Patterns.EMAIL_ADDRESS.matcher(email).matches()) {
            afficherMessage(getString(R.string.gestion_email_invalide), false);
            return;
        }
        if (!motDePasseValide(motDePasse)) {
            afficherMessage(getString(R.string.gestion_mdp_faible), false);
            return;
        }

        // Le serveur stocke un seul champ "nom" : on y met "Prénom Nom"
        final String nomComplet = prenom + " " + nom;
        JSONObject corps = new JSONObject();
        try {
            corps.put("name", nomComplet);
            corps.put("email", email);
            corps.put("password", motDePasse);
        } catch (JSONException e) {
            afficherMessage(getString(R.string.erreur_reponse), false);
            return;
        }

        definirEnCours(true);
        ApiClient.appeler("POST", "/admin/users", corps, session.getToken(), null, reponse -> {
            if (isFinishing() || isDestroyed()) {
                return;
            }
            definirEnCours(false);
            if (!sessionValide(reponse)) {
                return;
            }
            if (reponse.erreurReseau()) {
                afficherMessage(getString(R.string.erreur_reseau), false);
                return;
            }
            if (!reponse.reussie()) {
                // Message clair du serveur : email déjà utilisé, mot de passe refusé...
                afficherMessage(reponse.message(getString(R.string.erreur_reponse)), false);
                return;
            }
            afficherMessage(getString(R.string.gestion_compte_cree, nomComplet), true);
            edtPrenom.setText("");
            edtNom.setText("");
            edtEmail.setText("");
            edtMdp.setText("");
            chargerUtilisateurs();
        });
    }

    /** Mêmes règles que le serveur : 8 à 128 caractères, une lettre et un chiffre. */
    private boolean motDePasseValide(String mdp) {
        if (mdp.length() < 8 || mdp.length() > 128) {
            return false;
        }
        boolean lettre = false;
        boolean chiffre = false;
        for (int i = 0; i < mdp.length(); i++) {
            char c = mdp.charAt(i);
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')) {
                lettre = true;
            } else if (c >= '0' && c <= '9') {
                chiffre = true;
            }
        }
        return lettre && chiffre;
    }

    /** Supprime les espaces en trop. */
    private String nettoyer(String texte) {
        return texte.trim().replaceAll("\\s+", " ");
    }

    // ---------- Liste des comptes ----------

    private void chargerUtilisateurs() {
        txtListeEtat.setText(R.string.gestion_chargement);
        txtListeEtat.setVisibility(View.VISIBLE);

        ApiClient.appeler("GET", "/admin/users", null, session.getToken(), null, reponse -> {
            if (isFinishing() || isDestroyed()) {
                return;
            }
            if (!sessionValide(reponse)) {
                return;
            }
            if (reponse.erreurReseau()) {
                txtListeEtat.setText(R.string.erreur_reseau);
                return;
            }
            if (!reponse.reussie() || reponse.corps == null) {
                txtListeEtat.setText(reponse.message(getString(R.string.erreur_reponse)));
                return;
            }
            afficherListe(reponse.corps.optJSONArray("users"));
        });
    }

    /** Construit une ligne par compte à partir du modèle item_utilisateur.xml. */
    private void afficherListe(JSONArray utilisateurs) {
        listeUtilisateurs.removeAllViews();
        if (utilisateurs == null || utilisateurs.length() == 0) {
            txtListeEtat.setText(R.string.gestion_aucun_compte);
            txtListeEtat.setVisibility(View.VISIBLE);
            return;
        }
        txtListeEtat.setVisibility(View.GONE);

        LayoutInflater inflater = LayoutInflater.from(this);
        for (int i = 0; i < utilisateurs.length(); i++) {
            JSONObject u = utilisateurs.optJSONObject(i);
            if (u == null) {
                continue;
            }
            final int id = u.optInt("id");
            final String nom = u.optString("name", "");
            boolean admin = "admin".equals(u.optString("role"));

            View ligne = inflater.inflate(R.layout.item_utilisateur, listeUtilisateurs, false);
            ((TextView) ligne.findViewById(R.id.txtNom)).setText(nom);
            ((TextView) ligne.findViewById(R.id.txtEmail)).setText(u.optString("email", ""));
            ((TextView) ligne.findViewById(R.id.txtRole))
                    .setText(admin ? R.string.role_admin : R.string.role_utilisateur);

            Button btnSupprimer = ligne.findViewById(R.id.btnSupprimer);
            if (admin) {
                // Un compte administrateur ne se supprime pas depuis l'application
                btnSupprimer.setVisibility(View.GONE);
            } else {
                btnSupprimer.setOnClickListener(vue -> confirmerSuppression(id, nom));
            }
            listeUtilisateurs.addView(ligne);
        }
    }

    // ---------- Suppression ----------

    private void confirmerSuppression(int id, String nom) {
        new AlertDialog.Builder(this)
                .setTitle(R.string.gestion_confirmer_titre)
                .setMessage(getString(R.string.gestion_confirmer_message, nom))
                .setPositiveButton(R.string.btn_supprimer, (dialogue, bouton) -> supprimer(id))
                .setNegativeButton(R.string.btn_annuler, null)
                .show();
    }

    private void supprimer(int id) {
        ApiClient.appeler("DELETE", "/admin/users/" + id, null, session.getToken(), null, reponse -> {
            if (isFinishing() || isDestroyed()) {
                return;
            }
            if (!sessionValide(reponse)) {
                return;
            }
            if (reponse.erreurReseau()) {
                afficherMessage(getString(R.string.erreur_reseau), false);
                return;
            }
            if (!reponse.reussie()) {
                afficherMessage(reponse.message(getString(R.string.erreur_reponse)), false);
                return;
            }
            afficherMessage(getString(R.string.gestion_compte_supprime), true);
            chargerUtilisateurs();
        });
    }

    // ---------- Utilitaires ----------

    /**
     * Gère les refus d'accès. Retourne false si l'écran doit être quitté :
     *  - 401 : session expirée, retour à la connexion
     *  - 403 : le compte n'est plus administrateur
     */
    private boolean sessionValide(ApiClient.ReponseApi reponse) {
        if (reponse.codeHttp == 401) {
            session.fermerSession();
            Toast.makeText(this, R.string.session_expiree, Toast.LENGTH_LONG).show();
            ouvrirConnexion();
            return false;
        }
        if (reponse.codeHttp == 403) {
            Toast.makeText(this, R.string.gestion_acces_refuse, Toast.LENGTH_LONG).show();
            finish();
            return false;
        }
        return true;
    }

    private void definirEnCours(boolean enCours) {
        progressCreation.setVisibility(enCours ? View.VISIBLE : View.GONE);
        btnCreer.setEnabled(!enCours);
        if (enCours) {
            txtMessage.setVisibility(View.GONE);
        }
    }

    /** Message sous le formulaire : vert si succès, rouge si erreur. */
    private void afficherMessage(String message, boolean succes) {
        txtMessage.setText(message);
        txtMessage.setTextColor(ContextCompat.getColor(this,
                succes ? R.color.pd_ok : R.color.pd_danger));
        txtMessage.setVisibility(View.VISIBLE);
    }

    private void ouvrirConnexion() {
        Intent intent = new Intent(this, LoginActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }
}