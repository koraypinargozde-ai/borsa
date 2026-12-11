import datetime, html, os, traceback
import requests
import yfinance as yf

TICKERS = ["THYAO", "ASELS", "KCHOL", "BIMAS", "SASA", "INFO", "EDATA"]
out = []


def log(s):
    out.append(str(s))
    print(s)


log("temeltest " + datetime.datetime.utcnow().strftime("%d.%m.%Y %H:%M UTC"))

log("")
log("== 1) Yahoo (yfinance) ==")
for t in TICKERS:
    try:
        tk = yf.Ticker(t + ".IS")
        qf = tk.quarterly_financials
        qb = tk.quarterly_balance_sheet
        info = tk.info or {}
        log(f"{t}: gelir tablosu {None if qf is None else qf.shape}, bilanco {None if qb is None else qb.shape}")
        if qf is not None and not qf.empty:
            log("  ceyrekler: " + ", ".join(str(c)[:10] for c in qf.columns))
            for k in ["Total Revenue", "Net Income"]:
                if k in qf.index:
                    vals = [str(qf.loc[k].iloc[i]) for i in range(min(4, qf.shape[1]))]
                    log(f"  {k}: " + " | ".join(vals))
                else:
                    log(f"  {k}: yok")
        if qb is not None and not qb.empty:
            for k in ["Total Debt", "Stockholders Equity", "Current Assets", "Current Liabilities"]:
                log(f"  {k}: {'var' if k in qb.index else 'yok'}")
        for k in ["trailingPE", "priceToBook", "returnOnEquity", "profitMargins", "debtToEquity", "currentRatio"]:
            log(f"  info.{k}: {info.get(k)}")
    except Exception as e:
        log(f"{t}: HATA {e}")

log("")
log("== 2) Is Yatirim MaliTablo ==")
H = {"User-Agent": "Mozilla/5.0"}
URL = ("https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo"
       "?companyCode={c}&exchange=TRY&financialGroup=XI_29"
       "&year1=2025&period1=9&year2=2025&period2=6&year3=2025&period3=3&year4=2024&period4=12")
for t in TICKERS[:3]:
    try:
        r = requests.get(URL.format(c=t), headers=H, timeout=40)
        log(f"{t}: HTTP {r.status_code}, {len(r.text)} karakter")
        log("  " + r.text[:500].replace("\n", " "))
    except Exception as e:
        log(f"{t}: HATA {e}")

os.makedirs("docs", exist_ok=True)
with open("docs/temeltest.html", "w", encoding="utf-8") as f:
    f.write("<meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<pre style='white-space:pre-wrap;font-size:13px'>" + html.escape("\n".join(out)) + "</pre>")
