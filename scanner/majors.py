#!/usr/bin/env python3
"""Paper strategies on established Solana coins (deep markets, so one wallet cannot drain the pool). Added Dec 23 2026.

Prices come from Binance: closed 4-hour candles give the signal, 5-minute candles price the sells. Every trade pays 1% in
costs, and a stop fills 1% under its price. Rules were chosen by replaying 2024-2025 and then checked on 2026: of about 7,000
rule sets only buying hard crashes stayed green in both, and only by a little, so these are tests, not winners.
Trades live in books["majors"] and are shown by summary.py. No keys, no real orders.
"""
import json, time, urllib.request

SPOT = "SOL BONK WIF BOME JUP JTO PYTH RAY ORCA PENGU TRUMP ACT PUMP KMNO TNSR W IO RENDER LAYER ME FIDA AIXBT MET ZBT AVA TURBO".split()
FUT = "POPCAT FARTCOIN MOODENG GOAT CHILLGUY GRIFFAIN MELANIA MEW ZEREBRO ARC SWARMS DRIFT GRASS SONIC PIPPIN USELESS BAN WEN".split()
COINS = {**{c: "https://api.binance.com/api/v3/klines" for c in SPOT}, **{c: "https://fapi.binance.com/fapi/v1/klines" for c in FUT}}
H4, M5 = 4 * 3600, 300
COST, STOP_SLIP = 0.01, 0.01
MIN_VOL = 1e5        # average dollars traded per 4 hours over the last 7 days
MAX_LATE_S = 3600    # a signal older than this is skipped: the replay bought right after the candle closed
SIZE, MAX_OPEN = 50, 10
RULES = {
    "crash_day": dict(label="v4 Crash bounce, 1 day", bars=6, drop=-0.25, stop=0.75, tp=1.20, days=3,
                      desc="Well-known Solana coins (BONK, WIF, JUP and about 40 more) that fell 25% or more in 24 hours. Buy at once. Sell all at +20%, stop 25%, out after 3 days. "
                           "Prices from Binance, 1% costs. Replay: +4.0% a trade in 2024-25 (172 trades), +1.0% in 2026 (75 trades). Nearby settings were weaker, so this may not last."),
    "crash_3day": dict(label="v4 Crash bounce, 3 days", bars=18, drop=-0.40, stop=0.75, tp=1.20, days=3,
                       desc="The same well-known coins after a fall of 40% or more in 3 days. Buy at once. Sell all at +20%, stop 25%, out after 3 days. "
                            "Prices from Binance, 1% costs. Replay: +7.4% a trade in 2024-25 (100 trades), only +0.2% in 2026 (39 trades)."),
}

# Stopped Dec 23 2026: both failed the deep test (research/deeptest). Open trades finish, no new ones. Remove a key to restart it.
RETIRED = {"crash_day", "crash_3day"}


def klines(coin, interval, **q):
    u = f"{COINS[coin]}?symbol={coin}USDT&interval={interval}" + "".join(f"&{k}={v}" for k, v in q.items())
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "flip-scanner/1.0"}), timeout=15))
    return [[int(x[0]) / 1000, *map(float, x[1:5]), float(x[7])] for x in d]  # start, open, high, low, close, dollars traded


def signal(bars, r):
    """bars: closed 4-hour candles, oldest first."""
    if len(bars) < 42:
        return False
    return bars[-1][4] / bars[-1 - r["bars"]][4] - 1 < r["drop"] and sum(b[5] for b in bars[-42:]) / 42 > MIN_VOL


def exit_of(bars, entry, t0, r):
    """First exit after the buy, or None. A candle that touches both the stop and the target counts as a stop."""
    stop, end = entry * r["stop"], t0 + r["days"] * 86400
    for i, (t, o, h, l, c, _) in enumerate(bars):
        if t >= end:
            return o / entry, t, "Time stop"
        if l <= stop:
            return (min(o, stop) if i else stop) * (1 - STOP_SLIP) / entry, t, "Stop hit"
        if h >= entry * r["tp"]:
            return r["tp"], t, "Target hit"
    return None


def step(books, say=print, now=None):
    """Called every cycle: re-checks open trades every 5 minutes, looks for signals once per closed 4-hour candle."""
    now = now or time.time()
    m = books.setdefault("majors", {"trades": [], "bar": 0, "checked": 0})
    if now - m["checked"] >= M5:
        m["checked"] = now
        for t in m["trades"]:
            if t.get("exit"):
                continue
            try:
                # start with the first full 5-minute candle after the buy
                bars = klines(t["coin"], "5m", startTime=int((t["entryT"] // M5 + 1) * M5 * 1000), limit=1000)
            except Exception as e:
                say(f"majors: {t['coin']} re-check failed ({e})")
                continue
            r = exit_of(bars, t["entry"], t["entryT"], RULES[t["book"]])
            if r:
                t.update(mult=r[0], exit=int(r[1]), outcome=r[2])
                say(f"majors: {t['coin']} {t['book']} closed, {r[2]}, {(r[0] - 1 - COST) * 100:+.1f}%")
    if not set(RULES) - RETIRED:
        return
    bar = now // H4 * H4  # the candle that just closed ended here
    if m["bar"] == bar or now - bar < 5:
        return
    if now - bar > MAX_LATE_S:
        m["bar"] = bar
        return
    failed = 0
    for coin in COINS:
        try:
            k = klines(coin, "4h", limit=60)
        except Exception:
            failed += 1
            continue
        done, price = [b for b in k if b[0] + H4 <= bar], k[-1][4]
        if not done or done[-1][0] + H4 != bar or k[-1][0] != bar:
            continue  # no fresh candle: the coin stopped trading
        for name, r in RULES.items():
            if name in RETIRED:
                continue
            live = [t for t in m["trades"] if t["book"] == name and not t.get("exit")]
            if signal(done, r) and len(live) < MAX_OPEN and coin not in {t["coin"] for t in live}:
                m["trades"].append(dict(book=name, coin=coin, entry=price, entryT=now, size=SIZE))
                say(f"majors: {name} buys {coin} at {price}")
        time.sleep(0.1)
    if failed < len(COINS) / 2:
        m["bar"] = bar  # otherwise try again next cycle
    say(f"majors: {len(COINS) - failed} of {len(COINS)} coins read, {sum(1 for t in m['trades'] if not t.get('exit'))} trades open")


def summary(books):
    out = []
    for name, r in RULES.items():
        ts = [t for t in books.get("majors", {}).get("trades", []) if t["book"] == name]
        done = sorted((t for t in ts if t.get("exit")), key=lambda t: t["exit"])
        pay = lambda t: round(t["size"] * (t["mult"] - 1 - COST), 2)
        link = lambda c: f"https://www.binance.com/en/trade/{c}_USDT" if c in SPOT else f"https://www.binance.com/en/futures/{c}USDT"
        out.append(dict(key=name, label=r["label"], rules=r["desc"], size=SIZE, real=True, stopped=name in RETIRED, open=len(ts) - len(done), missed=0, late=0, broken=0,
                        trades=[[t["exit"], pay(t)] for t in done],
                        recent=[dict(s=t["coin"], u=link(t["coin"]), t=t["exit"], p=pay(t), o=t["outcome"]) for t in done[-10:][::-1]]))
    return out
