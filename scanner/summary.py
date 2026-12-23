#!/usr/bin/env python3
"""Small file for the strategy page: data/books.json (70 MB) -> data/strategies.json (well under 1 MB).

One entry per strategy. Strategies with a real-chain-price twin are scored ONLY on that twin, because paper prices flatter
(or misjudge) fast coins. Curve and meta books have no twin (the feed cannot watch a bonding curve) and are marked paper.
A trade counts only when it is honest:
  - bought between 60 s before and 12 h (limit buys) / 30 min (market buys) after its signal. Until Dec 23 2026 a twin could
    pick up an old feed file of the same coin and "buy" hours before the signal; most survivor twins were like that.
  - worth under 10x at the end. The four cases up to Dec 23 2026 were all one coin (GWEI) with a broken price.
Run: python3 scanner/summary.py [data dir]
"""
import json, os, sys
from datetime import datetime, timezone

import majors as MJ
import playbooks as PB

SKIP = {"trail_tight_s15", "trail_tight_s20"} | PB.RECORDERS  # fill-quality tests and price recorders, not strategies
MAX_MULT = 10


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def build(books):
    by = {}
    for t in books.get("trades", {}).values():
        by.setdefault(t["book"], []).append(t)
    out = []
    for key, b in PB.BOOKS.items():
        if key in SKIP or key.endswith("_chain"):
            continue
        real = key + "_chain" in PB.BOOKS
        rows, late, broken, missed, open_n = [], 0, 0, 0, 0
        window = 12 * 3600 if b.get("entry") == "limit" else 1800
        for t in by.get(key + "_chain" if real else key, []):
            if t.get("outcome") == "Missed":
                missed += 1
                continue
            if not t.get("final"):
                open_n += 1
                continue
            if not t.get("entry") or not t.get("exit"):
                continue
            mult = t["cash"] + t["pos"] * ((t.get("now") or t["entry"]) / t["entry"])
            lag = t["entryT"] - ts(t["logged"])
            if real and not -60 <= lag <= window:
                late += 1
                continue
            if t.get("outcome") == "Bad data" or mult > MAX_MULT:
                broken += 1
                continue
            rows.append((int(t["exit"]), round(t["size"] * (mult * (1 - PB.COST) - 1), 2), t))
        rows.sort(key=lambda r: r[0])
        out.append(dict(key=key, label=b["label"], rules=b["desc"], size=b["size"], real=real, stopped=key in PB.RETIRED, open=open_n, missed=missed, late=late, broken=broken,
                        trades=[[r[0], r[1]] for r in rows],
                        recent=[dict(s=r[2]["symbol"], u=r[2]["chart"], t=r[0], p=r[1], o=r[2]["outcome"].replace(" (real chain price)", "")) for r in rows[-10:][::-1]]))
    return dict(updated=books.get("updated"), cost=PB.COST, strategies=MJ.summary(books) + out)


def write(books, data_dir):
    path = os.path.join(data_dir, "strategies.json")
    with open(path + ".tmp", "w") as f:
        json.dump(build(books), f, separators=(",", ":"))
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    write(json.load(open(os.path.join(d, "books.json"))), d)
