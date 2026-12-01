# -*- coding: utf-8 -*-
"""
explore_data.py
1) Analyse des doublons
2) Analyse exploratoire : graphiques enregistrés dans reports/figures
"""

import os
import matplotlib
matplotlib.use("Agg")  # on enregistre les images sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Patch

from load_data import charger_dataset, CIBLE, DOSSIER_ML

DOSSIER_FIGURES = os.path.join(DOSSIER_ML, "reports", "figures")
COULEURS = {-1: "#d62728", 1: "#2ca02c"}   # rouge = phishing, vert = légitime


def analyser_doublons(df):
    """Compte les doublons et les doublons contradictoires."""
    print("=== ANALYSE DES DOUBLONS ===")
    colonnes_x = [c for c in df.columns if c != CIBLE]

    print("Lignes totales          :", len(df))
    print("Lignes dupliquées       :", df.duplicated().sum())
    uniques = df.drop_duplicates()
    print("Lignes uniques          :", len(uniques))
    print("Répartition (uniques)   :")
    print(uniques[CIBLE].value_counts())

    # Pour chaque combinaison des 30 variables : combien d'étiquettes différentes ?
    nb_etiquettes = df.groupby(colonnes_x)[CIBLE].nunique()
    print("Combinaisons distinctes de variables :", len(nb_etiquettes))
    print("Combinaisons avec des étiquettes contradictoires :",
          (nb_etiquettes > 1).sum())


def graphique_classes(df):
    """Graphique 1 : répartition des classes."""
    plt.figure(figsize=(6, 4))
    ax = sns.countplot(data=df, x=CIBLE, hue=CIBLE, palette=COULEURS, legend=False)
    for conteneur in ax.containers:
        ax.bar_label(conteneur)
    plt.title("Répartition des classes (-1 = phishing, 1 = légitime)")
    plt.xlabel("result")
    plt.ylabel("Nombre de sites")
    plt.tight_layout()
    plt.savefig(os.path.join(DOSSIER_FIGURES, "01_repartition_classes.png"), dpi=120)
    plt.close()


def graphique_distributions(df):
    """Graphique 2 : distribution de chaque variable selon la classe."""
    colonnes_x = [c for c in df.columns if c != CIBLE]
    fig, axes = plt.subplots(6, 5, figsize=(24, 22))
    for ax, colonne in zip(axes.flatten(), colonnes_x):
        sns.countplot(data=df, x=colonne, hue=CIBLE, palette=COULEURS, ax=ax)
        ax.set_title(colonne, fontsize=10)
        ax.set_xlabel("")
        ax.set_ylabel("")
        legende = ax.get_legend()
        if legende is not None:
            legende.remove()
    elements = [Patch(color=COULEURS[-1], label="Phishing (-1)"),
                Patch(color=COULEURS[1], label="Légitime (1)")]
    fig.legend(handles=elements, loc="upper right", fontsize=14)
    fig.suptitle("Distribution des 30 variables selon la classe", fontsize=18)
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    plt.savefig(os.path.join(DOSSIER_FIGURES, "02_distribution_variables.png"), dpi=100)
    plt.close()


def graphique_correlations(df):
    """Graphiques 3 et 4 : matrice de corrélation et corrélation avec la cible."""
    corr = df.corr()

    plt.figure(figsize=(16, 13))
    sns.heatmap(corr, cmap="coolwarm", center=0, square=True)
    plt.title("Matrice de corrélation")
    plt.tight_layout()
    plt.savefig(os.path.join(DOSSIER_FIGURES, "03_matrice_correlation.png"), dpi=100)
    plt.close()

    corr_cible = corr[CIBLE].drop(CIBLE).sort_values()
    plt.figure(figsize=(8, 10))
    corr_cible.plot(kind="barh", color="steelblue")
    plt.title("Corrélation de chaque variable avec 'result'")
    plt.xlabel("Corrélation")
    plt.tight_layout()
    plt.savefig(os.path.join(DOSSIER_FIGURES, "04_correlation_avec_cible.png"), dpi=120)
    plt.close()

    print("\n=== 10 VARIABLES LES PLUS CORRÉLÉES (valeur absolue) AVEC result ===")
    print(corr_cible.abs().sort_values(ascending=False).head(10).round(3))


if __name__ == "__main__":
    os.makedirs(DOSSIER_FIGURES, exist_ok=True)
    df = charger_dataset()
    analyser_doublons(df)
    graphique_classes(df)
    graphique_distributions(df)
    graphique_correlations(df)
    print("\nGraphiques enregistrés dans :", DOSSIER_FIGURES)