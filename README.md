# Baromètre27

### Observatoire probabiliste indépendant de l'élection présidentielle française de 2027

[![Website](https://img.shields.io/badge/Site-barometre27.fr-blue)](https://barometre27.fr)
![Python](https://img.shields.io/badge/Python-3-blue)
![Status](https://img.shields.io/badge/Status-Experimental-orange)
![Open Source](https://img.shields.io/badge/Open-Source-green)

**Site officiel : https://barometre27.fr**

## Présentation

Baromètre27 est un projet indépendant de modélisation
statistique, d'analyse et de simulation électorale consacré
à l'élection présidentielle française de 2027.

Son objectif est de rendre accessibles, compréhensibles
et reproductibles les méthodes statistiques utilisées
pour analyser les dynamiques électorales.

Le projet repose sur la transparence du code source,
des hypothèses, des données et des limites méthodologiques.

## Fonctionnalités

- Agrégation des sondages électoraux.
- Analyse des tendances et des dynamiques temporelles.
- Modélisation probabiliste bayésienne.
- Modèle statistique espace-état.
- Projections par simulations de Monte-Carlo.
- Estimation des probabilités de qualification.
- Simulation des configurations de second tour.
- Scénarios alternatifs de candidatures.
- Visualisations et jeux électoraux interactifs.
- Validation rétrospective sur les élections de 2017 et 2022.
- Collecte et actualisation des données.

## Architecture

| Fichier | Fonction |
|---|---|
| modele.py | Moteur de modélisation statistique |
| collecte.py | Collecte et intégration des sondages |
| update.py | Calcul et génération des résultats |
| backtest.py | Validation historique |
| tests_validation.py | Tests sur données simulées et hors échantillon |
| config.json | Paramètres et hypothèses du modèle |
| data/ | Données électorales |
| site/ | Interface web interactive |

## Installation

Python 3 est nécessaire.

    git clone https://github.com/emmanuelleDarles/barometre27.git
    cd barometre27
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Génération des résultats

    python update.py

Les résultats sont générés dans :

    site/data/resultats.json
    site/data/resultats.js

## Exécution locale du site

    python -m http.server 8000 --directory site

Ouvrir ensuite http://localhost:8000.

## Collecte des sondages

    python collecte.py wikipedia

Par défaut, les données importées doivent être relues
et validées avant leur intégration au corpus principal.

Le mode automatique est également disponible :

    python collecte.py wikipedia --auto

Les contrôles automatiques ne remplacent pas la vérification
des notices originales des instituts de sondage.

## Validation scientifique

    python backtest.py
    python tests_validation.py

Le projet comprend des procédures de validation historique,
des tests sur données simulées et des tests hors échantillon.

Ces procédures permettent d'évaluer le comportement du
modèle, mais ne constituent pas une garantie de précision
pour une élection future.

## Transparence méthodologique

Les paramètres et hypothèses du modèle sont accessibles
dans config.json.

Les poids des scénarios constituent des hypothèses
de modélisation et non des probabilités observées.

Les projections sont conditionnelles aux données
disponibles et aux hypothèses retenues.

## Limites

- Le calibrage historique repose actuellement sur les
  élections présidentielles de 2017 et 2022.
- Certaines tailles d'échantillon sont estimées et
  identifiées par la colonne sample_assumed.
- La configuration actuelle suppose la candidature
  de Marine Le Pen.
- Certains duels de second tour insuffisamment documentés
  reposent sur des hypothèses simplificatrices.
- Les changements de candidatures et les événements
  politiques futurs peuvent modifier les résultats.
- Les données importées automatiquement peuvent comporter
  des erreurs nécessitant une validation humaine.

## Indépendance

Baromètre27 a vocation à fournir des outils d'analyse
statistique transparents et accessibles.

Les résultats du modèle ne constituent ni des consignes
de vote, ni des certitudes quant au résultat de l'élection.

## Cadre réglementaire

Le projet doit être utilisé dans le respect de la
réglementation applicable aux sondages électoraux.

Les périodes de suspension de publication sont
configurables dans config.json.

Les utilisateurs sont responsables du respect des
obligations légales applicables à leurs propres publications.

## Données et droits

Les données électorales proviennent de sources tierces.
La licence du code source ne confère pas automatiquement
de droits de redistribution sur ces données.

## Contributions

Les contributions scientifiques et techniques,
les propositions d'amélioration méthodologique et
les signalements d'erreurs sont les bienvenus.

---

# English

## About Baromètre27

Baromètre27 is an independent, open-source probabilistic
electoral modelling project dedicated to the 2027 French
presidential election.

It combines polling aggregation, Bayesian state-space
modelling, Monte Carlo simulations, historical backtesting
and interactive electoral scenarios.

Its purpose is to promote methodological transparency,
reproducibility and public understanding of electoral
statistics.

The model is experimental. Its projections are conditional
on available data and modelling assumptions and should
not be interpreted as guaranteed election outcomes.

Official website: https://barometre27.fr

