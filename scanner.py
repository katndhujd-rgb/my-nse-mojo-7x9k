import urllib.request, urllib.parse, json, concurrent.futures

INDICES = [
    ("NIFTY 50", "^NSEI"),
    ("BANK NIFTY", "^NSEBANK"),
    ("SENSEX", "^BSESN"),
    ("PSU BANK", "^CNXPSUBANK"),
    ("IT", "^CNXIT"),
    ("PHARMA", "^CNXPHARMA"),
    ("AUTO", "^CNXAUTO"),
    ("METAL", "^CNXMETAL"),
    ("ENERGY", "^CNXENERGY"),
]

STOCKS = [
    ("SBIN", "SBIN.NS", "PSU BANK"),
    ("BANKBARODA", "BANKBARODA.NS", "PSU BANK"),
    ("PNB", "PNB.NS", "PSU BANK"),
    ("CANBK", "CANBK.NS", "PSU BANK"),
    ("HDFCBANK", "HDFCBANK.NS", "PVT BANK"),
    ("ICICIBANK", "ICICIBANK.NS", "PVT BANK"),
    ("KOTAKBANK", "KOTAKBANK.NS", "PVT BANK"),
    ("AXISBANK", "AXISBANK.NS", "PVT BANK"),
    ("SIEMENS", "SIEMENS.NS", "CAP GOODS"),
    ("ABB", "ABB.NS", "CAP GOODS"),
    ("CGPOWER", "CGPOWER.NS", "CAP GOODS"),
    ("BHEL", "BHEL.NS", "CAP GOODS"),
    ("HAL", "HAL.NS", "DEFENCE"),
    ("BEL", "BEL.NS", "DEFENCE"),
    ("TRENT", "TRENT.NS", "RETAIL"),
    ("TITAN", "TITAN.NS", "CONSUMER"),
    ("RELIANCE", "RELIANCE.NS", "ENERGY"),
    ("ONGC", "ONGC.NS", "ENERGY"),
    ("NTPC", "NTPC.NS", "POWER"),
    ("POWERGRID", "POWERGRID.NS", "POWER"),
    ("TATAMOTORS", "TATAMOTORS.NS", "AUTO"),
    ("M&M", "M&M.NS", "AUTO"),
    ("MARUTI", "MARUTI.NS", "AUTO"),
    ("SUNPHARMA", "SUNPHARMA.NS", "PHARMA"),
    ("CIPLA", "CIPLA.NS", "PHARMA"),
    ("TCS", "TCS.NS", "IT"),
    ("INFY", "INFY.NS", "IT"),
    ("WIPRO", "WIPRO.NS", "IT"),
    ("TATASTEEL", "TATASTEEL.NS", "METAL"),
    ("HINDALCO", "HINDALCO.NS", "METAL"),
]

def fetch_symbol(item):
    name, sym = item[0], item[1]
    sector = item[2] if len(item) > 2 else "INDEX"
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=15m&range=5d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            res = json.loads(r.read().decode())["chart"]["result"][0]
        meta = res["meta"]
        price = float(meta.get("regularMarketPrice") or 0)
        prev = float(meta.get("previousClose") or meta.get("chartPreviousClose") or price)
        high = float(meta.get("regularMarketDayHigh") or price)
        low = float(meta.get("regularMarketDayLow") or price)
        vol = float(meta.get("regularMarketVolume") or 0)
        chg = ((price - prev) / prev * 100) if prev else 0.0

        # Compute intraday VWAP & volume spike from today's 15m bars
        q = res["indicators"]["quote"][0]
        closes = q.get("close", [])
        vols = q.get("volume", [])
        ts = res.get("timestamp", [])
        # Today's bars (last ~25 bars max)
        valid = [(c, v) for c, v in zip(closes[-16:], vols[-16:]) if c is not None and v is not None]
        vwap = sum(c * v for c, v in valid) / max(1.0, sum(v for _, v in valid)) if valid else price
        avg_v = sum(v for v in vols[:-16] if v) / max(1, len([v for v in vols[:-16] if v]))
        cur_v = sum(v for _, v in valid) / max(1, len(valid))
        rvol = (cur_v / avg_v) if avg_v > 0 else 1.0

        near_high = ((high - price) / high * 100) if high > 0 else 5.0
        above_vwap = price >= vwap

        # Bullish Rally Score (0-100)
        score = 0
        if chg > 0: score += min(35, int(chg * 14))
        if above_vwap: score += 25
        if near_high < 0.7: score += 25
        elif near_high < 1.5: score += 12
        if rvol >= 1.3: score += 15
        elif rvol >= 1.0: score += 8

        return {
            "name": name, "sector": sector, "price": round(price, 2),
            "chg": round(chg, 2), "high": round(high, 2), "low": round(low, 2),
            "vwap": round(vwap, 2), "above_vwap": above_vwap,
            "near_high_pct": round(near_high, 2), "rvol": round(rvol, 2),
            "score": min(100, score), "ok": True
        }
    except Exception as e:
        return {"name": name, "sector": sector, "ok": False, "err": str(e)}

with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    idx_res = list(ex.map(fetch_symbol, INDICES))
    stk_res = list(ex.map(fetch_symbol, STOCKS))

data = {
    "indices": [x for x in idx_res if x.get("ok")],
    "stocks": sorted([x for x in stk_res if x.get("ok")], key=lambda x: (-x["score"], -x["chg"])),
}
with open("/data/user/0/ai.antigem/files/home/projects/intraday-mojo/latest_scan.json", "w") as f:
    json.dump(data, f, indent=2)

print("=== INDICES ===")
for x in data["indices"]:
    print(f"{x['name']:12s} | {x['price']:9.2f} | {x['chg']:+6.2f}%")
print("\n=== TOP BULLISH RALLY CANDIDATES ===")
for x in data["stocks"][:8]:
    print(f"{x['name']:12s} ({x['sector']:9s}) | LTP:{x['price']:8.2f} | {x['chg']:+6.2f}% | VWAP:{x['vwap']:8.2f} | RVOL:{x['rvol']:.2f}x | Score:{x['score']}")
print("\n=== TOP LOSERS ===")
for x in sorted(data["stocks"], key=lambda x: x["chg"])[:5]:
    print(f"{x['name']:12s} ({x['sector']:9s}) | LTP:{x['price']:8.2f} | {x['chg']:+6.2f}%")
