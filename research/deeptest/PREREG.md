# Deep test: rules and pass marks, written before the new data was downloaded (Dec 23 2026)

These lines are not changed after this commit. Anything found later is reported as extra, never as a pass.

## Strategies (3 families) and who loses money to us
1. **Crash bounce** (already live as paper). Losing side: holders who must sell at once (liquidated borrowers, panic). They pay for speed.
   - 1a: 24h drop of 25%+; 1b: 72h drop of 40%+. Buy at the next 4h open, sell all at +20%, stop 25%, out after 3 days, max 10 open, one per coin.
2. **Forced-selling crash.** Same as 1a, but only when open interest (counted in coins) of the coin's perpetual future also fell 15%+ in the same 24h. This tests the story in 1 directly: forced sellers leave a trace in open interest.
3. **Funding collector.** Losing side: borrowers who pay a fee every few hours to stay long with leverage. Buy the coin and short the same amount of its perpetual when the 7-day average funding is 0.03%+ per 8h; close when the 3-day average is under 0.01% or after 30 days. Max 10 open. Profit is counted on both legs' money (2x the bet).
- "Survivor, calm volume" is left out: I cannot name who loses to us and why.

## Data
- Binance archive data.binance.vision, monthly files, every USDT coin ever listed, removed coins included, Jan 2020 to Nov 2026. A coin counts only on dates it traded.
- Left out: the 58 coin names of the Dec 23 study, stablecoins, fiat, gold, tokenized stocks, leveraged tokens (UP/DOWN/BULL/BEAR).
- Coins are split by md5(symbol): even = set A (research), odd = set B (final check). Set B is not downloaded until a strategy passes stage 1, and is used once.
- Average volume $100K+ per 4h over the last 7 days. A candle touching stop and target counts as a stop. Stops fill 1% worse. If a coin stops trading or has a gap over 24h during a trade, it is sold at the last price minus 10%.
- Costs: 1% per round trip (live Jupiter quotes on Dec 23: 0.05% to 0.61% at $50 and $200 on 8 coins, calm market). Funding collector: 0.6% per round trip for both legs together, plus the real price gap between the legs.

## Stage 1, set A
- Frozen rules as above, plus a walk-forward: every half-year pick the best setting on all earlier data (highest t value by event), score it on the next half-year. Grids: crash 24h/72h x drop 15/20/25/30/40% x stop 15/25% x target 10/20/40% x 1/3/10 days; open-interest fall 5/10/15/25%; funding entry 0.02/0.03/0.05/0.1%.
- An event = all trades that start in the same 3-day block (30-day block for funding). All luck numbers re-draw events, not trades.
- Tries counted: 7,812 (Dec 23) + about 860 (fresh and survivor grids) + the grids above. Deflated Sharpe ratio on event returns with that number of tries; White's Reality Check on the Dec 23 rule table.
- Comparisons: random buy times in the same coin and same month; buying SOL (BTC before SOL was listed) at the same moments and selling when the trade ends. Same costs. For the funding collector also 4% a year on stablecoins.
- Pass: frozen rule average above zero after costs, walk-forward average above zero, better than each comparison with 5% or less chance of luck, Deflated Sharpe 95%+.

## Stage 2, set B, once
- Pass: average above zero after costs in 2020-2023 and in 2024-2026, better than each comparison, chance of luck 5% or less after Holm correction for the strategies tested here.
- Limit: sets A and B share crash days, so set B is new coins, not fully new market moods.

## How many trades we need (from the Dec 23 trades, 80% power, 5% one-sided)
- 1a: about 80 separate crash events if the true edge is +4% a trade, about 320 if it is +2%. Solana coins alone gave 97 events in 3 years, so 2.5 to 10 years of live paper trading.
- 1b: about 110 or 450 events; 54 in 3 years, so 6 to 25 years.

## Stop mark for live paper tests
- Stop when the paper book has lost $150, or when the re-draw by event says 90%+ chance that the true average is below zero after 20+ events.
