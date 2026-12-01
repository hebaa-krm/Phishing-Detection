package com.projet.phishingdetector.activities;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

import com.projet.phishingdetector.R;
import com.projet.phishingdetector.utils.SessionManager;
import com.projet.phishingdetector.utils.UiUtils;

/**
 * Écran d'accueil, adapté au rôle :
 *  - visiteur : analyse d'URL, QR code, conseils et vidéos
 *               (historique et chatbot verrouillés)
 *  - utilisateur : tout, sauf la gestion des utilisateurs
 *  - admin : tout, y compris la gestion des utilisateurs
 * Le serveur vérifie toujours les droits lui-même : ces cartes ne servent
 * qu'à adapter l'interface.
 */
public class MainActivity extends AppCompatActivity {

    private SessionManager session;
    private TextView txtRole;
    private View btnAnalyseUrl;
    private View btnScanQr;
    private View btnHistorique;
    private View btnConseils;
    private View btnChatbot;
    private View btnVideos;
    private View btnGestionUtilisateurs;
    private Button btnSession;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        session = new SessionManager(this);

        // Pas de session : retour à l'écran de connexion
        if (!session.aUneSession()) {
            ouvrirConnexion();
            return;
        }

        UiUtils.barresEnteteDegrade(this);
        setContentView(R.layout.activity_main);
        UiUtils.gererBarres(findViewById(R.id.main), findViewById(R.id.header));
        UiUtils.demarrerDegradeAnime(findViewById(R.id.header));

        initialiserVues();
        appliquerRole();
        configurerBoutons();
    }

    private void initialiserVues() {
        txtRole = findViewById(R.id.txtRole);
        btnAnalyseUrl = findViewById(R.id.btnAnalyseUrl);
        btnScanQr = findViewById(R.id.btnScanQr);
        btnHistorique = findViewById(R.id.btnHistorique);
        btnConseils = findViewById(R.id.btnConseils);
        btnChatbot = findViewById(R.id.btnChatbot);
        btnVideos = findViewById(R.id.btnVideos);
        btnGestionUtilisateurs = findViewById(R.id.btnGestionUtilisateurs);
        btnSession = findViewById(R.id.btnSession);
    }

    /** Adapte l'affichage au rôle : texte du mode, cartes grisées ou cachées. */
    private void appliquerRole() {
        boolean connecte = session.estConnecte();

        if (connecte) {
            String libelleRole = session.estAdmin() ? getString(R.string.role_admin)
                    : getString(R.string.role_utilisateur);
            txtRole.setText(getString(R.string.mode_connecte, session.getNom(), libelleRole));
            btnSession.setText(R.string.btn_deconnexion);
        } else {
            txtRole.setText(R.string.mode_visiteur);
            btnSession.setText(R.string.btn_se_connecter);
        }

        // Verrouillés pour un visiteur : historique et chatbot seulement
        float opacite = connecte ? 1f : 0.5f;
        btnHistorique.setAlpha(opacite);
        btnChatbot.setAlpha(opacite);

        // Gestion des utilisateurs : visible seulement pour l'admin
        btnGestionUtilisateurs.setVisibility(session.estAdmin() ? View.VISIBLE : View.GONE);
    }

    private void configurerBoutons() {
        // Disponibles pour tous (le visiteur est limité à 2 analyses par le serveur)
        btnAnalyseUrl.setOnClickListener(vue ->
                startActivity(new Intent(this, AnalyseUrlActivity.class)));
        btnScanQr.setOnClickListener(vue -> afficherBientot());
        btnConseils.setOnClickListener(vue -> afficherBientot());
        btnVideos.setOnClickListener(vue -> afficherBientot());

        // Réservés aux comptes
        btnHistorique.setOnClickListener(vue -> ouvrirSiConnecte());
        btnChatbot.setOnClickListener(vue -> ouvrirSiConnecte());

        // Réservé à l'admin
        btnGestionUtilisateurs.setOnClickListener(vue -> {
            if (session.estAdmin()) {
                startActivity(new Intent(this, GestionUtilisateursActivity.class));
            }
        });

        // Déconnexion, ou retour à la connexion pour un visiteur
        btnSession.setOnClickListener(vue -> {
            session.fermerSession();
            ouvrirConnexion();
        });
    }

    /** Un visiteur reçoit un message, un compte passe (écran à venir). */
    private void ouvrirSiConnecte() {
        if (session.estConnecte()) {
            afficherBientot();
        } else {
            Toast.makeText(this, R.string.reserve_aux_comptes, Toast.LENGTH_LONG).show();
        }
    }

    private void afficherBientot() {
        Toast.makeText(this, R.string.bientot_disponible, Toast.LENGTH_SHORT).show();
    }

    private void ouvrirConnexion() {
        Intent intent = new Intent(this, LoginActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }
}