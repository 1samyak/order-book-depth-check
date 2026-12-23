"""Check order-book snapshots for invalid prices, ordering, duplicate levels and crossed markets."""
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
    rows=[];seen=set();last_time={}
    for book in payload["snapshots"]:
        symbol=nonempty(book["symbol"],"symbol")
        timestamp=ts(book["timestamp"])
        issues=[]
        if (symbol,timestamp) in seen:issues.append("DUPLICATE_SNAPSHOT")
        seen.add((symbol,timestamp))
        if symbol in last_time and timestamp<last_time[symbol]:issues.append("OUT_OF_ORDER_SNAPSHOT")
        last_time[symbol]=max(last_time.get(symbol,timestamp),timestamp)
        parsed={}
        for label in ("bids","asks"):
            levels=[]
            for i,level in enumerate(book[label]):
                if not isinstance(level,(list,tuple)) or len(level)!=2:raise ValueError("each level must be [price, size]")
                price=dec(level[0],"price",minimum=0,strict=True)
                size=dec(level[1],"size",minimum=0,strict=True)
                levels.append((price,size))
            prices=[p for p,q in levels]
            if len(prices)!=len(set(prices)):issues.append(f"DUPLICATE_{label.upper()}_LEVEL")
            if prices!=sorted(prices,reverse=label=="bids"):issues.append(f"UNSORTED_{label.upper()}")
            if not levels:issues.append(f"EMPTY_{label.upper()}")
            parsed[label]=levels
        best_bid=max((p for p,_ in parsed["bids"]),default=None)
        best_ask=min((p for p,_ in parsed["asks"]),default=None)
        spread=None;mid=None
        if best_bid is not None and best_ask is not None:
            spread=best_ask-best_bid;mid=(best_ask+best_bid)/2
            if spread<0:issues.append("CROSSED_BOOK")
            elif spread==0:issues.append("LOCKED_BOOK")
        depth={side:sum((q for _,q in levels),Decimal(0)) for side,levels in parsed.items()}
        imbalance=None
        if depth["bids"]+depth["asks"]>0:
            imbalance=(depth["bids"]-depth["asks"])/(depth["bids"]+depth["asks"])
        rows.append({"symbol":symbol,"timestamp":timestamp.isoformat(),"issues":issues,
                     "best_bid":best_bid,"best_ask":best_ask,"spread":spread,"mid":mid,
                     "depth_units":depth,"depth_imbalance":imbalance,
                     "usable":not issues})
    return {"snapshots":rows,"usable_count":sum(r["usable"] for r in rows)}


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
