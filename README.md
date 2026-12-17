# 📊 Finance Risk Analyst — Suivi & Analyse du Risque d'un Portefeuille Boursier

Plateforme d'analyse de portefeuille multi-actifs combinant collecte et validation stricte en **Rust**, calculs financiers et de risque en **Python**, et visualisation décisionnelle sous **Power BI**. L'objectif métier est d'aider un investisseur à suivre la performance réelle, la volatilité et le risque de baisse (*max drawdown*) d'un portefeuille d'actions/ETF sur une période donnée, afin d'évaluer si le rendement compense le risque pris.

## Aperçu & résultats clés

![Aperçu du tableau de bord Power BI](dashboard/preview_overview.png)

Sur la période du `2026-07-28` au `2026-12-16` (100 cotations par actif), **IBM** enregistre le meilleur rendement cumulé (`+17,68 %`, de `227,55` à `267,77`), tandis que **MSFT** affiche la volatilité annualisée la plus élevée (`38,78 %`) et le pire *max drawdown* (`-24,02 %`, de `393,35` à `422,29`). **AAPL** termine en léger repli (`-3,97 %`, de `340,08` à `326,57`) avec une volatilité de `24,44 %` et un *max drawdown* de `-11,12 %`. En combinant les trois titres de manière équipondérée (`33,3 %` chacun) sur les `99` jours alignés (`2026-07-29` – `2026-12-16`), le portefeuille global atteint **`+7,85 %`** tout en abaissant la volatilité annualisée à **`22,10 %`** et le *max drawdown* à **`-9,14 %`**, illustrant un net effet de diversification.

| Actif / Portefeuille | Rendement cumulé | Volatilité annualisée | Max Drawdown |
| :--- | :---: | :---: | :---: |
| **IBM** | `+17,68 %` | `33,81 %` | `-13,32 %` |
| **MSFT** | `+7,36 %` | `38,78 %` | `-24,02 %` |
| **AAPL** | `-3,97 %` | `24,44 %` | `-11,12 %` |
| **Portefeuille (AAPL / IBM / MSFT)** | `+7,85 %` | `22,10 %` | `-9,14 %` |

## Architecture & indicateurs

Le flux de données s'appuie sur l'API **Alpha Vantage** (`TIME_SERIES_DAILY`), consommée par le module **Rust** (`rust_fetcher/`, avec `tokio`, `reqwest`, `serde`, `csv`, `dotenvy`) qui valide les types, rejette les valeurs invalides et déduplique par `(symbol, date)` dans `data/clean_prices.csv`. Le script **Python** (`analysis/portfolio_metrics.py`, avec `pandas` et `numpy`) calcule ensuite les rendements journaliers ($r_t = \frac{P_t}{P_{t-1}} - 1$), le rendement cumulé ($\frac{P_{\text{fin}}}{P_{\text{début}}} - 1$), la volatilité annualisée ($\sigma_{\text{jour}} \times \sqrt{252}$) et le *drawdown* ($\frac{P_t}{\max_{s \le t}(P_s)} - 1$, avec *max drawdown* $= \min_t(\text{Drawdown}_t)$), puis génère les fichiers CSV consommés par le rapport **Power BI Desktop** (`dashboard/portfolio_risk.pbix`).

```text
finance-risk-analyst/
├── rust_fetcher/              # Module Rust : ingestion API + règles de qualité (Cargo.toml, src/main.rs)
├── analysis/                  # Script Python : métriques financières et risque (portfolio_metrics.py)
├── dashboard/                 # Rapport Power BI (.pbix) et capture (preview_overview.png)
├── data/                      # Exports CSV intermédiaires et finaux
├── sql/                       # Requêtes analytiques (optionnel / évolutions)
├── .env.example               # Modèle de configuration (sans clé API réelle)
└── README.md
```

## Lancer le projet en local

Installez **Rust** (`cargo` / `rustc`), **Python 3.10+** (`pandas`, `numpy`) et **Power BI Desktop** (Windows), puis récupérez une clé API gratuite sur [Alpha Vantage](https://www.alphavantage.co/). Créez un fichier `.env` à la racine du projet à partir de `.env.example` :

```env
ALPHAVANTAGE_API_KEY=VOTRE_CLE_API
MARKET_SYMBOLS=AAPL,IBM,MSFT
API_DELAY_SECS=13
OUTPUT_CSV_PATH=data/clean_prices.csv
```

Exécutez la collecte Rust puis le calcul Python :

```powershell
cd rust_fetcher
cargo run
cd ..
python analysis/portfolio_metrics.py
```

Les fichiers générés dans `data/` sont `clean_prices.csv` (`300` lignes validées), `metrics_summary.csv`, `portfolio_summary.csv`, `prices_with_drawdown.csv` et `portfolio_timeseries.csv` (`99` jours alignés). Ouvrez ensuite `dashboard/portfolio_risk.pbix` dans Power BI Desktop et actualisez les données (si les nombres au format point provoquent une erreur de type, convertissez les colonnes numériques en **Nombre décimal** avec les paramètres régionaux **Anglais (États-Unis)** dans **Power Query**).

## Limites & évolutions

L'offre gratuite d'Alpha Vantage limite le débit des requêtes (géré via `API_DELAY_SECS`) et l'historique `compact` aux 100 derniers jours ouvrés. Les prochaines évolutions prévues consistent à intégrer une base **SQLite / PostgreSQL** pour historiser les cotations, automatiser la collecte quotidienne avec **GitHub Actions**, et enrichir l'analyse avec la **Value at Risk (VaR)**, le **ratio de Sharpe** et une détection d'anomalies (ex. `Isolation Forest`).

## Auteur

**Turpal Djabrailov** — Étudiant en recherche d'alternance Data Analyst / Data Engineer / Data Scientist  
[LinkedIn](https://www.linkedin.com/in/djabrailovturpal/) • [Portfolio / GitHub](https://github.com/Badborz95)