#!/usr/bin/env python3
"""Compare 2026 and 2027 blended parcel costs. Standard library only.

Interactive tool: https://crypto-mouse.com/carrier-surcharge-sheet/
"""
import argparse
import json
import math
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
COMPONENTS = ("residential", "das", "extended_das", "additional_handling")


def load_data():
    with (DATA / "surcharges.json").open(encoding="utf-8") as f:
        rates = {r["id"]: r for r in json.load(f)["surcharges"]}
    with (DATA / "calculator.json").open(encoding="utf-8") as f:
        config = json.load(f)
    return rates, config


def _num(value, fallback=0.0):
    if value is None or value == "":
        return float(fallback)
    try:
        n = float(value)
    except (TypeError, ValueError):
        return float(fallback)
    if not math.isfinite(n):
        raise ValueError("Inputs must be finite numbers.")
    return n


def _share(value):
    return min(100.0, max(0.0, _num(value))) / 100.0


def round_half_up(value):
    """Match JavaScript Math.round."""
    return math.floor(value + 0.5)


def calculate(carrier="ups", base=9.50, monthly_parcels=400, average_order_value=65,
              residential_pct=85, das_pct=25, extended_das_pct=8,
              additional_handling_pct=5, fuel_pct=None, overrides=None):
    """Return blended costs. Percentage inputs use 0-100, not 0-1.

    overrides maps a data id to {"value_2026": ..., "value_2027": ...},
    for example to model negotiated rates.
    """
    rates, config = load_data()
    carrier = carrier.lower()
    if carrier not in config["carriers"]:
        raise ValueError("carrier must be one of: ups, fedex, usps")
    c = config["carriers"][carrier]
    for key, change in (overrides or {}).items():
        if key not in rates:
            raise ValueError(f"Unknown rate id: {key}")
        for field, value in change.items():
            if field not in ("value_2026", "value_2027"):
                raise ValueError(f"Cannot override field: {field}")
            v = float(value)
            if not math.isfinite(v) or v < 0:
                raise ValueError("Overrides must be non-negative numbers.")
            rates[key][field] = v

    base = max(0.5, _num(base))
    volume = max(1, int(_num(monthly_parcels)) or 1)
    aov = max(1.0, _num(average_order_value) or 1.0)
    shares = {
        "residential": _share(residential_pct),
        "das": _share(das_pct),
        "extended_das": _share(extended_das_pct),
        "additional_handling": _share(additional_handling_pct),
    }
    fuel = rates[c["fuel"]]
    fuel_new = max(0.0, _num(fuel["value_2027"] if fuel_pct is None else fuel_pct)) / 100.0
    fuel_old = fuel["value_2026"] / 100.0 if carrier == "usps" else fuel_new

    sub_old = base + sum(shares[k] * rates[c[k]]["value_2026"] for k in COMPONENTS)
    sub_new = base * (1 + rates[c["gri"]]["value_2027"] / 100.0) + sum(
        shares[k] * rates[c[k]]["value_2027"] for k in COMPONENTS)
    old_total = sub_old * (1 + fuel_old)
    new_total = sub_new * (1 + fuel_new)
    diff = new_total - old_total
    return {
        "carrier": carrier,
        "effective_date": c["effective_date"],
        "monthly_parcels": volume,
        "cost_2026": old_total,
        "cost_2027": new_total,
        "increase_per_parcel": diff,
        "increase_pct": diff / old_total * 100.0 if old_total > 0 else 0.0,
        "monthly_margin_hit": round_half_up(diff * volume),
        "annual_margin_hit": round_half_up(diff * volume * 12),
        "shipping_pct_of_aov_2027": new_total / aov * 100.0,
    }


def fedex_dimension_billable_weight(weight, ship_date):
    """Minimum billable weight for a FedEx package triggering Additional Handling – Dimension."""
    rates, _ = load_data()
    r = rates["fedex_ah_min_weight"]
    d = ship_date if isinstance(ship_date, date) else date.fromisoformat(ship_date)
    weight = float(weight)
    if not math.isfinite(weight) or weight < 0:
        raise ValueError("weight must be a non-negative number.")
    minimum = r["value_2027"] if d >= date.fromisoformat(r["effective_date"]) else r["value_2026"]
    return max(weight, minimum)


def money(value, sign=False):
    if sign:
        return ("-" if value < 0 else "+") + "$" + format(abs(value), ",.2f")
    return ("-" if value < 0 else "") + "$" + format(abs(value), ",.2f")


def main(argv=None):
    _, config = load_data()
    d = config["default_inputs"]
    p = argparse.ArgumentParser(description="Compare 2026 and 2027 blended parcel costs.")
    p.add_argument("--carrier", choices=["ups", "fedex", "usps", "all"], default="all")
    p.add_argument("--base", type=float, default=d["base"], help="2026 base rate per parcel, USD")
    p.add_argument("--parcels", type=float, default=d["monthly_parcels"], help="Monthly parcels")
    p.add_argument("--aov", type=float, default=d["average_order_value"], help="Average order value, USD")
    p.add_argument("--residential", type=float, default=d["residential_pct"], help="Residential share, percent")
    p.add_argument("--das", type=float, default=d["das_pct"], help="DAS share, percent")
    p.add_argument("--extended-das", type=float, default=d["extended_das_pct"], help="Extended DAS share, percent")
    p.add_argument("--additional-handling", type=float, default=d["additional_handling_pct"], help="Additional Handling share, percent")
    p.add_argument("--fuel", type=float, default=None, help="2027 fuel surcharge, percent; defaults to each carrier's value")
    p.add_argument("--json", action="store_true", help="Print JSON")
    a = p.parse_args(argv)
    keys = list(config["carriers"]) if a.carrier == "all" else [a.carrier]
    results = [calculate(k, base=a.base, monthly_parcels=a.parcels, average_order_value=a.aov,
                         residential_pct=a.residential, das_pct=a.das, extended_das_pct=a.extended_das,
                         additional_handling_pct=a.additional_handling, fuel_pct=a.fuel) for k in keys]
    if a.json:
        print(json.dumps(results, indent=2))
        return
    for r in results:
        print(f"{r['carrier'].upper()} (effective {r['effective_date']}, {r['monthly_parcels']} parcels/month)")
        print("  2026 blended cost / parcel:", money(r["cost_2026"]))
        print("  2027 blended cost / parcel:", money(r["cost_2027"]))
        print("  Change / parcel:", money(r["increase_per_parcel"], sign=True), f"({r['increase_pct']:+.1f}%)")
        print("  Monthly margin hit: $" + format(r["monthly_margin_hit"], ","))
        print("  Annual margin hit: $" + format(r["annual_margin_hit"], ","))
        print(f"  Shipping percent of AOV (2027): {r['shipping_pct_of_aov_2027']:.1f}%")


if __name__ == "__main__":
    main()
