"""Compare order quantities and reported order states against aggregate partial fills."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone


def dec(value, field, *, minimum=None, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{field}: expected decimal")
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field}: expected finite decimal") from None
    if not n.is_finite():
        raise ValueError(f"{field}: expected finite decimal")
    if minimum is not None and (n <= minimum if strict else n < minimum):
        raise ValueError(f"{field}: out of range")
    return n


def ts(value):
    try:
        d = datetime.fromisoformat(value[:-1] + "+00:00" if isinstance(value, str) and value.endswith("Z") else value)
        if d.tzinfo is None or d.utcoffset() is None:
            raise ValueError
        return d.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise ValueError("timestamp must be ISO-8601 with explicit timezone") from None


def side(value):
    if value not in ("BUY", "SELL"):
        raise ValueError("side must be BUY or SELL")
    return 1 if value == "BUY" else -1


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: expected nonempty string")
    return value

def analyze(payload):
    orders = {}
    for order in payload["orders"]:
        key = nonempty(order["id"], "order_id")
        if key in orders:
            raise ValueError("duplicate order")
        state = order["status"]
        if state not in ("OPEN","PARTIAL","FILLED","CANCELLED","REJECTED"):
            raise ValueError("unknown order status")
        orders[key]={"id":key,"quantity":dec(order["quantity"],"quantity",minimum=0,strict=True),
                     "symbol":nonempty(order["symbol"],"symbol"),"side":side(order["side"]),
                     "reported_status":state,"filled_quantity":Decimal(0),"notional":Decimal(0),
                     "fill_count":0,"issues":[]}
    seen = set(); orphan=[]; rejected=[]
    for fill in payload["fills"]:
        fid=nonempty(fill["id"],"fill_id")
        oid=nonempty(fill["order_id"],"order_id")
        qty=dec(fill["quantity"],"quantity",minimum=0,strict=True)
        price=dec(fill["price"],"price",minimum=0,strict=True)
        sign=side(fill["side"])
        if fid in seen:
            rejected.append({"id":fid,"issue":"DUPLICATE_FILL"})
            continue
        seen.add(fid)
        if oid not in orders:
            orphan.append(fid);continue
        row=orders[oid]
        if row["symbol"]!=fill["symbol"] or row["side"]!=sign:
            rejected.append({"id":fid,"issue":"IDENTITY_MISMATCH"})
            row["issues"].append("IDENTITY_MISMATCH");continue
        row["filled_quantity"]+=qty;row["notional"]+=qty*price;row["fill_count"]+=1
    for row in orders.values():
        qty=row["quantity"];filled=row["filled_quantity"];state=row["reported_status"]
        row["remaining_quantity"]=qty-filled
        row["vwap"]=row["notional"]/filled if filled else None
        if filled>qty: row["issues"].append("OVERFILL")
        if state=="FILLED" and filled!=qty: row["issues"].append("FILLED_STATUS_MISMATCH")
        if state=="PARTIAL" and not 0<filled<qty: row["issues"].append("PARTIAL_STATUS_MISMATCH")
        if state=="OPEN" and filled!=0: row["issues"].append("OPEN_STATUS_MISMATCH")
        if state=="REJECTED" and filled!=0: row["issues"].append("REJECTED_HAS_FILL")
        # A cancelled order can legitimately contain fills.
        row.pop("side")
    return {"orders":list(orders.values()),"orphan_fills":orphan,"rejected_fills":rejected,
            "clean":not(orphan or rejected or any(r["issues"] for r in orders.values()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to a JSON input file")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as f:
            payload = json.load(f, parse_float=Decimal)
        print(json.dumps(analyze(payload), indent=2, default=str, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
