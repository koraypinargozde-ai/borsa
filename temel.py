import datetime, html, json, math, os, time
import yfinance as yf

ENF = 0.30  # buyume esigi (yaklasik yillik enflasyon)

src = open("scan.py", encoding="utf-8").read()
blok = src.split('T = """', 1)[1].split('"""', 1)[0]
T = list(dict.fromkeys(blok.split()))

NI = ["Net Income", "Net Income Common Stockholders"]
REV = ["Total Revenue", "Operating Revenue", "Revenue", "Sales"]
DEBT = ["Total Debt"]
EQ = ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]
CA = ["Current Assets"]
CL = ["Current Liabilities"]


def okn(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def satir(df, adlar):
    try:
        if df is None or df.empty:
            return None
        for a in adlar:
            if a in df.index:
                return [float(v) for v in df.loc[a].values]
    except Exception:
        pass
    return None


def ttm(v):
    if not v or len(v) < 4:
        return None
    x = v[:4]
    return sum(x) if all(okn(a) for a in x) else None


def ilk(v):
    return v[0] if v and okn(v[0]) else None


def yv(x, n=2):
    return round(float(x), n) if okn(x) else None


def hesapla(t):
    tk = yf.Ticker(t + ".IS")
    qf = tk.quarterly_financials
    qb = tk.quarterly_balance_sheet
    info = tk.info or {}
    ni, rv = satir(qf, NI), satir(qf, REV)
    tni = ttm(ni)
    eq = ilk(satir(qb, EQ))
    debt = ilk(satir(qb, DEBT))
    ca = ilk(satir(qb, CA))
    cl = ilk(satir(qb, CL))
    roe = tni / eq if okn(tni) and okn(eq) and eq > 0 else None
    gy = None
    if rv and len(rv) >= 5 and okn(rv[0]) and okn(rv[4]) and rv[4] > 0:
        gy = rv[0] / rv[4] - 1
    de = debt / eq if okn(debt) and okn(eq) and eq > 0 else None
    cr = ca / cl if okn(ca) and okn(cl) and cl > 0 else None
    mcap = info.get("marketCap")
    cur = info.get("financialCurrency")
    pe = mcap / tni if mcap and okn(tni) and tni > 0 else None
    pb = mcap / eq if mcap and okn(eq) and eq > 0 else None
    if cur != "TRY":
        pe = pb = None

    if tni is None:
        k = None
    elif tni <= 0:
        k = 0
    elif roe is None:
        k = None
    else:
        k = int(roe >= 0.10)
    b = None if gy is None else int(gy >= ENF)
    s = None if (de is None or cr is None) else int(de <= 1 and cr >= 1)
    if ni and len(ni) >= 5 and okn(ni[0]) and okn(ni[4]):
        i = int(ni[0] > ni[4] and ni[0] > 0)
    else:
        i = None
    # Ucuz: sadece F/K 2-10 (2'nin alti supheli). PD/DD sadece bilgi.
    if cur != "TRY" or not mcap or tni is None:
        u = None
    elif pe is None:
        u = 0  # zarar eden hisse
    else:
        u = int(2 <= pe <= 10)
    f = [k, b, s, i, u]
    kayit = {"f": f, "r": yv(roe), "g": yv(gy), "de": yv(de), "cr": yv(cr),
             "pe": yv(pe, 1), "pb": yv(pb)}
    idx = [str(a) for a in qf.index] if qf is not None and not qf.empty else []
    return kayit, idx


now = datetime.datetime.utcnow() + datetime.timedelta(hours=3)
sonuc, ornek_idx, hata, gelir_var = {}, None, 0, 0
for n, t in enumerate(T):
    d = None
    for deneme in range(2):
        try:
            d, idx = hesapla(t)
            break
        except Exception:
            time.sleep(3)
    if d is None:
        hata += 1
    else:
        if ornek_idx is None and idx:
            ornek_idx = idx
        if d["g"] is not None:
            gelir_var += 1
        bil = [x for x in d["f"] if x is not None]
        if bil:
            d["p"] = sum(bil)
            d["n"] = len(bil)
            sonuc[t] = d
    time.sleep(0.4)
    if n % 50 == 0:
        print(n, len(sonuc), hata, flush=True)

os.makedirs("docs", exist_ok=True)
with open("docs/temel.json", "w", encoding="utf-8") as fh:
    json.dump({"t": now.strftime("%d.%m.%Y %H:%M"), "d": sonuc}, fh, ensure_ascii=False)


def ik(x):
    return "✅" if x == 1 else ("✖" if x == 0 else "–")


sirali = sorted(sonuc.items(), key=lambda kv: (-kv[1]["p"], -kv[1]["n"]))
dag = {}
for _, d in sonuc.items():
    anahtar = f"{d['p']}/{d['n']}"
    dag[anahtar] = dag.get(anahtar, 0) + 1
dag_s = " · ".join(f"{a}: {c}" for a, c in sorted(dag.items(), reverse=True))

satirlar = ""
for t, d in sirali[:40]:
    f = d["f"]
    satirlar += (f"<tr><td>{t}</td><td class=s>{d['p']}/{d['n']}</td>"
                 + "".join(f"<td>{ik(x)}</td>" for x in f)
                 + f"<td>{d['pe'] if d['pe'] is not None else '-'}</td>"
                 + f"<td>{d['pb'] if d['pb'] is not None else '-'}</td></tr>")

sayfa = f"""<!DOCTYPE html><html lang=tr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Temel puan</title><style>
:root{{--bg:#f6f7f9;--c:#fff;--t:#14171c;--m:#6b7280;--a:#0a7d4b;--b:#e3e6ea}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0e1116;--c:#171b22;--t:#e8eaed;--m:#9aa3af;--a:#34d399;--b:#262c36}}}}
body{{margin:0;background:var(--bg);color:var(--t);font-family:system-ui,sans-serif}}
main{{max-width:720px;margin:auto;padding:16px}}h1{{font-size:1.2rem;margin:0}}
p{{color:var(--m);font-size:.8rem}}.w{{overflow-x:auto;background:var(--c);border:1px solid var(--b);border-radius:12px;padding:8px}}
table{{border-collapse:collapse;width:100%;font-size:.85rem}}
th,td{{padding:7px 6px;text-align:center;border-bottom:1px solid var(--b);white-space:nowrap}}
th:first-child,td:first-child{{text-align:left;font-weight:600}}th{{color:var(--m);font-weight:500}}.s{{color:var(--a);font-weight:700}}
</style></head><body><main><h1>Temel puan (test)</h1>
<p>Güncelleme: {now.strftime('%d.%m.%Y %H:%M')} · {len(T)} hisse, puanlanan {len(sonuc)}, hata {hata}, gelir verisi bulunan {gelir_var}</p>
<p>Puan dağılımı: {dag_s}</p>
<div class=w><table><tr><th>Hisse</th><th>Puan</th><th>Kâr</th><th>Büy</th><th>Sağ</th><th>İyi</th><th>Ucz</th><th>F/K</th><th>PD/DD</th></tr>{satirlar}</table></div>
<p>Kâr: 4 çeyrek net kâr&gt;0 ve ROE≥%10 · Büy: gelir yıllık ≥%{int(ENF*100)} · Sağ: borç/özkaynak≤1 ve cari≥1 · İyi: son çeyrek net kâr geçen yılın aynı çeyreğinden yüksek · Ucz: F/K 2-10 arası (zarar eden ✖, dolar raporlayan –; PD/DD sadece bilgi).</p>
<p>Yahoo satır adları (ilk hisse): {html.escape(', '.join(ornek_idx or []))}</p>
</main></body></html>"""
with open("docs/temel.html", "w", encoding="utf-8") as fh:
    fh.write(sayfa)
print("bitti", len(sonuc), "hisse puanlandi", hata, "hata")
