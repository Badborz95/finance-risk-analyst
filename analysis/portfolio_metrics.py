from pathlib import Path
import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252

# Optionnel : définissez vos poids (somme = 1.0). Si vide ou incomplet, équipondération automatique.
WEIGHTS: dict[str, float] = {
    # "IBM": 0.34,
    # "MSFT": 0.33,
    # "AAPL": 0.33,
}


def load_prices(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = {"symbol", "date", "close", "volume"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes dans le CSV : {sorted(missing)}")

    df["symbol"] = df["symbol"].astype(str).str.strip().str.upper()
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

    df = df.dropna(subset=["symbol", "date", "close"])
    df = df[df["close"] > 0]
    df = df.sort_values(["symbol", "date"]).drop_duplicates(
        subset=["symbol", "date"], keep="last"
    )
    return df.reset_index(drop=True)


def compute_asset_metrics(asset_df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    df = asset_df.sort_values("date").copy()
    df["daily_return"] = df["close"].pct_change()

    start_price = float(df["close"].iloc[0])
    end_price = float(df["close"].iloc[-1])

    cumulative_return = (end_price / start_price) - 1.0
    daily_vol = float(df["daily_return"].std(ddof=1))
    annualized_volatility = daily_vol * np.sqrt(TRADING_DAYS_PER_YEAR)

    df["rolling_peak"] = df["close"].cummax()
    df["drawdown"] = (df["close"] / df["rolling_peak"]) - 1.0
    max_drawdown = float(df["drawdown"].min())

    summary = {
        "symbol": df["symbol"].iloc[0],
        "start_date": df["date"].iloc[0].strftime("%Y-%m-%d"),
        "end_date": df["date"].iloc[-1].strftime("%Y-%m-%d"),
        "observations": int(len(df)),
        "start_price": round(start_price, 4),
        "end_price": round(end_price, 4),
        "cumulative_return_pct": round(cumulative_return * 100, 2),
        "annualized_volatility_pct": round(annualized_volatility * 100, 2),
        "max_drawdown_pct": round(max_drawdown * 100, 2),
    }
    return summary, df


def normalize_weights(symbols: list[str], custom_weights: dict[str, float]) -> dict[str, float]:
    normalized_custom = {k.strip().upper(): float(v) for k, v in custom_weights.items()}
    if not normalized_custom or not set(symbols).issubset(normalized_custom.keys()):
        equal_weight = 1.0 / len(symbols)
        return {sym: equal_weight for sym in symbols}

    sub = {sym: normalized_custom[sym] for sym in symbols}
    total = sum(sub.values())
    if total <= 0:
        raise ValueError("La somme des poids du portefeuille doit être strictement positive.")
    return {sym: w / total for sym, w in sub.items()}


def compute_portfolio_metrics(timeseries_df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    returns_pivot = timeseries_df.pivot(index="date", columns="symbol", values="daily_return").sort_index()
    # On conserve les dates où tous les actifs ont un rendement journalier défini
    returns_clean = returns_pivot.dropna(how="any")
    if returns_clean.empty:
        raise ValueError("Pas assez de dates communes avec rendements pour calculer le portefeuille.")

    symbols = list(returns_clean.columns)
    weights_map = normalize_weights(symbols, WEIGHTS)
    weights_vec = np.array([weights_map[sym] for sym in symbols], dtype=float)

    port_df = pd.DataFrame(index=returns_clean.index)
    port_df["portfolio_return"] = returns_clean.to_numpy() @ weights_vec
    port_df["portfolio_index"] = (1.0 + port_df["portfolio_return"]).cumprod()
    port_df["rolling_peak"] = port_df["portfolio_index"].cummax()
    port_df["drawdown"] = (port_df["portfolio_index"] / port_df["rolling_peak"]) - 1.0

    cumulative_return = float(port_df["portfolio_index"].iloc[-1]) - 1.0
    annualized_volatility = float(port_df["portfolio_return"].std(ddof=1)) * np.sqrt(TRADING_DAYS_PER_YEAR)
    max_drawdown = float(port_df["drawdown"].min())

    weights_str = ", ".join(f"{sym}={w*100:.1f}%" for sym, w in weights_map.items())
    summary = {
        "portfolio": weights_str,
        "start_date": port_df.index[0].strftime("%Y-%m-%d"),
        "end_date": port_df.index[-1].strftime("%Y-%m-%d"),
        "trading_days": int(len(port_df)),
        "cumulative_return_pct": round(cumulative_return * 100, 2),
        "annualized_volatility_pct": round(annualized_volatility * 100, 2),
        "max_drawdown_pct": round(max_drawdown * 100, 2),
    }
    return summary, port_df.reset_index()


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    candidate_paths = [
        project_root / "data" / "clean_prices.csv",
        project_root / "rust_fetcher" / "data" / "clean_prices.csv",
    ]
    input_csv = next((p for p in candidate_paths if p.exists()), candidate_paths[0])

    assets_summary_out = project_root / "data" / "metrics_summary.csv"
    portfolio_summary_out = project_root / "data" / "portfolio_summary.csv"
    timeseries_out = project_root / "data" / "prices_with_drawdown.csv"
    portfolio_ts_out = project_root / "data" / "portfolio_timeseries.csv"

    prices_df = load_prices(input_csv)

    summaries = []
    enriched_frames = []
    for _, group in prices_df.groupby("symbol", sort=True):
        summary, enriched = compute_asset_metrics(group)
        summaries.append(summary)
        enriched_frames.append(enriched)

    summary_df = pd.DataFrame(summaries)
    timeseries_df = pd.concat(enriched_frames, ignore_index=True)

    port_summary, port_ts_df = compute_portfolio_metrics(timeseries_df)
    port_summary_df = pd.DataFrame([port_summary])

    summary_df.to_csv(assets_summary_out, index=False)
    port_summary_df.to_csv(portfolio_summary_out, index=False)
    timeseries_df.to_csv(timeseries_out, index=False)
    port_ts_df.to_csv(portfolio_ts_out, index=False)

    print("=== Synthèse par actif ===")
    print(summary_df.to_string(index=False))
    print("\n=== Synthèse portefeuille global ===")
    print(port_summary_df.to_string(index=False))


if __name__ == "__main__":
    main()