#!/usr/bin/env python3
"""Flip Scanner, fast loop (netcup VPS, every ~90 seconds, since Oct 6 2026).

The GitHub scan runs every 30 minutes and takes 10-15 minutes, so a coin was paper-bought up to 45 minutes
after it passed, mostly after its run (Oct 6 2026: the average paper buy sat 44% under the 6-hour high).
This loop reads only the short lists, checks coins it has not seen, and paper-buys at the minute it checks.

Writes (committed and pushed to the repo, the page reads them from GitHub Pages):
  data/fast.json   the coins found in the last hours, same shape as latest.json
  data/books.json  the playbooks: 7 complete bot setups paper-traded side by side (scanner/playbooks.py)
  data/track.json  the paper portfolio (the GitHub scan no longer touches it: --no-track)
State outside the repo (--state): seen.json, which coins were checked when.

Usage: python3 scanner/fast.py [--loop] [--once] [--no-git] [--state /var/lib/flip-scanner] [--out data]
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan as S  # noqa: E402
import playbooks as PB  # noqa: E402
import majors as MJ  # noqa: E402
import summary as SUM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S.PAUSE = 5              # GeckoTerminal says 30 calls a minute, but 3.5 s still drew "slow down" (30 s lost each); 5 s is faster overall
S.CONTROL_PER_RUN = 2    # the control group grows slowly here, a cycle is short
S.CONTROL_OPEN_MAX = 60
S.CHECK_BUDGET_S = 300
CYCLE_S = 90
MAX_NEW_PER_CYCLE = 6
RECHECK_S = 3600         # a coin that did not pass is looked at again after an hour (it may pass once it is older)
CHECK_EVERY_S = 900      # open paper positions are re-checked every 15 minutes
KEEP_PASSED_H, KEEP_FAILED_H = 6, 2
FAST_SOURCES = ["fresh", "curve", "pumpfun", "survivors", "movers", "small"]
MAX_PER_SOURCE = {"curve": 4}  # Robinhood stays with the GitHub scan (slow chain, no limit orders)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, separators=(",", ":"))
    os.replace(tmp, path)


def code_hash():
    h = hashlib.sha256()
    for name in sorted(os.listdir(os.path.dirname(os.path.abspath(__file__)))):
        if name.endswith(".py"):
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


# ---------- the survivors list: slow coins, read every 10 minutes and reused between ----------
SURV_EVERY_S = 600
SURV = {"t": 0.0, "pools": []}


def tracked_survivor_pools(track):
    """Coins we already tracked when they were fresh and that are 6-48h old now (Nov 22 2026). GeckoTerminal's busiest and
    volume pages filled up with bot pools (empty pool, millions in fake volume), so real survivors fell off them: on Nov 22
    only 1 of 83 pools of the right age passed. DexScreener (30 coins per call, its own rate limit) throws out the dead ones
    first; only the few left cost a GeckoTerminal call (30 pools per call), so they come back in the usual pool format."""
    now = time.time()
    toks = set()
    for t in (track or {}).values():
        if t.get("chain") != "solana" or not t.get("logged"):
            continue
        try:
            first = datetime.fromisoformat(t["logged"].replace("Z", "+00:00")).timestamp() - (t.get("features") or {}).get("firstSeenAgeH", 0) * 3600
        except Exception:
            continue
        if 5 * 3600 <= now - first <= 49 * 3600:
            toks.add(t["token"])
    toks = sorted(toks)
    pairs = []
    for i in range(0, len(toks), 30):
        try:
            for p in S.get(f"https://api.dexscreener.com/tokens/v1/solana/{','.join(toks[i:i + 30])}") or []:
                if p.get("dexId") != "pumpswap" or (p.get("baseToken") or {}).get("address") not in toks:
                    continue
                age = (now - (p.get("pairCreatedAt") or 0) / 1000) / 3600
                tx = (p.get("txns") or {}).get("h24") or {}
                ch = p.get("priceChange") or {}
                # loose version of the lane rules; prefilter() applies the exact ones on GeckoTerminal's numbers
                if 5.5 <= age <= 48.5 and ((p.get("liquidity") or {}).get("usd") or 0) >= 9000 and (tx.get("sells") or 0) >= 80 \
                        and (ch.get("h1") or 0) >= -12 and (ch.get("h24") or 0) >= -55:
                    pairs.append(p["pairAddress"])
        except Exception as e:
            S.say(f"survivors from tracked coins: DexScreener failed ({e})")
        time.sleep(0.3)
    pools = []
    pairs = sorted(set(pairs))
    for i in range(0, len(pairs), 30):
        try:
            pools += S.get_slow(f"{S.GT}/solana/pools/multi/{','.join(pairs[i:i + 30])}").get("data") or []
        except Exception as e:
            S.say(f"survivors from tracked coins: GeckoTerminal failed ({e})")
        time.sleep(S.PAUSE)
    S.say(f"survivors from tracked coins: {len(toks)} coins 6-48h old, {len(pairs)} look alive, {len(pools)} pools read")
    return pools


def survivor_pools(track=None):
    """PumpSwap pools that are busy or trending today, plus our own tracked coins that are 6-48h old now: the candidates
    for the survivors lane."""
    if time.time() - SURV["t"] < SURV_EVERY_S and SURV["pools"]:
        return SURV["pools"]
    feeds = [(f"busiest PumpSwap p{p}", f"{S.GT}/solana/dexes/pumpswap/pools?sort=h24_tx_count_desc&page={p}") for p in (1, 2, 3, 4)]
    feeds += [(f"volume PumpSwap p{p}", f"{S.GT}/solana/dexes/pumpswap/pools?sort=h24_volume_usd_desc&page={p}") for p in (1, 2)]
    feeds += [("trending 6h", f"{S.GT}/solana/trending_pools?duration=6h&page=1"), ("trending 24h", f"{S.GT}/solana/trending_pools?duration=24h&page=1")]
    pools = {}
    for name, url in feeds:
        try:
            for p in S.get_slow(url).get("data") or []:
                if p.get("attributes", {}).get("pool_created_at") and p["relationships"]["dex"]["data"]["id"] == "pumpswap":
                    pools.setdefault(p["id"], p)
        except Exception as e:
            S.say(f"survivors list {name} failed ({e})")
        time.sleep(S.PAUSE)
    try:
        for p in tracked_survivor_pools(track):
            if p.get("attributes", {}).get("pool_created_at") and p["relationships"]["dex"]["data"]["id"] == "pumpswap":
                pools.setdefault(p["id"], p)
    except Exception as e:
        S.say(f"survivors from tracked coins failed ({e})")
    if pools:
        SURV["t"], SURV["pools"] = time.time(), list(pools.values())
        S.say(f"survivors list refreshed: {len(pools)} PumpSwap pools")
    return SURV["pools"]


# ---------- the curve list: coins still on the pump.fun bonding curve, 30-80% full ----------
def curve_coins():
    """pump.fun's recently traded coins that have not graduated, 30-80% full and at least 10 minutes old.
    Returns {mint: {coin, progress, ageH}} and their curve "pools" in GeckoTerminal's shape (the pool address is the curve)."""
    cands, now = {}, time.time() * 1000
    for page in (1, 2):
        try:
            d = S.get_slow(f"{S.PF}/coins?offset={(page - 1) * 50}&limit=50&sort=last_trade_timestamp&order=DESC&includeNsfw=false&complete=false")
        except Exception as e:
            S.say(f"curve list page {page} failed ({e})")
            break
        for c in d if isinstance(d, list) else []:
            prog, age_h = S.curve_progress(c), (now - (c.get("created_timestamp") or now)) / 3.6e6
            if 0.30 <= prog <= 0.80 and age_h >= 10 / 60 and c.get("bonding_curve") and not c.get("complete"):
                cands[c["mint"]] = dict(coin=c, progress=prog, ageH=age_h)
        time.sleep(S.PAUSE)
    pools, addrs = [], [v["coin"]["bonding_curve"] for v in cands.values()]
    for i in range(0, len(addrs), 30):
        try:
            pools += S.pools_multi("solana", addrs[i:i + 30], max_fallback=0)  # curves are unknown to DexPaprika
        except Exception as e:
            S.say(f"curve pools lookup failed ({e})")
        time.sleep(S.PAUSE)
    return cands, pools


def check_curve(k, info):
    """The normal safety check on a curve coin. DexScreener shows no pool money for the curve, so the real SOL
    in the curve stands in for it (a tiny pool is a warning, not a fail)."""
    p = S.find_pair(k["token"], "solana")
    if not p or p.get("dexId") != "pumpfun":
        return None  # graduated or gone since the list was read
    native = S.num(p.get("priceNative"))
    sol_usd = S.num(p.get("priceUsd")) / native if native else 0
    p["liquidity"] = {"usd": (info["coin"].get("real_sol_reserves") or 0) / 1e9 * sol_usd}
    c = check_one(k, S.SOURCES["curve"], pair=p)
    if c:
        pct = round(info["progress"] * 100)
        c["curveProgress"] = pct
        c["warns"].insert(0, f"Still on the pump.fun curve, {pct}% full: {S.curve_ratio(info['progress'], 1.0):.1f}x to graduation "
                             f"(about 411 SOL market cap). No pool yet, Jupiter limit orders may not work here")
    return c


# ---------- meta bursts (Rainer, Oct 17 2026) ----------
# When a famous tweet lands, bots create 5-30 coins with the same name within minutes. That burst on pump.fun's own
# newest-coins list IS the signal (no X feed needed, and it shows 1-3 minutes after the tweet). Each cycle reads the
# newest 100 coins, keeps 3 hours of them, groups by name and reports a burst when 4+ coins by 3+ creators share a
# new name within 15 minutes. Two coins get a card: the first one created and the one with the most buyers so far.
# Two playbooks trade them ("Meta burst: first coin" / "...: most buyers"); they never enter the main portfolio.
# A dry run on Oct 17 found about 6 bursts of 3+ per 7 minutes (bots copy any coin that gets early buys), so the bar is 4 copies
# by 3 creators and at most 2 new bursts per cycle (biggest first), or the lane would eat the whole cycle in API calls.
META_WINDOW_S, META_MIN_COPIES, META_MIN_CREATORS, META_MAX_PER_CYCLE = 15 * 60, 4, 3, 2
META_KEEP_S, META_MAX_FIRST_AGE_S, META_PAGES = 3 * 3600, 90 * 60, 2
META_STOP = {"test", "pump", "pumpfun", "sol", "solana", "coin", "token", "meme", "ai", "cat", "dog", "moon", "pepe", "doge",
             "bonk", "wif", "trump", "elon", "baby", "mini", "chad", "inu", "shib", "shiba", "usdc", "btc", "eth", "fun", "gm",
             "lol", "wtf", "xxx", "sex", "porn", "nsfw", "new", "the", "of", "to", "and", "on", "in", "for", "with", "my", "your"}


def meta_key(name, sym):
    """One key per idea: lower case, no $ or punctuation, common fillers dropped. Empty when too generic to mean anything."""
    def norm(x):
        x = re.sub(r"[^a-z0-9 ]", " ", (x or "").lower().replace("$", ""))
        words = [w for w in x.split() if w not in META_STOP]
        return "".join(words)
    k = norm(name)
    if len(k) < 3 or k.isdigit():
        k = norm(sym)
    return k if len(k) >= 3 and not k.isdigit() else ""


def meta_scan(state):
    """Reads pump.fun's newest coins, keeps 3 hours of them in state["meta"]["coins"], returns the current bursts."""
    m = state.setdefault("meta", {"coins": {}, "done": {}})
    now = time.time()
    for page in range(1, META_PAGES + 1):
        try:
            d = S.get_slow(f"{S.PF}/coins?offset={(page - 1) * 50}&limit=50&sort=created_timestamp&order=DESC&includeNsfw=false")
        except Exception as e:
            S.say(f"meta list page {page} failed ({e})")
            break
        for c in d if isinstance(d, list) else []:
            if not c.get("mint") or not c.get("created_timestamp"):
                continue
            m["coins"].setdefault(c["mint"], dict(n=c.get("name") or "", s=c.get("symbol") or "", c=c["created_timestamp"] / 1000,
                                                  cr=c.get("creator") or "", bc=c.get("bonding_curve") or "", k=meta_key(c.get("name"), c.get("symbol"))))
            coin = m["coins"][c["mint"]]
            coin["done"] = bool(c.get("complete"))
            coin["pool"] = c.get("pump_swap_pool") or c.get("pool_address") or ""
            coin["rs"] = (c.get("real_sol_reserves") or 0) / 1e9  # real SOL in the curve = the "pool money" of a curve coin
        time.sleep(S.PAUSE)
    m["coins"] = {k: v for k, v in m["coins"].items() if v["c"] > now - META_KEEP_S}
    m["done"] = {k: v for k, v in m["done"].items() if v > now - META_KEEP_S}
    m.setdefault("tries", {})
    groups = {}
    for mint, v in m["coins"].items():
        if v["k"]:
            groups.setdefault(v["k"], []).append((v["c"], mint))
    bursts = {}
    for k, items in groups.items():
        items.sort()
        if len(items) < META_MIN_COPIES:
            continue
        # 3+ copies inside one 15-minute window
        ok = any(items[i + META_MIN_COPIES - 1][0] - items[i][0] <= META_WINDOW_S for i in range(len(items) - META_MIN_COPIES + 1))
        creators = {m["coins"][mint]["cr"] for _, mint in items}
        if not ok or len(creators) < META_MIN_CREATORS:
            continue
        first_t, first_mint = items[0]
        bursts[k] = dict(key=k, name=m["coins"][first_mint]["n"] or m["coins"][first_mint]["s"], count=len(items), creators=len(creators),
                         firstAt=first_t, firstMint=first_mint, mints=[mint for _, mint in items])
    m["tries"] = {k: v for k, v in m["tries"].items() if k in bursts}
    return bursts


def meta_lane(state, now):
    """Cards for new bursts: the first coin created and the coin with the most buyers (one card when they are the same)."""
    try:
        bursts = meta_scan(state)
    except Exception as e:
        S.say(f"meta scan failed ({e})")
        return [], 0
    m = state["meta"]
    cards, taken = [], 0
    for k, b in sorted(bursts.items(), key=lambda kv: (-kv[1]["count"], -kv[1]["firstAt"])):
        # DexScreener lists a new coin 1-3 minutes after its first trade, so a burst gets up to 4 cycles to produce a card
        if k in m["done"] or m["tries"].get(k, 0) >= 4 or time.time() - b["firstAt"] > META_MAX_FIRST_AGE_S:
            continue
        if taken >= META_MAX_PER_CYCLE:
            break
        taken += 1
        m["tries"][k] = m["tries"].get(k, 0) + 1
        made = 0
        S.say(f"meta burst: \"{b['name']}\" x{b['count']} by {b['creators']} creators, first {max(0, (time.time() - b['firstAt']) / 60):.0f} min ago")
        coins = {mint: m["coins"][mint] for mint in b["mints"][:30]}
        traction = {}
        try:
            time.sleep(S.PAUSE)
            for p in S.get_slow(f"https://api.dexscreener.com/tokens/v1/solana/{','.join(coins)}") or []:
                mint = (p.get("baseToken") or {}).get("address")
                if mint not in coins:
                    continue
                tx1 = (p.get("txns") or {}).get("h1") or {}
                tx24 = (p.get("txns") or {}).get("h24") or {}
                cur = traction.get(mint)
                if cur and cur["liq"] >= ((p.get("liquidity") or {}).get("usd") or 0):
                    continue  # keep the deepest pair per coin
                traction[mint] = dict(buys=tx1.get("buys") or 0, buys24=tx24.get("buys") or 0, vol24=S.num((p.get("volume") or {}).get("h24")),
                                      liq=(p.get("liquidity") or {}).get("usd") or 0, pair=p)
        except Exception as e:
            S.say(f"meta traction lookup failed ({e})")
        leader = max(traction, key=lambda x: traction[x]["buys"]) if traction else b["firstMint"]
        picks = [b["firstMint"]] + ([leader] if leader != b["firstMint"] else [])
        for mint in picks:
            v, t = coins.get(mint) or m["coins"].get(mint) or {}, traction.get(mint) or {}
            t_now = time.time()
            k_ = dict(token=mint, symbol=v.get("s") or "?", liq=t.get("liq") or 0, vol24=t.get("vol24") or 0, ageH=(t_now - v.get("c", t_now)) / 3600,
                      tpb=None, buyers24=0)
            try:
                p = (t.get("pair") if t.get("pair") and t["pair"].get("priceUsd") else None) or S.find_pair(mint, "solana")
                if not p:
                    S.say(f"meta {k_['symbol']}: not on DexScreener yet, skipped")
                    continue
                if p.get("dexId") == "pumpfun":  # still on the curve: real SOL in the curve stands in for the pool
                    native, usd = S.num(p.get("priceNative")), S.num(p.get("priceUsd"))
                    sol_usd = usd / native if native and usd else 0
                    t["liq"] = round((v.get("rs") or 0) * sol_usd)
                    k_["liq"] = t["liq"]
                    # DexScreener does not show how full the curve is; graduation is about 411 SOL of market cap, so the
                    # market cap in SOL gives a rough "about N% full" for the card badge.
                    if not usd:
                        S.say(f"meta {k_['symbol']}: no dollar price yet, skipped")
                        continue
                    c = check_one(k_, S.SOURCES["curve"], pair=dict(p, liquidity={"usd": t.get("liq") or 0}, marketCap=p.get("marketCap") or p.get("fdv") or 0))
                    if c:
                        c["curveProgress"] = max(1, min(99, round((c.get("mc") or 0) / (411 * sol_usd) * 100))) if sol_usd else 1
                        c["warns"].insert(0, f"Still on the pump.fun curve, about {c['curveProgress']}% full. No pool yet, Jupiter limit orders may not work here")
                else:
                    c = check_one(k_, S.SOURCES["pumpfun"], pair=p)
            except Exception as e:
                import traceback
                S.say(f"meta {k_['symbol']}: check failed ({e}) at {traceback.extract_tb(e.__traceback__)[-1].name}:{traceback.extract_tb(e.__traceback__)[-1].lineno}")
                c = None
            time.sleep(1)
            if not c:
                continue
            c["fast"], c["firstSeenAgeH"], c["checkedAt"] = True, round(k_["ageH"], 2), now_iso()
            c["meta"] = dict(name=b["name"], key=k, count=b["count"], creators=b["creators"], firstAt=datetime.fromtimestamp(b["firstAt"], timezone.utc).isoformat(),
                             minutesSinceFirst=max(0, round((t_now - b["firstAt"]) / 60)), isFirst=mint == b["firstMint"], isLeader=mint == leader,
                             leaderBuys=(traction.get(leader) or {}).get("buys"), myBuys=t.get("buys"))
            if S.is_pass(c):
                S.add_info(c, S.SOURCES["pumpfun"])
                time.sleep(S.PAUSE)
                S.add_big_trades(c, S.SOURCES["pumpfun"])
                if S.is_pass(c):
                    time.sleep(S.PAUSE)
                    S.add_levels(c, S.SOURCES["pumpfun"], 50)
                if c["verdict"] == "PASS" and c["warns"]:
                    c["verdict"] = "PASS WITH WARNINGS"
                time.sleep(S.PAUSE)
            cards.append(c)
            made += 1
        if made:
            m["done"][k] = now
    return cards, len(bursts)


# ---------- the short lists ----------
def fetch_lists():
    feeds = [
        ("just graduated (pump.fun)", lambda: S.pumpfun_fresh(1, 2.5)[0]),
        ("trending 5m", lambda: S.get_slow(f"{S.GT}/solana/trending_pools?duration=5m&page=1").get("data") or []),
        ("trending 1h", lambda: S.get_slow(f"{S.GT}/solana/trending_pools?duration=1h&page=1").get("data") or []),
        ("busiest PumpSwap", lambda: S.get_slow(f"{S.GT}/solana/dexes/pumpswap/pools?sort=h24_tx_count_desc&page=1").get("data") or []),
    ]
    pools, read = {}, 0
    for name, fn in feeds:
        try:
            for p in fn():
                if p.get("attributes", {}).get("pool_created_at"):
                    pools.setdefault(p["id"], p)
            read += 1
        except Exception as e:
            S.say(f"list {name} failed ({e})")
        time.sleep(S.PAUSE)
    return list(pools.values()), read, len(feeds)


# ---------- one coin, the same checks as the GitHub scan ----------
def check_one(k, src, pair=None):
    p = pair or S.find_pair(k["token"], src["dexChain"])
    if not p:
        return None
    c = S.check(p, tiny_ok=src.get("tinyOk", False))
    c["tpb"], c["buyers24"] = k["tpb"], k["buyers24"]
    if k["tpb"] and k["tpb"] > 10:
        c["fails"].append(f"{k['tpb']:.0f} buys per buyer in 24h: run by bots")
        c["verdict"] = "FAIL"
    elif k["tpb"] and k["tpb"] > 3.5:
        c["warns"].append(f"{k['tpb']:.1f} buys per buyer in 24h: looks like bot churn")
    if k["buyers24"] and k["buyers24"] < 300 and c["mc"] > 1e6:
        c["fails"].append(f"Only {k['buyers24']} real buyers in 24h for a {S.money(c['mc'])} coin")
        c["verdict"] = "FAIL"
    if c["verdict"] == "PASS" and c["warns"]:
        c["verdict"] = "PASS WITH WARNINGS"
    return c


def big_lane(rejected, seen, now):
    """Safe coins the scanner rejects only for a market cap over $5M, for the "Big coins" playbook. Up to 2 per cycle."""
    cards, done = [], 0
    for r in sorted(rejected, key=lambda r: r["ageH"]):
        if done >= 2:
            break
        if not r["reason"].startswith("market cap over"):
            continue
        st = seen.get(r["token"])
        if st and now - st.get("last", 0) < RECHECK_S:
            continue
        seen.setdefault(r["token"], {"first": now, "firstAgeH": round(r["ageH"], 2)})
        seen[r["token"]].update(last=now, status="big")
        done += 1
        src = S.SOURCES["pumpfun"]
        S.say(f"Big coins: checking {r['symbol']} ({r['ageH']:.1f}h old, {S.money(r['mc'])})")
        try:
            c = check_one(dict(r, tpb=None, buyers24=0), src)
        except Exception as e:
            S.say(f"{r['symbol']}: check failed ({e})")
            c = None
        time.sleep(1)
        if not c:
            continue
        c["fast"], c["firstSeenAgeH"], c["checkedAt"] = True, round(r["ageH"], 2), now_iso()
        if S.is_pass(c):
            S.add_info(c, src)
            time.sleep(S.PAUSE)
            S.add_big_trades(c, src)
            if S.is_pass(c):
                time.sleep(S.PAUSE)
                S.add_levels(c, src, 100)
            if c["verdict"] == "PASS" and c["warns"]:
                c["verdict"] = "PASS WITH WARNINGS"
            time.sleep(S.PAUSE)
        cards.append(c)
    return cards


def cycle(state, track, fast, books, out):
    """One pass: read the lists, check the coins not seen yet, paper-buy the passes. Returns True if files changed."""
    t0 = time.time()
    S.FEED_CACHE.clear()
    S.TAKEN.clear()
    pools, read, planned = fetch_lists()
    surv_pools = survivor_pools(track)
    curve_cands, curve_pools = curve_coins() if PB.lane_on("curve_run", "curve_quick") else ({}, [])
    seen = state.setdefault("seen", {})
    now = time.time()
    changed = False
    res = {"hours": 6, "started": now_iso(), "auto": True, "fast": True, "sources": []}
    for key in FAST_SOURCES:
        src = S.SOURCES[key]
        limits = dict(src["limits"], skipSeen=True)  # a coin counts once, for the first source that takes it
        src_pools = surv_pools if key == "survivors" else curve_pools if key == "curve" else pools
        prefix = {"survivors": "S:", "curve": "C:"}.get(key, "")
        keep, dropped, rejected = S.prefilter(src_pools, 6, limits)
        S.TAKEN.update(k["token"] for k in keep)
        todo = []
        for k in sorted(keep, key=lambda k: k["ageH"]):  # newest first: timing is the point of this loop
            tok = k["token"]
            if key == "survivors":
                # A coin that passed as a fresh graduate and is still alive at 6+ hours is exactly a survivor: it gets its own
                # entry here. Only the survivor playbooks' own trades count as "done" for this lane.
                if f"rec_surv:{tok}" in books.get("trades", {}) or f"surv_swing:{tok}" in books.get("trades", {}):
                    continue
            elif key == "curve":
                if f"curve_quick:{tok}" in books.get("trades", {}) or tok not in curve_cands:
                    continue
            elif tok in track:
                seen.setdefault(tok, {})["status"] = "passed"
                continue
            st = seen.get(prefix + tok)
            if st and (st.get("status") == "passed" or now - st.get("last", 0) < RECHECK_S):
                continue
            todo.append(k)
        todo = todo[:MAX_PER_SOURCE.get(key, MAX_NEW_PER_CYCLE)]
        cards = []
        for k in todo:
            sk = prefix + k["token"]
            seen.setdefault(sk, {"first": now, "firstAgeH": round(k["ageH"], 2)})
            seen[sk]["last"] = now
            seen[sk]["status"] = "unchecked"
            S.say(f"{src['label']}: checking {k['symbol']} ({k['ageH']:.1f}h old)")
            try:
                c = check_curve(k, curve_cands[k["token"]]) if key == "curve" else check_one(k, src)
            except Exception as e:
                S.say(f"{k['symbol']}: check failed ({e})")
                c = None
            time.sleep(1)
            if not c:
                continue
            c["fast"], c["firstSeenAgeH"], c["checkedAt"] = True, seen[sk].get("firstAgeH", round(k["ageH"], 2)), now_iso()
            if S.is_pass(c):
                S.add_info(c, src)
                time.sleep(S.PAUSE)
                S.add_big_trades(c, src)
                if S.is_pass(c):
                    time.sleep(S.PAUSE)
                    S.add_levels(c, src, S.PAPER.get(key, 250))
                if c["verdict"] == "PASS" and c["warns"]:
                    c["verdict"] = "PASS WITH WARNINGS"
                time.sleep(S.PAUSE)
            seen[sk]["status"] = "passed" if S.is_pass(c) else "failed" if c["verdict"] == "FAIL" else "unchecked"
            cards.append(c)
        failed_safety = [dict(token=c["token"], symbol=c["symbol"], name=c["name"], reason="failed safety: " + c["fails"][0],
                              pair=c["pair"], price=c["price"], liq=c["liq"], mc=c["mc"], ageH=c["age_h"]) for c in cards if c["verdict"] == "FAIL"]
        res["sources"].append(dict(key=key, label="Fast: " + src["label"], looked=len(src_pools), pagesRead=read, pagesPlanned=planned,
                                   rejected=failed_safety + rejected, dropped=[list(x) for x in dropped],
                                   passed=[c for c in cards if S.is_pass(c)], unchecked=[c for c in cards if c["verdict"] == "NOT CHECKED"],
                                   failed=[c for c in cards if c["verdict"] == "FAIL"]))
    # Big-coin lane: rejected only for size, checked for safety, paper traded by the "Big coins" playbook only
    big_rej = {r["token"]: r for s in res["sources"] if s["key"] not in ("survivors", "curve") for r in s["rejected"] if r["reason"].startswith("market cap over")}
    big_cards = big_lane(list(big_rej.values()), seen, now) if PB.lane_on("big") else []
    meta_cards, n_bursts = meta_lane(state, now) if PB.lane_on("meta_first", "meta_leader") else ([], 0)
    res["finished"] = now_iso()
    PB.backfill_mirrors(books)  # twin books (stop-slippage test) start with the whole history of their source book
    opened = PB.consider(books, [(c, s["key"]) for s in res["sources"] for c in s["passed"]] + [(c, "big") for c in big_cards if S.is_pass(c)]
                         + [(c, "meta") for c in meta_cards if S.is_pass(c)])
    res_main = dict(res, sources=[s for s in res["sources"] if s["key"] not in ("curve", "meta")])  # curve coins: playbooks only, the card plan makes no sense there
    added = S.log_passed(track, res_main)
    for s in res["sources"]:
        for c in s["passed"]:
            for k in (c["token"], "dip:" + c["token"]):
                if k in track and track[k].get("source") == s["key"]:  # not an older trade of the same coin from another source
                    track[k]["features"].update(fast=True, firstSeenAgeH=c["firstSeenAgeH"])
    ctl = S.log_control(track, res_main)
    changed = changed or added or ctl
    res["sources"].append(dict(key="big", label="Fast: Big coins (over $5M market cap, safe)", looked=len(big_rej), pagesRead=read, pagesPlanned=planned,
                               rejected=[], dropped=[], passed=[c for c in big_cards if S.is_pass(c)],
                               unchecked=[c for c in big_cards if c["verdict"] == "NOT CHECKED"], failed=[c for c in big_cards if c["verdict"] == "FAIL"]))
    res["sources"].append(dict(key="meta", label=f"Fast: Meta bursts (same new name launched 4+ times in 15 min; {n_bursts} live)", looked=len(state.get("meta", {}).get("coins", {})),
                               pagesRead=read, pagesPlanned=planned, rejected=[], dropped=[], passed=[c for c in meta_cards if S.is_pass(c)],
                               unchecked=[c for c in meta_cards if c["verdict"] == "NOT CHECKED"], failed=[c for c in meta_cards if c["verdict"] == "FAIL"]))
    # Rolling view for the page: passes of the last 6 hours, fails of the last 2
    cut_p, cut_f = time.time() - KEEP_PASSED_H * 3600, time.time() - KEEP_FAILED_H * 3600
    old = {s["key"]: s for s in fast.get("sources", [])}
    for s in res["sources"]:
        s.pop("rejected", None)
        prev = old.get(s["key"], {})
        s["passed"] = s["passed"] + [c for c in prev.get("passed", []) if S.ts_of(c["checkedAt"]) > cut_p and c["token"] not in {x["token"] for x in s["passed"]}]
        for part, cut in (("failed", cut_f), ("unchecked", cut_f)):
            s[part] = s[part] + [c for c in prev.get(part, []) if S.ts_of(c["checkedAt"]) > cut and c["token"] not in {x["token"] for x in s[part]}]
    fast.clear()
    fast.update(res)
    n_pass = sum(len(s["passed"]) for s in res["sources"])
    S.say(f"cycle done in {time.time() - t0:.0f}s: {len(pools)} pools, {added} new paper trades, {ctl} control, {opened} playbook trades, {n_pass} passes shown")
    return True  # fast.json changes every cycle (the finished time), track.json when trades were added


# ---------- git: pull the GitHub scan's latest.json and code, push our two files ----------
def git(*args):
    # ProtectHome hides /home/flipbot; git then warned on every cleanup, stopped cleaning and .git grew to 44 GB (Dec 23 2026)
    env = dict(os.environ, XDG_CONFIG_HOME=os.path.join(ROOT, ".git"))
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=180, env=env)


def weekly_backup(paths, out):
    """books.json and track.json (100 MB) are too big to commit every cycle, so they stay on the VPS (gitignored). Once a week a
    zipped copy goes to GitHub. Returns the files to push."""
    done = []
    for path in paths:
        gz = os.path.join(out, "backup", os.path.basename(path) + ".gz")
        stamp = os.path.join(out, "backup", os.path.basename(path) + ".date")
        try:
            last = float(open(stamp).read())
        except (OSError, ValueError):
            last = 0
        if time.time() - last < 7 * 86400 or not os.path.exists(path):
            continue
        os.makedirs(os.path.dirname(gz), exist_ok=True)
        with open(path, "rb") as src, gzip.open(gz + ".tmp", "wb") as dst:
            shutil.copyfileobj(src, dst)
        os.replace(gz + ".tmp", gz)
        with open(stamp, "w") as f:
            f.write(str(int(time.time())))
        done += [gz, stamp]
    return done


def clear_stale_rebase():
    """A rebase that was interrupted (Oct 23 2026) left .git/rebase-merge behind with only an autostash file; git then
    refuses every `pull --rebase` ("already a rebase-merge directory") and the VPS drifted 500 commits away from GitHub."""
    git("rebase", "--abort")
    for d in ("rebase-merge", "rebase-apply"):
        path = os.path.join(ROOT, ".git", d)
        if os.path.isdir(path):
            S.say(f"removing stale {d}")
            shutil.rmtree(path, ignore_errors=True)


def pull():
    clear_stale_rebase()
    r = git("pull", "--rebase", "--autostash", "origin", "main")
    if r.returncode:
        S.say(f"git pull --rebase failed: {(r.stderr or r.stdout).strip()[:160]}")
        clear_stale_rebase()
        # The VPS and GitHub change different files (books/track/fast here, latest/insights/yields there), so a plain
        # merge always works and cannot jam on many unpushed commits.
        r = git("pull", "--no-rebase", "--no-edit", "origin", "main")
        if r.returncode:
            S.say(f"git pull (merge) failed: {(r.stderr or r.stdout).strip()[:200]}")
            git("merge", "--abort")
            return False
    return True


def push(files):
    git("add", *files)
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    r = git("commit", "-q", "-m", f"Fast scan {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC")
    if r.returncode:
        S.say(f"git commit failed: {(r.stderr or r.stdout).strip()[:200]}")
        return False
    for attempt in range(3):
        r = git("push", "-q", "origin", "main")
        if r.returncode == 0:
            return True
        S.say(f"git push failed (try {attempt + 1}): {(r.stderr or r.stdout).strip()[:160]}")
        time.sleep(5)
        pull()
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--state", default=os.path.join(ROOT, "data"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data"))
    args = ap.parse_args()
    os.makedirs(args.state, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    state_path, track_path, fast_path = os.path.join(args.state, "seen.json"), os.path.join(args.out, "track.json"), os.path.join(args.out, "fast.json")
    books_path = os.path.join(args.out, "books.json")
    PB.DATA_DIR = args.out  # the live feed (scanner/feed.py) shares data/feed with the playbooks
    code0 = code_hash()
    last_check = 0
    while True:
        started = time.time()
        if not args.no_git:
            pull()
            if code_hash() != code0:
                S.say("scanner code changed: restarting")
                sys.exit(0)  # systemd starts us again with the new code
        state, track, fast, books = load(state_path, {}), load(track_path, {}), load(fast_path, {}), load(books_path, {})
        try:
            cycle(state, track, fast, books, args.out)
        except Exception as e:
            S.say(f"cycle failed ({e})")
        try:
            MJ.step(books, S.say)
        except Exception as e:
            S.say(f"majors failed ({e})")
        if time.time() - last_check > CHECK_EVERY_S:
            cache = {}
            try:
                n = S.check_results(track, cache)
                S.say(f"{n} paper positions re-checked")
            except Exception as e:
                S.say(f"re-check failed ({e})")
            try:
                n = PB.check_books(books, cache)
                S.say(f"{n} playbook trades re-checked")
            except Exception as e:
                S.say(f"playbook re-check failed ({e})")
            last_check = time.time()
        # forget coins not seen for a day, so the state file stays small
        cut = time.time() - 86400
        state["seen"] = {k: v for k, v in state.get("seen", {}).items() if v.get("last", 0) > cut}
        save(state_path, state)
        save(track_path, track)
        save(fast_path, fast)
        save(books_path, books)
        try:
            SUM.write(books, args.out)  # small file for the strategy page
        except Exception as e:
            S.say(f"strategies.json failed: {str(e)[:160]}")
        if not args.no_git:
            files = [fast_path, os.path.join(args.out, "strategies.json")] + weekly_backup([books_path, track_path], args.out)
            push([os.path.relpath(f, ROOT) for f in files if os.path.exists(f)])  # data/feed, books.json and track.json stay on the VPS
        if args.once or not args.loop:
            break
        time.sleep(max(20, CYCLE_S - (time.time() - started)))


if __name__ == "__main__":
    main()
