# Order Book Depth Check

Before measuring spreads or order-book imbalance from recorded snapshots, check that each side has usable levels in the expected order. A crossed book, duplicate price level or missing side can be a feed-quality problem rather than meaningful market information.

```sh
python tool.py example.json
```

The first synthetic snapshot has best bid 99.9, best ask 100.1 and spread 0.2. It is marked usable. The second has bid 100.2 against ask 100.1, so the result contains `CROSSED_BOOK` and `usable: false`.

## Snapshot checks

Supply complete snapshots, not incremental updates, with symbol, timezone-aware timestamp and arrays of `[price, size]` pairs for bids and asks.

- Prices and sizes must be strictly positive; malformed pairs are rejected.
- Bids should descend by price and asks ascend; each price level should occur once per side.
- Empty sides, locked/crossed prices, duplicate snapshots and out-of-order per-symbol timestamps are reported.
- Best bid and ask are calculated even if the supplied levels were unsorted.
- `usable` is true only if that snapshot has no findings.

The depth total sums displayed sizes. The optional imbalance is (bid size − ask size) / total size, null if total is zero. This is meaningful only across comparable depth coverage and is not a trade signal. Auctions, aggregation and ambiguous feed ordering can cause transient locked or crossed states; treat findings as prompts to inspect data, not evidence of manipulation.

Use Python 3.10+ and the standard library. `analyze(payload)` is the library entry point. The CLI emits JSON (Decimal strings); a report with flagged rows returns 0 and invalid input returns 2. Check `usable_count` when gating downstream processing.

```sh
python -m unittest discover -v
```

[MIT license](LICENSE).
