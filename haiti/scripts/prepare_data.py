"""Build the cleaned Haiti input files in haiti/data/ from the original working folder.

Usage:
    python haiti/scripts/prepare_data.py --source "/path/to/HaitiFoodPrices"

The source folder is the project's working folder (not in this repository). It holds
the merged V2 panel, the FEWS NET/CNSA analysis-ready panel (data.csv), the BRH
exchange-rate table parsed from BRH PDFs, and the CHIRPS market extraction.

Outputs (haiti/data/):
    wfp_haiti_retail_prices.csv          WFP retail prices, original WFP columns only
    fewsnet_cnsa_market_panel.csv.gz     FEWS NET/CNSA panel, placeholder columns removed
    brh_htg_per_usd_monthly.csv          BRH reference rate, Oct 2022 to Jun 2026
    chirps_v3_market_monthly.csv         CHIRPS v3 market-buffer rainfall (see audit)
    markets_wfp.csv                      WFP market list with coordinates
    commodity_classification.csv         Imported / domestic classification of WFP series

Conflict variables derived from ACLED are deliberately not written here, because ACLED's
terms of use restrict redistribution. Rebuild them locally from an ACLED export.
"""

import argparse
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "data"

WFP_COLUMNS = [
    "date", "admin1", "admin2", "market", "market_id", "latitude", "longitude",
    "category", "commodity", "commodity_id", "unit", "priceflag", "pricetype",
    "currency", "price", "usdprice",
]

# Columns in data.csv that only hold placeholders (empty joins or constant status notes).
FEWS_DROP = [
    "chirps_precip_mm", "chirps_anomaly_mm", "chirps_anomaly_z", "chirps_status",
    "travel_time_to_market_min", "travel_time_status", "travel_time_proxy_note",
    "aez_status", "source_note", "country", "country_code",
]


def main(source: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    v2 = source / "Haiti Version 2 data outputs"
    dl = source / "Haiti_Missing_Data_To_Upload" / "processed_outputs"

    panel = pd.read_csv(v2 / "haiti_food_price_v2_final_panel.csv", low_memory=False)
    wfp = panel[WFP_COLUMNS].sort_values(["market", "commodity", "unit", "date"])
    wfp.to_csv(OUT / "wfp_haiti_retail_prices.csv", index=False)

    fews = pd.read_csv(source / "data.csv", low_memory=False)
    keep = [c for c in fews.columns if c not in FEWS_DROP]
    fews = fews[keep].sort_values(["market_name", "model_commodity", "period_month", "product_variants_in_aggregate"])
    fews.to_csv(OUT / "fewsnet_cnsa_market_panel.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

    brh = pd.read_csv(v2 / "brh_exchange_rate_monthly_from_uploaded_pdfs.csv")
    brh[["month", "htg_per_usd_monthly", "source_preferred", "source_pdf", "n_daily_obs"]].to_csv(
        OUT / "brh_htg_per_usd_monthly.csv", index=False)

    chirps = pd.read_csv(dl / "chirps_haiti_market_monthly_rainfall.csv")
    chirps = chirps.drop(columns=["source_url_base"])
    chirps.to_csv(OUT / "chirps_v3_market_monthly.csv", index=False)

    pd.read_csv(dl / "haiti_markets_from_wfp_used.csv").to_csv(OUT / "markets_wfp.csv", index=False)
    pd.read_csv(v2 / "haiti_commodity_classification_final.csv").to_csv(
        OUT / "commodity_classification.csv", index=False)

    for f in sorted(OUT.iterdir()):
        print(f"{f.name:40s} {f.stat().st_size / 1e6:6.2f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True, type=Path, help="HaitiFoodPrices working folder")
    main(ap.parse_args().source)
