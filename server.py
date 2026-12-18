import concurrent.futures
import datetime
import http.server
import json
import os
import socketserver
import threading
import time
import urllib.parse
import urllib.request

DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(DIR, "history_log.jsonl")
CACHE_PATH = os.path.join(DIR, "latest_scan.json")

INDICES = [
    ("NIFTY 50", "^NSEI"),
    ("BANK NIFTY", "^NSEBANK"),
    ("SENSEX", "^BSESN"),
    ("PSU BANK", "^CNXPSUBANK"),
    ("PVT BANK", "NIFTY_PVT_BANK.NS"),
    ("FINNIFTY", "NIFTY_FIN_SERVICE.NS"),
    ("PHARMA", "^CNXPHARMA"),
    ("ENERGY", "^CNXENERGY"),
    ("INFRA", "^CNXINFRA"),
    ("REALTY", "^CNXREALTY"),
    ("FMCG", "^CNXFMCG"),
    ("MEDIA", "^CNXMEDIA"),
    ("METAL", "^CNXMETAL"),
    ("IT", "^CNXIT"),
    ("AUTO", "^CNXAUTO"),
]

STOCKS = [
    # PSU BANK (10)
    ("SBIN", "SBIN.NS", "PSU BANK", "State Bank of India"),
    ("BANKBARODA", "BANKBARODA.NS", "PSU BANK", "Bank of Baroda"),
    ("PNB", "PNB.NS", "PSU BANK", "Punjab National Bank"),
    ("CANBK", "CANBK.NS", "PSU BANK", "Canara Bank"),
    ("UNIONBANK", "UNIONBANK.NS", "PSU BANK", "Union Bank of India"),
    ("INDIANB", "INDIANB.NS", "PSU BANK", "Indian Bank"),
    ("BANKINDIA", "BANKINDIA.NS", "PSU BANK", "Bank of India"),
    ("MAHABANK", "MAHABANK.NS", "PSU BANK", "Bank of Maharashtra"),
    ("CENTRALBK", "CENTRALBK.NS", "PSU BANK", "Central Bank of India"),
    ("IOB", "IOB.NS", "PSU BANK", "Indian Overseas Bank"),
    # IT (10)
    ("TCS", "TCS.NS", "IT", "Tata Consultancy"),
    ("INFY", "INFY.NS", "IT", "Infosys Ltd"),
    ("WIPRO", "WIPRO.NS", "IT", "Wipro Ltd"),
    ("HCLTECH", "HCLTECH.NS", "IT", "HCL Technologies"),
    ("TECHM", "TECHM.NS", "IT", "Tech Mahindra"),
    ("LTIM", "LTIM.NS", "IT", "LTIMindtree"),
    ("PERSISTENT", "PERSISTENT.NS", "IT", "Persistent Systems"),
    ("COFORGE", "COFORGE.NS", "IT", "Coforge Ltd"),
    ("MPHASIS", "MPHASIS.NS", "IT", "Mphasis Ltd"),
    ("TATAELXSI", "TATAELXSI.NS", "IT", "Tata Elxsi"),
    # AUTO (10)
    ("TATAMOTORS", "TATAMOTORS.NS", "AUTO", "Tata Motors"),
    ("M&M", "M&M.NS", "AUTO", "Mahindra & Mahindra"),
    ("MARUTI", "MARUTI.NS", "AUTO", "Maruti Suzuki"),
    ("BAJAJ-AUTO", "BAJAJ-AUTO.NS", "AUTO", "Bajaj Auto"),
    ("EICHERMOT", "EICHERMOT.NS", "AUTO", "Eicher Motors"),
    ("HEROMOTOCO", "HEROMOTOCO.NS", "AUTO", "Hero MotoCorp"),
    ("TVSMOTOR", "TVSMOTOR.NS", "AUTO", "TVS Motor"),
    ("ASHOKLEY", "ASHOKLEY.NS", "AUTO", "Ashok Leyland"),
    ("BHARATFORG", "BHARATFORG.NS", "AUTO", "Bharat Forge"),
    ("MOTHERSON", "MOTHERSON.NS", "AUTO", "Samvardhana Motherson"),
    # PHARMA (10)
    ("SUNPHARMA", "SUNPHARMA.NS", "PHARMA", "Sun Pharma"),
    ("CIPLA", "CIPLA.NS", "PHARMA", "Cipla Ltd"),
    ("DRREDDY", "DRREDDY.NS", "PHARMA", "Dr. Reddy's Labs"),
    ("DIVISLAB", "DIVISLAB.NS", "PHARMA", "Divi's Labs"),
    ("LUPIN", "LUPIN.NS", "PHARMA", "Lupin Ltd"),
    ("AUROPHARMA", "AUROPHARMA.NS", "PHARMA", "Aurobindo Pharma"),
    ("TORNTPHARM", "TORNTPHARM.NS", "PHARMA", "Torrent Pharma"),
    ("ZYDUSLIFE", "ZYDUSLIFE.NS", "PHARMA", "Zydus Lifesciences"),
    ("BIOCON", "BIOCON.NS", "PHARMA", "Biocon Ltd"),
    ("ALKEM", "ALKEM.NS", "PHARMA", "Alkem Labs"),
    # METAL (10)
    ("TATASTEEL", "TATASTEEL.NS", "METAL", "Tata Steel"),
    ("HINDALCO", "HINDALCO.NS", "METAL", "Hindalco Industries"),
    ("JSWSTEEL", "JSWSTEEL.NS", "METAL", "JSW Steel"),
    ("VEDL", "VEDL.NS", "METAL", "Vedanta Ltd"),
    ("NMDC", "NMDC.NS", "METAL", "NMDC Ltd"),
    ("SAIL", "SAIL.NS", "METAL", "Steel Authority"),
    ("JINDALSTEL", "JINDALSTEL.NS", "METAL", "Jindal Steel"),
    ("NATIONALUM", "NATIONALUM.NS", "METAL", "NALCO"),
    ("HINDZINC", "HINDZINC.NS", "METAL", "Hindustan Zinc"),
    ("COALINDIA", "COALINDIA.NS", "METAL", "Coal India"),
    # ENERGY (10)
    ("RELIANCE", "RELIANCE.NS", "ENERGY", "Reliance Industries"),
    ("ONGC", "ONGC.NS", "ENERGY", "ONGC"),
    ("BPCL", "BPCL.NS", "ENERGY", "Bharat Petroleum"),
    ("IOC", "IOC.NS", "ENERGY", "Indian Oil Corp"),
    ("HINDPETRO", "HINDPETRO.NS", "ENERGY", "HPCL"),
    ("GAIL", "GAIL.NS", "ENERGY", "GAIL India"),
    ("NTPC", "NTPC.NS", "ENERGY", "NTPC Ltd"),
    ("POWERGRID", "POWERGRID.NS", "ENERGY", "Power Grid Corp"),
    ("TATAPOWER", "TATAPOWER.NS", "ENERGY", "Tata Power"),
    ("ADANIGREEN", "ADANIGREEN.NS", "ENERGY", "Adani Green"),
    # EXTRA LEADERS
    ("HDFCBANK", "HDFCBANK.NS", "PVT BANK", "HDFC Bank"),
    ("ICICIBANK", "ICICIBANK.NS", "PVT BANK", "ICICI Bank"),
    ("KOTAKBANK", "KOTAKBANK.NS", "PVT BANK", "Kotak Mahindra Bank"),
    ("AXISBANK", "AXISBANK.NS", "PVT BANK", "Axis Bank"),
    ("SIEMENS", "SIEMENS.NS", "CAP GOODS", "Siemens India"),
    ("ABB", "ABB.NS", "CAP GOODS", "ABB India"),
    ("CGPOWER", "CGPOWER.NS", "CAP GOODS", "CG Power"),
    ("BHEL", "BHEL.NS", "CAP GOODS", "Bharat Heavy Electricals"),
    ("HAL", "HAL.NS", "DEFENCE", "Hindustan Aeronautics"),
    ("BEL", "BEL.NS", "DEFENCE", "Bharat Electronics"),
    ("TRENT", "TRENT.NS", "RETAIL", "Trent (Tata)"),
    # REALTY (5)
    ("DLF", "DLF.NS", "REALTY", "DLF Ltd"),
    ("LODHA", "LODHA.NS", "REALTY", "Macrotech Developers"),
    ("GODREJPROP", "GODREJPROP.NS", "REALTY", "Godrej Properties"),
    ("OBEROIRLTY", "OBEROIRLTY.NS", "REALTY", "Oberoi Realty"),
    ("PRESTIGE", "PRESTIGE.NS", "REALTY", "Prestige Estates"),
    # FMCG (6)
    ("ITC", "ITC.NS", "FMCG", "ITC Ltd"),
    ("HINDUNILVR", "HINDUNILVR.NS", "FMCG", "Hindustan Unilever"),
    ("NESTLEIND", "NESTLEIND.NS", "FMCG", "Nestle India"),
    ("BRITANNIA", "BRITANNIA.NS", "FMCG", "Britannia Industries"),
    ("TATACONSUM", "TATACONSUM.NS", "FMCG", "Tata Consumer"),
    ("VBL", "VBL.NS", "FMCG", "Varun Beverages"),
    # MEDIA (4)
    ("ZEEL", "ZEEL.NS", "MEDIA", "Zee Entertainment"),
    ("SUNTV", "SUNTV.NS", "MEDIA", "Sun TV Network"),
    ("PVRINOX", "PVRINOX.NS", "MEDIA", "PVR INOX"),
    ("NAZARA", "NAZARA.NS", "MEDIA", "Nazara Technologies"),
    # INFRA (4)
    ("LT", "LT.NS", "INFRA", "Larsen & Toubro"),
    ("ADANIPORTS", "ADANIPORTS.NS", "INFRA", "Adani Ports"),
    ("ULTRACEMCO", "ULTRACEMCO.NS", "INFRA", "UltraTech Cement"),
    ("GRASIM", "GRASIM.NS", "INFRA", "Grasim Industries"),
    # FINNIFTY (4)
    ("BAJFINANCE", "BAJFINANCE.NS", "FINNIFTY", "Bajaj Finance"),
    ("BAJAJFINSV", "BAJAJFINSV.NS", "FINNIFTY", "Bajaj Finserv"),
    ("JIOFIN", "JIOFIN.NS", "FINNIFTY", "Jio Financial"),
    ("PFC", "PFC.NS", "FINNIFTY", "Power Finance Corp"),
    # CAPITAL MRKT (4)
    ("BSE", "BSE.NS", "CAPITAL MRKT", "BSE Ltd"),
    ("CDSL", "CDSL.NS", "CAPITAL MRKT", "CDSL"),
    ("ANGELONE", "ANGELONE.NS", "CAPITAL MRKT", "Angel One"),
    ("MCX", "MCX.NS", "CAPITAL MRKT", "MCX India"),
    # CHEMICALS (4)
    ("SRF", "SRF.NS", "CHEMICALS", "SRF Ltd"),
    ("PIIND", "PIIND.NS", "CHEMICALS", "PI Industries"),
    ("DEEPAKNTR", "DEEPAKNTR.NS", "CHEMICALS", "Deepak Nitrite"),
    ("TATACHEM", "TATACHEM.NS", "CHEMICALS", "Tata Chemicals"),
    # CONSR DURBL (4)
    ("DIXON", "DIXON.NS", "CONSR DURBL", "Dixon Tech"),
    ("VOLTAS", "VOLTAS.NS", "CONSR DURBL", "Voltas Ltd"),
    ("TITAN", "TITAN.NS", "CONSR DURBL", "Titan Company"),
    ("HAVELLS", "HAVELLS.NS", "CONSR DURBL", "Havells India"),
    # HEALTHCARE (3)
    ("APOLLOHOSP", "APOLLOHOSP.NS", "HEALTHCARE", "Apollo Hospitals"),
    ("MAXHEALTH", "MAXHEALTH.NS", "HEALTHCARE", "Max Healthcare"),
    ("FORTIS", "FORTIS.NS", "HEALTHCARE", "Fortis Healthcare"),
    # SERVICES & TELECOM (5)
    ("BHARTIARTL", "BHARTIARTL.NS", "SERVICES", "Bharti Airtel"),
    ("INDIGO", "INDIGO.NS", "SERVICES", "InterGlobe Aviation"),
    ("POLICYBZR", "POLICYBZR.NS", "SERVICES", "PB Fintech"),
    ("CUB", "CUB.NS", "PVT BANK", "City Union Bank"),
    ("YESBANK", "YESBANK.NS", "PVT BANK", "Yes Bank"),
    # DEFENCE EXTRA (2)
    ("MAZDOCK", "MAZDOCK.NS", "DEFENCE", "Mazagon Dock"),
    ("COCHINSHIP", "COCHINSHIP.NS", "DEFENCE", "Cochin Shipyard"),
]

LOCK = threading.Lock()
LATEST_DATA = None


def now_ist():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))


def fetch_symbol(item):
    name, sym = item[0], item[1]
    sector = item[2] if len(item) > 2 else "INDEX"
    full_name = item[3] if len(item) > 3 else name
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
        turnover_cr = (price * vol) / 1e7

        q = res["indicators"]["quote"][0]
        opens = q.get("open", [])
        highs = q.get("high", [])
        lows = q.get("low", [])
        closes = q.get("close", [])
        vols = q.get("volume", [])
        ts = res.get("timestamp", [])

        # Group bars by IST date to extract Previous Day High/Low (PDH/PDL) & Today's bars
        ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
        by_day = {}
        for t, o, h, l, c, v in zip(ts, opens, highs, lows, closes, vols):
            if c is None or h is None or l is None:
                continue
            d_str = datetime.datetime.fromtimestamp(t, ist_tz).strftime("%Y-%m-%d")
            by_day.setdefault(d_str, []).append((o or c, h, l, c, v or 0))

        days = sorted(by_day.keys())
        today_bars = by_day[days[-1]] if days else []
        prev_bars = by_day[days[-2]] if len(days) >= 2 else today_bars
        first_bar_close = by_day[days[0]][0][3] if days and by_day[days[0]] else prev
        chg_5d = ((price - first_bar_close) / first_bar_close * 100) if first_bar_close else 0.0

        pdh = max(b[1] for b in prev_bars) if prev_bars else high
        pdl = min(b[2] for b in prev_bars) if prev_bars else low

        valid = [(c, v) for _, _, _, c, v in today_bars if v > 0]
        vwap = sum(c * v for c, v in valid) / max(1.0, sum(v for _, v in valid)) if valid else price
        past_vols = [b[4] for d in days[:-1] for b in by_day[d] if b[4] > 0]
        avg_v = sum(past_vols) / max(1, len(past_vols)) if past_vols else 1.0
        cur_v = sum(b[4] for b in today_bars) / max(1, len(today_bars))
        rvol = (cur_v / avg_v) if avg_v > 0 else 1.0

        near_high = ((high - price) / high * 100) if high > 0 else 5.0
        near_low = ((price - low) / low * 100) if low > 0 else 5.0
        above_vwap = price >= vwap

        # Stop-Loss Hunt (Liquidity Sweep) Detector
        sl_hunt = None
        if low <= pdl * 1.0015 and price > pdl * 1.001 and (above_vwap or rvol >= 1.1):
            sl_hunt = "HUNT_BUY"
        elif high >= pdh * 0.9985 and price < pdh * 0.999 and (not above_vwap or rvol >= 1.1):
            sl_hunt = "HUNT_SELL"

        # Smart Money (Big Money) Flow Tag
        smart_money = "NEUTRAL"
        if rvol >= 1.35 and chg > 0.4 and above_vwap:
            smart_money = "INFLOW"
        elif rvol >= 1.35 and chg < -0.4 and not above_vwap:
            smart_money = "OUTFLOW"

        # Bullish Score (0-100)
        bull_score = 0
        if chg > 0:
            bull_score += min(35, int(chg * 14))
        if above_vwap:
            bull_score += 25
        if near_high < 0.7:
            bull_score += 25
        elif near_high < 1.5:
            bull_score += 12
        if rvol >= 1.3:
            bull_score += 15
        elif rvol >= 1.0:
            bull_score += 8

        # Bearish Score (0-100)
        bear_score = 0
        if chg < 0:
            bear_score += min(35, int(abs(chg) * 16))
        if not above_vwap:
            bear_score += 25
        if near_low < 0.7:
            bear_score += 25
        elif near_low < 1.5:
            bear_score += 12
        if rvol >= 1.3:
            bear_score += 15
        elif rvol >= 1.0:
            bear_score += 8

        # Technical Entry / SL / Target reference levels
        bull_sl = round(max(low, min(vwap, price * 0.992)), 2)
        if bull_sl >= price:
            bull_sl = round(price * 0.993, 2)
        bull_risk = max(price * 0.004, price - bull_sl)
        bull_t1 = round(price + bull_risk * 1.5, 2)
        bull_t2 = round(price + bull_risk * 2.5, 2)

        bear_sl = round(min(high, max(vwap, price * 1.008)), 2)
        if bear_sl <= price:
            bear_sl = round(price * 1.007, 2)
        bear_risk = max(price * 0.004, bear_sl - price)
        bear_t1 = round(price - bear_risk * 1.5, 2)
        bear_t2 = round(price - bear_risk * 2.5, 2)

        # 1-2 Day Swing / BTST Score (0-100)
        swing_score = 0
        if chg >= 0.8:
            swing_score += min(30, int(chg * 10))
        if chg_5d > 0:
            swing_score += min(20, int(chg_5d * 4))
        if above_vwap:
            swing_score += 20
        if near_high < 0.9:
            swing_score += 15
        if rvol >= 1.2:
            swing_score += 15
        if sl_hunt == "HUNT_BUY":
            swing_score += 15

        swing_sl = round(min(low, price * 0.975), 2)
        swing_t1 = round(price * 1.04, 2)
        swing_t2 = round(price * 1.075, 2)

        return {
            "name": name, "full_name": full_name, "sector": sector,
            "price": round(price, 2), "chg": round(chg, 2), "chg_5d": round(chg_5d, 2),
            "high": round(high, 2), "low": round(low, 2),
            "pdh": round(pdh, 2), "pdl": round(pdl, 2),
            "vwap": round(vwap, 2), "above_vwap": above_vwap,
            "rvol": round(rvol, 2), "turnover_cr": round(turnover_cr, 1),
            "sl_hunt": sl_hunt, "smart_money": smart_money,
            "bull_score": min(100, bull_score), "bear_score": min(100, bear_score),
            "swing_score": min(100, swing_score),
            "bull_sl": bull_sl, "bull_t1": bull_t1, "bull_t2": bull_t2,
            "bear_sl": bear_sl, "bear_t1": bear_t1, "bear_t2": bear_t2,
            "swing_sl": swing_sl, "swing_t1": swing_t1, "swing_t2": swing_t2,
            "ok": True
        }
    except Exception as e:
        return {"name": name, "sector": sector, "ok": False, "err": str(e)}


def update_logs(stocks):
    today = now_ist().strftime("%Y-%m-%d")
    now_str = now_ist().strftime("%H:%M")
    price_map = {s["name"]: s["price"] for s in stocks}
    rows = []
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))

    logged_today = {(r["name"], r.get("side", "BULL")) for r in rows if r["date"] == today}

    for r in rows:
        if r["date"] == today and r["name"] in price_map:
            cur = price_map[r["name"]]
            side = r.get("side", "BULL")
            r["latest_price"] = cur
            r["max_price"] = max(r.get("max_price", r["entry_price"]), cur)
            r["min_price"] = min(r.get("min_price", r["entry_price"]), cur)
            if side == "BULL":
                ret = ((cur - r["entry_price"]) / r["entry_price"]) * 100
                best = ((r["max_price"] - r["entry_price"]) / r["entry_price"]) * 100
            else:
                ret = ((r["entry_price"] - cur) / r["entry_price"]) * 100
                best = ((r["entry_price"] - r["min_price"]) / r["entry_price"]) * 100
            r["ret_pct"] = round(ret, 2)
            r["max_ret_pct"] = round(best, 2)
            r["outcome"] = "HIT (+0.5%+)" if best >= 0.5 else ("MISS (-0.5%)" if ret <= -0.5 else "OPEN")
            r["updated_at"] = now_str

    for s in stocks:
        if s["bull_score"] >= 70 and (s["name"], "BULL") not in logged_today:
            rows.append({
                "date": today, "time": now_str, "side": "BULL",
                "name": s["name"], "sector": s["sector"],
                "entry_price": s["price"], "score": s["bull_score"],
                "rvol": s["rvol"], "vwap": s["vwap"],
                "latest_price": s["price"], "max_price": s["price"], "min_price": s["price"],
                "ret_pct": 0.0, "max_ret_pct": 0.0, "outcome": "OPEN", "updated_at": now_str,
            })
            logged_today.add((s["name"], "BULL"))
        if s["bear_score"] >= 70 and (s["name"], "BEAR") not in logged_today:
            rows.append({
                "date": today, "time": now_str, "side": "BEAR",
                "name": s["name"], "sector": s["sector"],
                "entry_price": s["price"], "score": s["bear_score"],
                "rvol": s["rvol"], "vwap": s["vwap"],
                "latest_price": s["price"], "max_price": s["price"], "min_price": s["price"],
                "ret_pct": 0.0, "max_ret_pct": 0.0, "outcome": "OPEN", "updated_at": now_str,
            })
            logged_today.add((s["name"], "BEAR"))

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def run_scan():
    global LATEST_DATA
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        idx_res = [x for x in ex.map(fetch_symbol, INDICES) if x.get("ok")]
        stk_res = [x for x in ex.map(fetch_symbol, STOCKS) if x.get("ok")]

    main_indices = idx_res[:3]
    sector_indices = sorted(idx_res[3:], key=lambda x: -x["chg"])

    sec_flow = {}
    for s in stk_res:
        sec = s["sector"]
        if sec not in sec_flow:
            sec_flow[sec] = {"sector": sec, "turnover_cr": 0.0, "avg_chg": 0.0, "avg_5d": 0.0, "cnt": 0}
        sec_flow[sec]["turnover_cr"] += s["turnover_cr"]
        sec_flow[sec]["avg_chg"] += s["chg"]
        sec_flow[sec]["avg_5d"] += s.get("chg_5d", 0.0)
        sec_flow[sec]["cnt"] += 1
    liquidity = sorted([
        {
            "sector": k,
            "turnover_cr": round(v["turnover_cr"], 1),
            "avg_chg": round(v["avg_chg"] / max(1, v["cnt"]), 2),
            "avg_5d": round(v["avg_5d"] / max(1, v["cnt"]), 2),
        }
        for k, v in sec_flow.items()
    ], key=lambda x: -x["turnover_cr"])

    sector_rotation = []
    for x in liquidity:
        c1, c5 = x["avg_chg"], x["avg_5d"]
        quad = "LEADING" if (c1 >= 0 and c5 >= 0) else ("IMPROVING" if (c1 >= 0 and c5 < 0) else ("WEAKENING" if (c1 < 0 and c5 >= 0) else "LAGGING"))
        sector_rotation.append({**x, "quad": quad})
    sector_rotation.sort(key=lambda x: -x["avg_chg"])

    nifty_weights = {
        "HDFCBANK": 12.1, "ICICIBANK": 8.6, "RELIANCE": 8.3, "BHARTIARTL": 4.8,
        "INFY": 4.7, "LT": 4.3, "TCS": 4.1, "ITC": 3.8, "SBIN": 3.3,
        "AXISBANK": 3.2, "KOTAKBANK": 2.7, "M&M": 2.6, "BAJFINANCE": 2.4,
        "HINDUNILVR": 2.1, "SUNPHARMA": 1.9, "MARUTI": 1.7, "NTPC": 1.6,
        "TATAMOTORS": 1.5, "ULTRACEMCO": 1.3, "POWERGRID": 1.3,
    }
    contrib = []
    for s in stk_res:
        w = nifty_weights.get(s["name"])
        if w:
            pts = round((s["chg"] * w * 2.5), 2)
            contrib.append({"name": s["name"], "weight": w, "chg": s["chg"], "pts": pts, "price": s["price"]})
    contrib.sort(key=lambda x: -x["pts"])

    bull_stocks = sorted([s for s in stk_res if s["chg"] >= 0], key=lambda x: (-x["bull_score"], -x["chg"]))
    bear_stocks = sorted([s for s in stk_res if s["chg"] < 0], key=lambda x: (-x["bear_score"], x["chg"]))
    sl_hunt_stocks = sorted([s for s in stk_res if s.get("sl_hunt")], key=lambda x: (-x["rvol"], -max(x["bull_score"], x["bear_score"])))
    swing_stocks = sorted([s for s in stk_res if s.get("swing_score", 0) >= 60], key=lambda x: (-x["swing_score"], -x["rvol"]))

    logs = update_logs(stk_res)
    bull_cnt = sum(1 for s in stk_res if s["chg"] > 0)
    breadth = int(round((bull_cnt / max(1, len(stk_res))) * 100))

    nifty_chg = main_indices[0]["chg"] if main_indices else 0.0
    if nifty_chg >= 0.35 and breadth >= 55:
        market_bias = "BULLISH (Tezi)"
    elif nifty_chg <= -0.35 and breadth <= 45:
        market_bias = "BEARISH (Mandi)"
    else:
        market_bias = "SIDEWAYS / MIXED"

    top_sector = sector_indices[0]["name"] if sector_indices else (liquidity[0]["sector"] if liquidity else "-")
    top_money_sector = liquidity[0]["sector"] if liquidity else "-"

    data = {
        "updated_at": now_ist().strftime("%d %b, %I:%M:%S %p"),
        "breadth_pct": breadth,
        "market_summary": {
            "bias": market_bias,
            "nifty_chg": nifty_chg,
            "top_sector": top_sector,
            "top_sector_chg": sector_indices[0]["chg"] if sector_indices else 0.0,
            "big_money_sector": top_money_sector,
            "big_money_cr": liquidity[0]["turnover_cr"] if liquidity else 0.0,
        },
        "main_indices": main_indices,
        "sector_indices": sector_indices,
        "liquidity": liquidity,
        "sector_rotation": sector_rotation,
        "index_contributors": contrib,
        "all_stocks": sorted(stk_res, key=lambda x: -x["chg"]),
        "sl_hunt_stocks": sl_hunt_stocks,
        "swing_stocks": swing_stocks[:15],
        "bull_stocks": bull_stocks[:15],
        "bear_stocks": bear_stocks[:15],
        "logs": logs[-50:][::-1],
    }
    with LOCK:
        LATEST_DATA = data
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def bg_loop():
    while True:
        try:
            run_scan()
        except Exception:
            pass
        time.sleep(60)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIR, **kwargs)

    def do_GET(self):
        if self.path.startswith("/api/scan"):
            with LOCK:
                data = LATEST_DATA
            if data is None or "refresh=1" in self.path:
                data = run_scan()
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/log":
            body = open(LOG_PATH, "rb").read() if os.path.exists(LOG_PATH) else b""
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="history_log.jsonl"')
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    import sys
    if "--once" in sys.argv:
        run_scan()
        print("Scan saved to latest_scan.json", flush=True)
        sys.exit(0)
    run_scan()
    threading.Thread(target=bg_loop, daemon=True).start()
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", 8080), Handler) as httpd:
        print("Serving private Intraday Mojo Pro v2 on http://127.0.0.1:8080", flush=True)
        httpd.serve_forever()
