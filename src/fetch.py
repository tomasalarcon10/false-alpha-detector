"""Download ten years of monthly prices on your own computer (about 10 seconds):

    pip install yfinance pandas
    python src/fetch.py

Ten actively managed US equity funds and ETFs, the S&P 500 (SPY, dividends included) and the 13-week T-bill yield (^IRX),
from Yahoo Finance. Writes data/raw/monthly_close.csv.
"""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FUNDS = {"FCNTX": "Fidelity Contrafund", "AGTHX": "American Funds Growth Fund of America", "DODGX": "Dodge & Cox Stock",
         "PRGFX": "T. Rowe Price Growth Stock", "FMAGX": "Fidelity Magellan", "VWNDX": "Vanguard Windsor",
         "TWCUX": "American Century Ultra", "POAGX": "Primecap Odyssey Aggressive Growth", "ARKK": "ARK Innovation ETF",
         "AMCPX": "American Funds AMCAP"}
TICKERS = list(FUNDS) + ["SPY", "^IRX"]

if __name__ == "__main__":
    import yfinance as yf

    d = yf.download(TICKERS, start="2015-12-01", end="2026-12-01", interval="1mo", auto_adjust=True, progress=False)["Close"]
    out = ROOT / "data" / "raw"
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "monthly_close.csv", float_format="%.6g")
    print("saved monthly_close.csv", d.shape, d.index.min().date(), d.index.max().date())
    print(d.notna().sum().to_string())
