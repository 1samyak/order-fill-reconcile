# Order Fill Reconcile

An order can be cancelled after a legitimate partial execution. It can also be marked filled while an execution is missing from the export. This audit compares order quantities and statuses with the individual fills and keeps questionable records out of calculated fill totals.

## Run it against the included snapshot

```sh
python tool.py example.json
```

| Order | Reported state | Filled | Remaining | VWAP |
| --- | --- | ---: | ---: | ---: |
| O1 | FILLED | 10 | 0 | 101.2 |
| O2 | CANCELLED | 3 | 2 | 104 |

The result has `clean: true` in this fixture: the cancelled partial order is not an error. In other data, read `orphan_fills`, `rejected_fills` and each order's `issues` before accepting the reconciliation. A duplicate fill ID retains its first occurrence, quarantines subsequent occurrences, and prevents a clean result. Symbol/side mismatches are quarantined as well.

## Prepare the records

Orders specify unique ID, symbol, side, positive quantity and a state (`OPEN`, `PARTIAL`, `FILLED`, `CANCELLED` or `REJECTED`). Each fill supplies its own ID, order ID, symbol, side, positive quantity and price. VWAP is fill notional divided by filled quantity. Overfills, orphan fills and status/quantity inconsistencies are findings.

Use complete snapshots and incremental fills, not repeated cumulative quantities. The script is not an order lifecycle state machine: corrections, busts, replacements and venue-specific amendments need handling before export.

`analyze(payload)` returns the same result as the command. JSON decimal amounts are strings. The CLI exits 0 after producing a report even if `clean` is false; check that field in CI. Invalid data exits 2. Synthetic examples, no broker connection.

## Development

Python 3.10+, standard library.

```sh
python -m unittest discover -v
```

[MIT license](LICENSE).
