#!/usr/bin/env python3
"""Independent checker for the Supplier Cost-Increase Tracker.

Second implementation, different language, written from the same rules the tool
was asked to follow — NOT translated from the tool's code. Where the tool keeps
one running fold per item, this walks the raw rows with explicit lists and
recomputes every quantity from scratch. If the two disagree, one of them is
wrong and you get to find out which before your price list does.

Usage:
  python3 checker.py                          # one run, defaults, human-readable
  python3 checker.py --scenarios grid.json    # many settings, JSON to stdout
"""
import csv, json, re, sys, datetime as dt
from statistics import median

DAY_MS = 30.44  # days per month, same definition the spec fixed

UNIT_WORDS = {"lb": "lb", "oz": "oz", "kg": "kg", "qt": "qt", "gal": "gal", "l": "l",
              "each": "ct", "ct": "ct", "sheet": "sheet", "unit": "ct"}
UNIT_RX = re.compile(r"^[a-z]+-(\d+(?:\.\d+)?)(lb|oz|kg|g|qt|gal|l|ml|ct)?$")

def parse_unit(u):
    s = (u or "").strip().lower()
    if not s: return None
    m = UNIT_RX.match(s)
    if m: return (float(m.group(1)), m.group(2) or "ct")
    if s in UNIT_WORDS: return (1.0, UNIT_WORDS[s])
    return None

def parse_date(s):
    s = (s or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    if not m: return None
    try:
        d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    if d.isoformat() != s: return None
    return d

def load_purchases(path):
    rows, refused = [], []
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        for li, rec in enumerate(rd, start=2):
            d = parse_date(rec["date"])
            if d is None:
                refused.append((li, "date")); continue
            try:
                qty = float(rec["qty"]); total = float(rec["total_paid"])
            except ValueError:
                refused.append((li, "number")); continue
            if not qty > 0:
                refused.append((li, "qty")); continue
            u = parse_unit(rec["unit"])
            if u is None:
                refused.append((li, "unit")); continue
            base_qty = qty * u[0]
            rows.append(dict(date=d, ds=rec["date"].strip(), supplier=rec["supplier"].strip(),
                             item=rec["item"].strip(), qty=qty, unit=rec["unit"].strip(),
                             base=u[1], base_qty=base_qty, total=total,
                             unit_cost=total / base_qty, line=li))
    rows.sort(key=lambda r: (r["date"], r["line"]))
    return rows, refused

def load_products(path):
    out = []
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        for rec in rd:
            ing = {}
            for part in rec["ingredients"].split(";"):
                if ":" in part:
                    k, v = part.split(":", 1)
                    if k.strip(): ing[k.strip()] = float(v)
            out.append((rec["product"].strip(), float(rec["price"]),
                        float(rec["units_sold_per_month"]), ing))
    return out

def wmean(pairs):
    tw = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / tw if tw > 0 else float("nan")

def detect_steps(series, step_pct, confirm_n):
    """Same rules, different mechanics: explicit candidate scan, no shared fold code."""
    if len(series) < 2:
        return [], 0.0, step_pct
    rels = [abs(series[i]["unit_cost"] - series[i-1]["unit_cost"]) / series[i-1]["unit_cost"]
            for i in range(1, len(series)) if series[i-1]["unit_cost"] > 0]
    scatter = median(rels) if rels else 0.0
    eff = max(step_pct, 3 * scatter)
    tol = max(eff / 2, 0.02)
    steps = []
    level, lw = series[0]["unit_cost"], series[0]["base_qty"]
    i = 1
    while i < len(series):
        p = series[i]
        move = (p["unit_cost"] - level) / level
        if abs(move) >= eff:
            lookahead = series[i+1:i+1+confirm_n]
            stayed = all(abs(q["unit_cost"] - p["unit_cost"]) / p["unit_cost"] <= tol for q in lookahead)
            if stayed and len(lookahead) >= confirm_n:
                steps.append(dict(date=p["ds"], frm=level, to=p["unit_cost"], pct=move,
                                  status="confirmed", seen=len(lookahead), need=confirm_n))
                level, lw = p["unit_cost"], p["base_qty"]
            elif stayed and len(lookahead) < confirm_n:
                steps.append(dict(date=p["ds"], frm=level, to=p["unit_cost"], pct=move,
                                  status="provisional", seen=len(lookahead), need=confirm_n))
                level, lw = p["unit_cost"], p["base_qty"]
            else:
                level = (level * lw + p["unit_cost"] * p["base_qty"]) / (lw + p["base_qty"])
                lw += p["base_qty"]
        else:
            level = (level * lw + p["unit_cost"] * p["base_qty"]) / (lw + p["base_qty"])
            lw += p["base_qty"]
        i += 1
    return steps, scatter, eff

def analyze(rows, refused, products, S):
    if not rows:
        return {}
    latest = max(r["date"] for r in rows)
    win_start = latest - dt.timedelta(days=S["baselineMonths"] * DAY_MS)
    year_start = latest - dt.timedelta(days=365)

    items = {}
    for r in rows:
        items.setdefault(r["item"], []).append(r)

    out_items = []
    for name in items:
        series = items[name]
        in_win = [r for r in series if r["date"] >= win_start]
        src = in_win if len(in_win) >= 2 else series
        baseline = wmean([(r["unit_cost"], r["base_qty"]) for r in src[:S["avgN"]]])
        current = wmean([(r["unit_cost"], r["base_qty"]) for r in src[-S["avgN"]:]])
        qty12 = sum(r["base_qty"] for r in series if r["date"] >= year_start)
        steps, scatter, eff = detect_steps(series, S["stepPct"], S["confirmN"])
        out_items.append(dict(item=name, supplier=series[-1]["supplier"], base=series[-1]["base"],
                              baseline=baseline, current=current,
                              pct=(current - baseline) / baseline, qty12=qty12,
                              annualImpact=(current - baseline) * qty12,
                              steps=steps, scatter=scatter, eff=eff,
                              provisional=any(s["status"] == "provisional" for s in steps)))
    out_items.sort(key=lambda i: -i["annualImpact"])

    supp = {}
    for it in out_items:
        s = supp.setdefault(it["supplier"], dict(supplier=it["supplier"], impact=0.0,
                                                 itemsUp=0, itemsDown=0, steps=0))
        s["impact"] += it["annualImpact"]
        if it["pct"] > 0.005: s["itemsUp"] += 1
        elif it["pct"] < -0.005: s["itemsDown"] += 1
        s["steps"] += len(it["steps"])
    suppliers = sorted(supp.values(), key=lambda s: -s["impact"])
    for s in suppliers:
        s["quiet"] = s["impact"] > 0 and s["steps"] == 0

    ix = {i["item"]: i for i in out_items}
    out_prods = []
    for (product, price, per_month, ing) in products:
        cb = sum(q * ix[k]["baseline"] for k, q in ing.items() if k in ix)
        cn = sum(q * ix[k]["current"] for k, q in ing.items() if k in ix)
        mb = (price - cb) / price
        mn = (price - cn) / price
        out_prods.append(dict(product=product, price=price, costBase=cb, costNow=cn,
                              marginBase=mb, marginNow=mn, drop=(mb - mn) * 100,
                              holdPrice=cn / (1 - mb) if mb < 1 else float("nan"),
                              holdDollar=price + (cn - cb)))
    out_prods.sort(key=lambda p: -p["drop"])

    kpis = dict(annualCreep=sum(max(0.0, i["annualImpact"]) for i in out_items),
                netAnnual=sum(i["annualImpact"] for i in out_items),
                worstSupplier=suppliers[0]["supplier"] if suppliers else None,
                worstItem=out_items[0]["item"] if out_items else None,
                underWater=sum(1 for p in out_prods if p["drop"] >= 3),
                provisionalCount=sum(1 for i in out_items if i["provisional"]),
                refusedCount=len(refused), itemCount=len(out_items), rowCount=len(rows))
    return dict(refused=[list(x) for x in refused], items=out_items,
                suppliers=suppliers, products=out_prods, kpis=kpis)

def main():
    import os
    def arg(flag, default):
        return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default
    here = os.path.dirname(os.path.abspath(__file__))
    rows, refused = load_purchases(arg("--purchases", os.path.join(here, "sample_purchases.csv")))
    products = load_products(arg("--products", os.path.join(here, "sample_products.csv")))
    if "--scenarios" in sys.argv:
        grid = json.load(open(sys.argv[sys.argv.index("--scenarios") + 1]))
        out = [analyze(rows, refused, products, S) for S in grid]
        json.dump(out, sys.stdout)
        return
    S = dict(baselineMonths=12, stepPct=0.03, avgN=3, confirmN=2)
    r = analyze(rows, refused, products, S)
    print(f"refused {len(r['refused'])} · items {r['kpis']['itemCount']} · creep ${r['kpis']['annualCreep']:.2f}/yr · provisional {r['kpis']['provisionalCount']}")
    for i in r["items"]:
        st = " | ".join(f"{s['date']} {s['pct']*100:+.1f}% {s['status']}" for s in i["steps"]) or "-"
        print(f"  {i['item']:18s} {i['baseline']:9.4f} -> {i['current']:9.4f} {i['pct']*100:6.1f}%  ${i['annualImpact']:9.2f}/yr  {st}")
    for p in r["products"]:
        print(f"  {p['product']:20s} margin {p['marginBase']*100:5.1f}% -> {p['marginNow']*100:5.1f}%  hold ${p['holdPrice']:.2f} / ${p['holdDollar']:.2f}")

if __name__ == "__main__":
    main()
