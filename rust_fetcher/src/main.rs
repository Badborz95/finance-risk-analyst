use csv::{ReaderBuilder, Writer};
use dotenvy::dotenv;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::env;
use std::error::Error;
use std::fs::{File, OpenOptions};
use std::path::{Path, PathBuf};
use std::time::Duration;
use tokio::time::sleep;

#[derive(Debug, Deserialize)]
struct AlphaVantageResponse {
    #[serde(rename = "Time Series (Daily)")]
    time_series: Option<BTreeMap<String, AvDailyBar>>,
    #[serde(rename = "Note")]
    note: Option<String>,
    #[serde(rename = "Information")]
    information: Option<String>,
}

#[derive(Debug, Deserialize)]
struct AvDailyBar {
    #[serde(rename = "4. close")]
    close: Option<String>,
    #[serde(rename = "5. volume")]
    volume: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
struct CleanPricePoint {
    symbol: String,
    date: String,
    close: f64,
    volume: u64,
}

fn validate_bar(symbol: &str, date: String, bar: AvDailyBar) -> Result<CleanPricePoint, String> {
    let date = date.trim().to_string();
    if date.is_empty() {
        return Err(format!("{symbol}: date vide"));
    }

    let close_str = bar
        .close
        .ok_or_else(|| format!("{symbol} ({date}): clôture manquante"))?;
    let close: f64 = close_str
        .trim()
        .parse()
        .map_err(|_| format!("{symbol} ({date}): clôture non numérique '{close_str}'"))?;
    if !close.is_finite() || close <= 0.0 {
        return Err(format!("{symbol} ({date}): clôture invalide ({close})"));
    }

    let vol_str = bar
        .volume
        .ok_or_else(|| format!("{symbol} ({date}): volume manquant"))?;
    let volume: u64 = vol_str
        .trim()
        .parse()
        .map_err(|_| format!("{symbol} ({date}): volume non entier '{vol_str}'"))?;

    Ok(CleanPricePoint {
        symbol: symbol.to_string(),
        date,
        close,
        volume,
    })
}

fn load_existing_rows(path: &Path) -> Result<BTreeMap<(String, String), CleanPricePoint>, Box<dyn Error>> {
    let mut map = BTreeMap::new();
    if !path.exists() {
        return Ok(map);
    }

    let file = File::open(path)?;
    let mut rdr = ReaderBuilder::new().has_headers(true).from_reader(file);
    for result in rdr.deserialize::<CleanPricePoint>() {
        let row = result?;
        map.insert((row.symbol.clone(), row.date.clone()), row);
    }
    Ok(map)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let _ = dotenv();

    let api_key = env::var("ALPHAVANTAGE_API_KEY")
        .map_err(|_| "Variable ALPHAVANTAGE_API_KEY manquante dans .env")?;
    let symbols_raw = env::var("MARKET_SYMBOLS")
        .or_else(|_| env::var("MARKET_SYMBOL"))
        .unwrap_or_else(|_| "IBM".to_string());
    let output_path = match env::var("OUTPUT_CSV_PATH") {
        Ok(val) => PathBuf::from(val),
        Err(_) => Path::new(env!("CARGO_MANIFEST_DIR")).join("../data/clean_prices.csv"),
    };
    let delay_secs: u64 = env::var("API_DELAY_SECS")
        .unwrap_or_else(|_| "13".to_string())
        .parse()
        .unwrap_or(13);

    let symbols: Vec<String> = symbols_raw
        .split(',')
        .map(|s| s.trim().to_uppercase())
        .filter(|s| !s.is_empty())
        .collect();

    if symbols.is_empty() {
        return Err("Aucun symbole valide trouvé dans MARKET_SYMBOLS".into());
    }

    let mut rows_by_key = load_existing_rows(&output_path)?;
    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(15))
        .build()?;

    let mut total_valid = 0usize;
    let mut total_rejected = 0usize;

    for (idx, symbol) in symbols.iter().enumerate() {
        if idx > 0 && delay_secs > 0 {
            sleep(Duration::from_secs(delay_secs)).await;
        }

        let url = format!(
            "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={symbol}&outputsize=compact&apikey={api_key}"
        );

        let payload: AlphaVantageResponse = client
            .get(&url)
            .send()
            .await?
            .error_for_status()?
            .json()
            .await?;

        if let Some(msg) = payload.note.or(payload.information) {
            eprintln!("Avertissement API pour {symbol} : {msg}");
            continue;
        }

        let Some(series) = payload.time_series else {
            eprintln!("Champ 'Time Series (Daily)' absent pour {symbol}");
            continue;
        };

        for (date, bar) in series {
            match validate_bar(symbol, date.clone(), bar) {
                Ok(clean) => {
                    rows_by_key.insert((clean.symbol.clone(), clean.date.clone()), clean);
                    total_valid += 1;
                }
                Err(reason) => {
                    total_rejected += 1;
                    eprintln!("Ligne rejetée -> {reason}");
                }
            }
        }
    }

    if let Some(parent) = output_path.parent() {
        if !parent.as_os_str().is_empty() {
            std::fs::create_dir_all(parent)?;
        }
    }

    let file = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .open(&output_path)?;
    let mut writer = Writer::from_writer(file);

    for row in rows_by_key.values() {
        writer.serialize(row)?;
    }
    writer.flush()?;

    println!(
        "Terminé : {total_valid} lignes traitées valides, {total_rejected} rejetées. Total fichier : {} lignes -> '{}'",
        rows_by_key.len(),
        output_path.display()
    );

    Ok(())
}