package com.projet.phishingdetector.activities;

import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.animation.OvershootInterpolator;

import androidx.appcompat.app.AppCompatActivity;

import com.projet.phishingdetector.R;
import com.projet.phishingdetector.utils.UiUtils;

/**
 * Écran de démarrage : fond dégradé animé, logo et nom pendant 4 secondes,
 * puis écran de connexion. Si une session existe déjà, LoginActivity ouvre
 * directement l'accueil.
 */
public class SplashActivity extends AppCompatActivity {

    private static final long DUREE_MS = 4000;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable passerALaSuite = () -> {
        startActivity(new Intent(this, LoginActivity.class));
        finish();
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        UiUtils.barresSurDegrade(this);
        setContentView(R.layout.activity_splash);
        UiUtils.demarrerDegradeAnime(findViewById(R.id.splashRoot));

        // Le contenu apparaît en fondu, le médaillon grossit avec un petit rebond
        View contenu = findViewById(R.id.splashContenu);
        View badge = findViewById(R.id.splashBadge);
        badge.setScaleX(0.7f);
        badge.setScaleY(0.7f);
        contenu.animate().alpha(1f).setDuration(900).start();
        badge.animate().scaleX(1f).scaleY(1f).setDuration(1100)
                .setInterpolator(new OvershootInterpolator()).start();
    }

    /** Le compte à rebours démarre quand l'écran est visible... */
    @Override
    protected void onStart() {
        super.onStart();
        handler.postDelayed(passerALaSuite, DUREE_MS);
    }

    /** ...et s'arrête si l'utilisateur quitte l'application pendant l'attente. */
    @Override
    protected void onStop() {
        super.onStop();
        handler.removeCallbacks(passerALaSuite);
    }
}