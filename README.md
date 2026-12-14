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

<!-- BEGIN THEMATIC OBSERVATORY -->

---

<a id="observatoire-thematique"></a>

# Observatoire des préoccupations des Français

[Consulter l’observatoire](https://barometre27.fr/themes.html) · [English documentation](#thematic-observatory) · [CSV](https://barometre27.fr/data/themes.csv) · [JSON](https://barometre27.fr/data/themes.json)

## Présentation et objectifs

Baromètre27 complète son volet électoral par un observatoire indépendant des préoccupations des Français. Il documente les priorités personnelles, nationales et d’action publique à partir des enquêtes publiées, en préservant la formulation des questions, les populations interrogées et les références originales. Il vise la transparence, la traçabilité et la réutilisation scientifique, sans recommandation de vote.

### Thématiques étudiées

| Domaine | Exemples |
|---|---|
| Pouvoir d’achat | Inflation, prix, coût de la vie |
| Économie | Emploi, chômage, croissance |
| Sécurité | Criminalité, délinquance |
| Immigration | Immigration, intégration, asile |
| Santé | Hôpital, accès aux soins |
| Protection sociale | Retraites, prestations |
| Finances publiques | Dette, fiscalité, dépenses |
| Éducation | École, enseignement supérieur |
| Environnement | Climat, énergie |
| Logement | Coût et accès au logement |
| Société | Inégalités, cohésion sociale |
| Institutions | Démocratie, libertés publiques |
| International | Europe, défense, conflits |

Cette nomenclature est évolutive : la disponibilité effective dépend des questionnaires collectés.

## Fonctionnalités

- Résultats par enquête, période et thématique.
- Graphiques temporels interactifs par série documentaire.
- Formulations originales, effectifs, populations et modalités de réponse lorsque disponibles.
- Liens vers les sources et bibliothèque documentaire.
- Exports CSV et JSON, actualisation automatisée, interface responsive et PWA.

## Sources et architecture

Le périmètre de recherche documentaire comprend Ipsos, Elabe, IFOP, OpinionWay, Harris Interactive, Odoxa, CSA, Verian et CEVIPOF. Cette liste désigne des cibles de collecte, non une garantie de couverture ou d’extraction exhaustive. Baromètre27 n’est affilié à aucun de ces organismes.

```mermaid
flowchart TD
    A[Publications accessibles] --> B[Découverte et file SQLite]
    B --> C[Priorisation et téléchargement]
    C --> D[Archivage et extraction PDF]
    D --> E[Reconnaissance des questionnaires]
    E --> F{Contrôles de cohérence}
    F -->|Résultat reconnu| G[Observations publiables]
    F -->|Non reconnu| H[À vérifier]
    G --> I[CSV et JSON]
    I --> J[Interface web]
    K[Timer systemd] --> B
```

| Composant | Rôle |
|---|---|
| `collecte_themes_v2.py` | Découverte, archivage, orchestration et publication |
| `auto.py` | Reconnaissance et extraction des questionnaires pris en charge |
| `data/thematiques/collecte.sqlite3` | Suivi documentaire et file persistante |
| `data/thematiques/rapports/` | Archives PDF et texte locales |
| `data/thematiques/automatiques.csv` | Observations extraites automatiquement |
| `data/thematiques/extraction_audit.json` | Statut de reconnaissance des documents |
| `site/themes.html`, `themes.js`, `themes.css` | Interface de consultation |
| `site/data/themes.csv`, `themes.json` | Données publiées |

La collecte et la publication sont distinctes. Un PDF archivé ou un pourcentage détecté ne constitue pas à lui seul une observation validée. Le moteur actuel reconnaît notamment un questionnaire récurrent Ipsos–La Tribune Dimanche : il vérifie les métadonnées, les douze modalités attendues, les bornes des pourcentages et la cohérence de leur somme. Les documents non reconnus restent à vérifier. Les contrôles automatiques ne remplacent pas une vérification scientifique indépendante.

## Méthodologie scientifique

### Définition d’une observation

Pour une enquête $s$, une période $t$ et un thème $k$, une proportion pondérée peut s’écrire :

$$
\widehat p_{s,t,k}=100\frac{\sum_{i=1}^{n}w_i I_i(k)}{\sum_{i=1}^{n}w_i}.
$$

$n$ est l’effectif, $w_i$ le poids du répondant et $I_i(k)$ l’indicatrice de sélection du thème. Baromètre27 restitue les pourcentages publiés, sans reconstruire les redressements en l’absence de microdonnées.

### Comparabilité et réponses multiples

Les préoccupations personnelles, nationales, priorités d’action, soutien à une mesure, satisfaction et priorités électorales constituent des objets distincts. La proximité thématique ne suffit pas à justifier une agrégation. Il faut notamment examiner le libellé, la population, les modalités, le nombre de choix et le mode de collecte.

Pour un maximum de $m$ réponses sur une même base :

$$
0\leq\sum_k\widehat p_{s,t,k}\leq100m.
$$

De faibles écarts peuvent résulter des arrondis. Les réponses multiples ne sont pas normalisées artificiellement à 100 %.

### Incertitude statistique

Pour une proportion $q$ entre 0 et 1, sous l’hypothèse simplificatrice d’un échantillon aléatoire simple :

$$
SE(\widehat q)=\sqrt{\frac{\widehat q(1-\widehat q)}{n}},\qquad IC_{95}\approx\widehat q\pm1.96SE(\widehat q).
$$

À 50 % et pour 1 000 répondants, cela correspond à environ ±3,1 points. Cette approximation est pédagogique : les quotas, pondérations et effets de plan peuvent modifier l’incertitude réelle. Aucun intervalle artificiel n’est ajouté aux graphiques sans justification.

### Évolution temporelle

$$
\Delta p_k=\widehat p_{s,t_2,k}-\widehat p_{s,t_1,k}.
$$

La variation est exprimée en points de pourcentage. Les courbes relient les observations d’une série ; elles ne prédisent pas les valeurs manquantes. Aucune moyenne entre questionnaires incompatibles n’est calculée. Les données thématiques ne sont pas automatiquement injectées dans le modèle électoral.

## Données ouvertes

[CSV](https://barometre27.fr/data/themes.csv) · [JSON](https://barometre27.fr/data/themes.json)

| Champ | Description |
|---|---|
| `serie` | Identifiant de série |
| `vague` | Période de l’enquête |
| `institut` | Organisme producteur |
| `type` | Nature du questionnaire |
| `question` | Formulation de la question |
| `choix` | Nombre de réponses autorisées |
| `population` | Population interrogée |
| `n` | Effectif |
| `theme` | Thème harmonisé |
| `valeur` | Pourcentage publié |
| `source` | Référence originale |
| `rapport`, `page`, `libelle` | Rapport, page et modalité originale, si disponibles |
| `terrain_debut`, `terrain_fin` | Dates de terrain, si disponibles |

Les métadonnées manquantes ne doivent pas être interprétées comme des valeurs nulles au sens statistique. Les PDF et la base documentaire restent sur le serveur et ne sont pas redistribués dans GitHub. La licence du logiciel ne se substitue pas aux droits des producteurs de données.

## Exploitation et supervision

La production utilise `b27-themes.service` et `b27-themes.timer` pour la collecte quotidienne. Sur une installation configurée :

```bash
systemctl status b27-themes.service
systemctl list-timers --all | grep b27-themes
journalctl -u b27-themes.service -f
```

## État du développement et limites

| Composant | État |
|---|---|
| Découverte, SQLite, archivage | Opérationnel |
| Collecte quotidienne | Configurée en production |
| Extraction de questionnaires Ipsos reconnus | Testée |
| Publication CSV/JSON | Opérationnelle |
| Graphiques temporels, interface responsive | Implémentés |
| Extraction complète des neuf organismes | En développement |
| Couverture historique exhaustive | Non garantie |
| OCR de secours | À compléter |
| Agrégation multi-instituts | À développer et valider |

La disponibilité des archives, les changements de questionnaires, les différences de populations, les effets de contexte, les métadonnées manquantes et les limites de l’extraction automatique doivent être pris en compte. Une préoccupation déclarée n’est ni une intention de vote ni une prévision électorale.

---

<a id="thematic-observatory"></a>

# French Public Concerns Observatory

[Live observatory](https://barometre27.fr/themes.html) · [Documentation française](#observatoire-thematique) · [CSV](https://barometre27.fr/data/themes.csv) · [JSON](https://barometre27.fr/data/themes.json)

## Overview and objectives

Baromètre27 complements its electoral monitoring with an independent observatory of French public concerns. It documents personal concerns, national priorities and public policy expectations using published surveys, preserving question wording, survey populations and original references. Its purpose is transparency, traceability and scientific reuse, without voting recommendations.

### Thematic coverage

| Domain | Examples |
|---|---|
| Purchasing power | Inflation, prices, cost of living |
| Economy | Employment, unemployment, growth |
| Security | Crime, public safety |
| Immigration | Immigration, integration, asylum |
| Healthcare | Hospitals, access to care |
| Social protection | Pensions, welfare benefits |
| Public finances | Debt, taxation, expenditure |
| Education | Schools, higher education |
| Environment | Climate, energy |
| Housing | Housing affordability and access |
| Society | Inequality, social cohesion |
| Institutions | Democracy, civil liberties |
| International affairs | Europe, defence, conflicts |

The taxonomy evolves according to available questionnaires.

## Features

- Survey-level results, period and thematic exploration.
- Interactive historical charts by survey series.
- Original wording, sample sizes, populations and response formats where available.
- Original source links and documentary library.
- CSV and JSON exports, automated updates, responsive and PWA-compatible interface.

## Sources and architecture

Document discovery targets Ipsos, Elabe, IFOP, OpinionWay, Harris Interactive, Odoxa, CSA, Verian and CEVIPOF. Inclusion does not guarantee comprehensive coverage or extraction support. Baromètre27 is independent of these organisations.

```mermaid
flowchart TD
    A[Accessible publications] --> B[Discovery and SQLite frontier]
    B --> C[Prioritisation and download]
    C --> D[Archiving and PDF extraction]
    D --> E[Questionnaire recognition]
    E --> F{Consistency checks}
    F -->|Recognised| G[Publishable observations]
    F -->|Unrecognised| H[Pending verification]
    G --> I[CSV and JSON]
    I --> J[Web interface]
    K[Systemd timer] --> B
```

| Component | Purpose |
|---|---|
| `collecte_themes_v2.py` | Discovery, archiving, orchestration and publication |
| `auto.py` | Supported questionnaire recognition and extraction |
| `data/thematiques/collecte.sqlite3` | Documentary tracking and persistent frontier |
| `data/thematiques/rapports/` | Local PDF and text archives |
| `data/thematiques/automatiques.csv` | Automatically extracted observations |
| `data/thematiques/extraction_audit.json` | Document recognition status |
| `site/themes.html`, `themes.js`, `themes.css` | Web interface |
| `site/data/themes.csv`, `themes.json` | Published datasets |

Document collection and publication are separate stages. An archived PDF or detected percentage is not necessarily a validated observation. The current engine recognises a recurring Ipsos–La Tribune Dimanche questionnaire, checking metadata, twelve expected response categories, percentage bounds and sum consistency. Unrecognised documents remain pending verification. Automated checks do not replace independent scientific verification.

## Scientific methodology

### Observation definition

For survey $s$, period $t$ and theme $k$, a weighted proportion can be written as:

$$
\widehat p_{s,t,k}=100\frac{\sum_{i=1}^{n}w_i I_i(k)}{\sum_{i=1}^{n}w_i}.
$$

$n$ denotes sample size, $w_i$ respondent weight and $I_i(k)$ the indicator of theme selection. Baromètre27 reproduces published percentages rather than reconstructing survey weights without microdata.

### Comparability and multiple responses

Personal concerns, national concerns, policy priorities, policy support, satisfaction and electoral priorities are distinct statistical objects. Thematic similarity alone does not justify pooling. Question wording, population, response categories, number of choices and survey mode must be considered.

For up to $m$ responses on a common respondent base:

$$
0\leq\sum_k\widehat p_{s,t,k}\leq100m.
$$

Small rounding differences may occur. Multiple-response results are not artificially normalised to 100%.

### Statistical uncertainty

For a proportion $q$ between zero and one under a simplified simple random sampling assumption:

$$
SE(\widehat q)=\sqrt{\frac{\widehat q(1-\widehat q)}{n}},\qquad CI_{95}\approx\widehat q\pm1.96SE(\widehat q).
$$

At 50% with 1,000 respondents, this is approximately ±3.1 percentage points. This approximation is educational: quota sampling, weighting and design effects may alter actual uncertainty. Unsupported confidence intervals are not added to charts.

### Temporal analysis

$$
\Delta p_k=\widehat p_{s,t_2,k}-\widehat p_{s,t_1,k}.
$$

Changes are expressed in percentage points. Lines connect observations within a series; they do not forecast missing values. Incompatible questionnaires are not pooled. Thematic observations are not automatically incorporated into the electoral model.

## Open data

[CSV](https://barometre27.fr/data/themes.csv) · [JSON](https://barometre27.fr/data/themes.json)

| Field | Description |
|---|---|
| `serie` | Survey series identifier |
| `vague` | Survey period |
| `institut` | Polling organisation |
| `type` | Questionnaire type |
| `question` | Original question wording |
| `choix` | Number of permitted responses |
| `population` | Survey population |
| `n` | Sample size |
| `theme` | Harmonised theme |
| `valeur` | Published percentage |
| `source` | Original reference |
| `rapport`, `page`, `libelle` | Report, page and original response label, where available |
| `terrain_debut`, `terrain_fin` | Fieldwork dates, where available |

Missing metadata must not be interpreted as statistical zeroes. Original PDFs and the documentary database remain on the production server and are not redistributed through GitHub. The software licence does not supersede third-party data rights.

## Automated operation and monitoring

Production uses `b27-themes.service` and `b27-themes.timer` for daily collection. On a configured installation:

```bash
systemctl status b27-themes.service
systemctl list-timers --all | grep b27-themes
journalctl -u b27-themes.service -f
```

## Development status and limitations

| Component | Status |
|---|---|
| Discovery, SQLite, archiving | Operational |
| Daily collection | Configured in production |
| Recognised Ipsos questionnaire extraction | Tested |
| CSV/JSON publication | Operational |
| Historical charts, responsive interface | Implemented |
| Complete extraction across nine organisations | In development |
| Exhaustive historical coverage | Not guaranteed |
| OCR fallback | To be completed |
| Multi-institute aggregation | To be developed and validated |

Archive availability, changing questionnaires, population differences, contextual effects, missing metadata and automated extraction limitations must be considered. A reported concern is neither a voting intention nor an electoral forecast.

<!-- END THEMATIC OBSERVATORY -->
