# Results, Dec 23 2026 (rules in PREREG.md, locked in commit 2e6dde9b before the download)

Stage 1, set A: 270 usable coins (103 stopped trading before Nov 2026). All three families FAIL. Set B was not downloaded and stays unused.

| Strategy | Trades / events | Average after costs | Luck | vs random times | vs SOL | Walk-forward |
|---|---|---|---|---|---|---|
| 1a crash 1 day | 1,122 / 346 | -2.11% | 92% | +0.18% (42%) | -2.62% | -1.16% (crash family) |
| 1b crash 3 days | 619 / 175 | -0.64% | 67% | +3.11% (1%) | -0.20% | same |
| 2 forced selling | 171 / 86 | +0.54% | 39% | +1.97% (17%) | +1.44% (16%) | -0.39% |
| 3 funding collector | 864 / 55 | +0.21% | 23% | -0.06% (58%) | -9.76% | +0.65% (12%) |

- White's Reality Check on the 7,812 rules of Dec 23 (7,245 with 40+ trades): best rule p = 0.21; the two shipped crash rules p = 0.92 and 0.93.
- Deviations: 1a and 1b include 22 and 7 trades from 2017-2019. From 2020 on: -2.20% (1,100) and -0.73% (612). Wrapped coins (BETH, BNSOL) and KGST were also left out. The Deflated Sharpe bar (0.86 per event) is very harsh because many tried rules had few events; every strategy also fails without it.
- Engine check: the same code gives the Dec 23 numbers on the old Solana coins (172/76 trades, +4.0/+1.0%; 101/41, +7.3/+0.1%).
- Not used: recorded price paths and Helius swaps. They would only refine the fills of a strategy that passed.

Extra looks, chosen after seeing the results, so never a pass:
- Crash rules without the 10-trade limit: +2.11% and +1.02%, but without the best 3 events -0.21% and -0.16%; average per event -0.87% and -1.00%. The gain sits in a few market-wide crash days.
- Funding collector when the last 3 days are also at 0.03%+: 299 trades, +1.39% a trade on both legs' money (luck 1.1%, minus 4% a year on stablecoins +1.20%), about 6% a year on a 10-slot book, but 2026 -2.51% (32 trades), 28 of 299 coins rose 80%+ during the trade (short leg needs topping up), worst trade -83%, and it does not beat random times (29%) or SOL.
