# order-fill-reconcile

Compare order quantities and reported order states against aggregate partial fills.

## Quick start

Python 3.10+; no third-party dependencies.

```bash
python tool.py example.json
python -m unittest discover -v
```

This repository includes a complete synthetic input fixture, so neither a broker
account nor market data access is needed. Decimal results are JSON strings to
retain their precision; counts and flags are ordinary JSON numbers/booleans.
The command exits 2 on malformed input. Import `analyze(payload)` to use it in
your own scripts.

## Input and interpretation

Provide complete order and fill snapshots with stable unique IDs. Orders specify symbol, side, quantity, reported status OPEN/PARTIAL/FILLED/CANCELLED/REJECTED. Fills specify id, order_id, symbol, side, positive quantity and price.

The first occurrence of a duplicate fill ID wins and later rows are quarantined; mismatched identity is quarantined. Orphans, overfills and inconsistent status are flagged. A cancellation with partial fills is legitimate. VWAP = fill notionals / filled quantity. This is a static quantity audit, not an event-state machine; it does not handle venue corrections, replace chains, busts, or cumulative-vs-incremental fill semantics. Convert your venue feed to incremental fills before use. Findings are returned as JSON; `clean` is false when reconciliation issues exist.

## Example output highlights

Order O1 filled 10, VWAP 101.2; O2 cancelled with 3 filled and 2 remaining.

All data is synthetic. This is an engineering/diagnostic utility rather than
a trading recommendation, execution system, or a promise of results. Check
your source data, timestamps, units, and fee assumptions before relying on it.

## License

MIT.
