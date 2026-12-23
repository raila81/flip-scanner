# Deep test, round 2: rules and pass marks, written before any new price was downloaded (Dec 23 2026)

Same test as PREREG.md. These lines are not changed after this commit. Anything found later is reported as extra, never as a pass.

## Three new ideas and who loses money to us
4. **New-coin fade.** Losing side: hype buyers in the first weeks, who buy from insiders and airdrop holders that want out.
   - Only coins whose futures started within 30 days of the coin's first Binance trade (spot or futures). 7 days after the futures start, short the coin's future and buy the same amount of the BTC future. Close after 60 days, or when the coin is 60% above the entry.
5. **Unlock fade.** Losing side: holders who do not read the unlock calendar. The team and early investors sell to them.
   - A planned one-day unlock for team and investors of 2%+ of all coins unlocked so far. Short the coin's future and buy the same amount of the BTC future 14 days before, close 7 days after. Same 60% stop.
6. **Trend riding.** Losing side: owners who sell winners too early, and buyers who react late. Rule taken from the old "turtle" traders, not fitted by us.
   - Buy the coin when a 4h close is above the highest close of the last 20 days. Sell when a 4h close is under the lowest close of the last 10 days. Trade at the next 4h open. No target.
- For all three: max 10 open, one per coin, equal size. When too many signals come at once, the order is md5(coin + time), not a choice.

## Data
- 4 and 5: every USDT future in the Binance archive, set A only (md5 of the coin name + USDT, even), removed coins and futures-only coins included, Jan 2020 to Nov 2026. 6: the set A spot coins of round 1. Same left-out list as round 1, plus stock, index and metal futures.
- Unlock calendar: DefiLlama public files, read Dec 23 2026. Weak spot: it is today's calendar, a date moved later would look known in advance. Coins matched by CoinGecko id and ticker.
- Set A was already used in round 1 for other ideas (crash, funding). Breakouts with other exits were tried on the 52 Solana coins on Dec 23.
- Average volume $100K+ per 4h over the last 7 days (for 4: since the start).
- Costs: 0.6% per round trip for both legs together, real funding on both legs. 6: 1%. Stops fill 3% worse than the level, or at the open if that is worse. If a coin stops trading during a trade, a short is closed 10% higher and a long 10% lower than the last price. Profit of 4 and 5 is counted on both legs' money.

## Stage 1, set A
- Frozen rules, plus walk-forward by half-year. Grids: 4: wait 3/7/14 days x hold 30/60/90 x stop 40/60/100%. 5: size 1/2/5% x start 7/14/30 days before x end 0/7/14 days after. 6: entry 10/20/40/55 days x exit 5/10/20 days, exit shorter than entry.
- Event = trades that start in the same block: 60 days for 4, 30 days for 5 and 6. Luck re-draws events.
- Comparisons. 4: the same trade at the same moment in coins listed over a year ago (average of up to 20 random ones). 5: the same trade in the same coin on random dates. 4 and 5 also against 4% a year on stablecoins. 6: random buy times in the same coin and month with the same exit, and SOL (BTC before SOL) over the same days.
- Pass: frozen rule average above zero after costs with 5% or less luck, walk-forward average above zero, better than each comparison with 5% or less luck, Deflated Sharpe 95%+ for every rule ever tried (8,740 so far + 66 new settings).
- Change from round 1, decided before seeing data: the Deflated Sharpe bar now uses the spread that pure luck gives at this number of events, 1/(events - 1). The old spread came from tiny samples and set a bar that no real strategy can reach. The old bar is still reported.
- If a rule passes everything except the every-rule-ever-tried mark, it is a "near miss": reported, not live, set B not opened without Rainer's yes.

## Stage 2, set B, once
- As in PREREG.md: average above zero in 2020-2023 and in 2024-2026, better than each comparison, luck 5% or less after Holm correction for the strategies tested there.
