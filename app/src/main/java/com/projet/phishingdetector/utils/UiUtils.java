package com.projet.phishingdetector.utils;

import android.graphics.Color;
import android.graphics.drawable.AnimationDrawable;
import android.graphics.drawable.Drawable;
import android.view.View;

import androidx.activity.ComponentActivity;
import androidx.activity.EdgeToEdge;
import androidx.activity.SystemBarStyle;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

/**
 * Outils d'affichage partagés par les écrans.
 */
public class UiUtils {

    private UiUtils() {
    }

    /** Écran entièrement sur fond dégradé : icônes des barres en blanc (haut et bas). */
    public static void barresSurDegrade(ComponentActivity activite) {
        EdgeToEdge.enable(activite,
                SystemBarStyle.dark(Color.TRANSPARENT),
                SystemBarStyle.dark(Color.TRANSPARENT));
    }

    /** Écran avec un en-tête dégradé puis un corps clair : icônes blanches en haut, sombres en bas. */
    public static void barresEnteteDegrade(ComponentActivity activite) {
        EdgeToEdge.enable(activite,
                SystemBarStyle.dark(Color.TRANSPARENT),
                SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT));
    }

    /**
     * Laisse de la place aux barres du système.
     * Si "entete" est fourni, c'est lui qui descend sous la barre d'état
     * (le dégradé passe ainsi derrière la barre). Sinon, c'est toute la racine.
     */
    public static void gererBarres(View racine, View entete) {
        final int paddingHautEntete = entete != null ? entete.getPaddingTop() : 0;
        ViewCompat.setOnApplyWindowInsetsListener(racine, (vue, insets) -> {
            Insets barres = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            if (entete != null) {
                entete.setPadding(entete.getPaddingLeft(), paddingHautEntete + barres.top,
                        entete.getPaddingRight(), entete.getPaddingBottom());
                vue.setPadding(barres.left, 0, barres.right, barres.bottom);
            } else {
                vue.setPadding(barres.left, barres.top, barres.right, barres.bottom);
            }
            return insets;
        });
    }

    /** Lance l'animation du dégradé si le fond de la vue est une animation-list. */
    public static void demarrerDegradeAnime(View vue) {
        vue.post(() -> {
            Drawable fond = vue.getBackground();
            if (fond instanceof AnimationDrawable) {
                AnimationDrawable animation = (AnimationDrawable) fond;
                animation.setEnterFadeDuration(2500);
                animation.setExitFadeDuration(4500);
                animation.start();
            }
        });
    }
}