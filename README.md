# 📊 Finance Risk Analyst — Suivi & Analyse du Risque d'un Portefeuille Boursier

Plateforme d'analyse de portefeuille multi-actifs combinant **collecte/validation stricte en Rust**, **calculs financiers et de risque en Python**, et **visualisation décisionnelle sous Power BI**.

> **Objectif métier :** Aider un investisseur à suivre la performance réelle, la volatilité et le risque de baisse (*max drawdown*) d'un portefeuille d'actions/ETF sur une période donnée, afin d'évaluer si le rendement compense le risque pris.

---

## Aperçu du tableau de bord

<!-- Remplacez le lien ci-dessous par vos vraies captures d'écran placées dans le dossier dashboard/ -->
![Aperçu du tableau de bord Power BI](dashboard/preview_overview.png)

*Principales observations métier (à compléter avec vos chiffres réels) :*
* **Actif le plus performant :** `À compléter` (rendement cumulé : `XX,X %`).
* **Actif le plus volatil / risqué :** `À compléter` (volatilité annualisée : `XX,X %`, max drawdown : `-XX,X %`).
* **Comportement du portefeuille global :** `À compléter` (effet de diversification observé entre les actifs).

---

## Architecture du projet

```text
API Boursière (Alpha Vantage)
        │
        ▼
[1. Rust : rust_fetcher]       ── Collecte asynchrone, validation stricte des types
        │                         et déduplication par (symbol, date)
        ▼
  data/clean_prices.csv
        │
        ▼
[2. Python : analysis/]        ── Calculs des rendements, volatilité annualisée,
        │                         max drawdown & portefeuille pondéré
        ▼
  data/*.csv (synthèses & séries temporelles)
        │
        ▼
[3. Power BI : dashboard/]     ── Tableau de bord interactif (KPI, Base 100,
                                  Drawdown, Risque/Rendement)
```

### Structure du dépôt

```text
finance-risk-analyst/
├── rust_fetcher/              # Module Rust : ingestion API + règles de qualité
│   ├── Cargo.toml
│   └── src/main.rs
├── analysis/                  # Scripts Python : métriques financières et risque
│   └── portfolio_metrics.py
├── dashboard/                 # Rapport Power BI (.pbix) et captures d'écran
│   ├── portfolio_risk.pbix
│   └── preview_overview.png
├── data/                      # Exports CSV intermédiaires et finaux
├── sql/                       # Requêtes analytiques (optionnel / évolutions)
├── .env.example               # Modèle de configuration (sans clé API réelle)
└── README.md
```

---

## Indicateurs & conventions de calcul

| Indicateur | Formule / Convention | Rôle métier |
| :--- | :--- | :--- |
| **Rendement journalier** | $r_t = \frac{P_t}{P_{t-1}} - 1$ | Variation relative d'un jour de bourse à l'autre |
| **Rendement cumulé** | $\frac{P_{\text{fin}}}{P_{\text{début}}} - 1$ | Gain ou perte totale sur la période analysée |
| **Volatilité annualisée** | $\sigma_{\text{jour}} \times \sqrt{252}$ | Dispersion / risque (convention de 252 jours de bourse/an) |
| **Drawdown** | $\frac{P_t}{\max_{s \le t}(P_s)} - 1$ | Baisse relative depuis le plus haut historique atteint |
| **Max Drawdown** | $\min_t(\text{Drawdown}_t)$ | Pire perte subie entre un pic et un creux |

> **Qualité des données :** les séries sont triées chronologiquement, les prix non valides ($\le 0$ ou `NaN`) sont rejetés en amont par Rust, et le calcul du portefeuille global aligne les dates de cotation communes.

---

## Stack technique

* **Ingestion & fiabilisation :** Rust (`tokio`, `reqwest`, `serde`, `csv`, `dotenvy`)
* **Analyse & risque :** Python (`pandas`, `numpy`)
* **Restitution BI :** Power BI Desktop (Power Query, modélisation, DAX)
* **Source de données :** API Alpha Vantage (`TIME_SERIES_DAILY`)

---

## Lancer le projet en local

### 1. Prérequis
* **Rust** (`cargo` / `rustc`)
* **Python 3.10+** avec `pandas` et `numpy`
* **Power BI Desktop** (Windows) pour ouvrir le fichier `.pbix`
* Une clé API gratuite [Alpha Vantage](https://www.alphavantage.co/)

### 2. Configuration
Créez un fichier `.env` à la racine du projet à partir de `.env.example` :

```env
ALPHAVANTAGE_API_KEY=VOTRE_CLE_API
MARKET_SYMBOLS=IBM,MSFT,AAPL
API_DELAY_SECS=13
OUTPUT_CSV_PATH=data/clean_prices.csv
```

### 3. Exécuter la collecte (Rust)
```powershell
cd rust_fetcher
cargo run
cd ..
```

### 4. Calculer les métriques de risque (Python)
```powershell
python analysis/portfolio_metrics.py
```

Les fichiers suivants sont générés dans `data/` :
* `metrics_summary.csv` — synthèse par actif
* `portfolio_summary.csv` — synthèse du portefeuille global
* `prices_with_drawdown.csv` — séries journalières enrichies par actif
* `portfolio_timeseries.csv` — série journalière du portefeuille global

### 5. Ouvrir le tableau de bord (Power BI)
Ouvrez `dashboard/portfolio_risk.pbix` dans Power BI Desktop et actualisez les données (si le chemin local vers les CSV diffère, mettez à jour la source dans **Power Query**).

---

## Limites connues & pistes d'amélioration

* **Quota API gratuit :** les appels sont espacés (`API_DELAY_SECS`) pour respecter les limites de débit de l'offre gratuite Alpha Vantage (`compact` = 100 derniers jours ouvrés).
* **Évolutions envisagées :**
  * [ ] Ajouter une base **SQLite / PostgreSQL** pour historiser les cotations et écrire des vues SQL.
  * [ ] Automatiser la collecte quotidienne via **GitHub Actions**.
  * [ ] Ajouter la **Value at Risk (VaR)**, le **ratio de Sharpe** et une détection d'anomalies (ex. `Isolation Forest`).

---

## Auteur

**Turpal Djabrailov** — Étudiant(e) en recherche d'alternance Data Analyst / Data Engineer / Data Scientist  
[LinkedIn](https://www.linkedin.com/in/djabrailovturpal/) • [Portfolio / GitHub](https://github.com/Badborz95)