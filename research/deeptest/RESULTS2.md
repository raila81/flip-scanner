# Results, round 2, Dec 23 2026 (rules in PREREG2.md, locked in commit 8a333aa13 before the price download)

Stage 1, set A. All three ideas FAIL. Set B was not downloaded and stays unused.

| Strategy | Trades / events | Average after costs | Luck | Comparisons | Walk-forward |
|---|---|---|---|---|---|
| 4 new-coin fade | 167 / 35 | +0.95% | 31% | -1.88% vs older coins (83%), +0.47% vs 4% a year (40%) | -3.09% (96%) |
| 5 unlock fade | 353 / 68 | +0.94% | 13% | +0.08% vs random dates (46%), +0.72% vs 4% a year (19%) | +0.85% (28%) |
| 6 trend riding | 1,407 / 85 | -0.07% | 53% | -5.92% vs SOL (99%), -7.31% vs random times (100%) | +0.17% (52%) |

- Deflated Sharpe: 0.001, 0.000, 0.000 with the new bar; 0.000 for all with the old bar.
- 4: the coins did fall (median -11%), but 53 of 167 trades hit the stop or ended worse than -20%, and shorts paid 1.1% in funding. Shorting older coins at the same moments did better.
- 5: any random date in the same coins gave the same profit, so the calendar adds nothing at 2%+.
- 6: +4.25% a trade in 2020-23, -4.69% in 2024-26. The random-times comparison includes days before the breakout in the same month, so it is harsher than fair; the SOL comparison fails too.
- Check: 50 trades recalculated from the raw files with separate code, biggest difference 0.05 points.

Extra look, chosen after seeing the results, so never a pass:
- Unlock fade with unlocks of 5%+ only: 99 trades, 56 events, +2.34% (luck 4.2%, not corrected for picking it among 27 settings), +2.22% vs random dates (luck 6.3%). All 27 unlock settings were above zero, but they are mostly the same trades.
- Trend riding without the 10-trade limit: +2.95% on 6,432 trades, luck 12%.
