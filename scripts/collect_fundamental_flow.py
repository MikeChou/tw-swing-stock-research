import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tw_swing.collector import collect_latest
from tw_swing.fundamental_flow import collect_flow_and_revenue

market = collect_latest()
dates = [v["trade_date"] for v in market.get("markets", {}).values()]
if not dates:
    raise SystemExit("No market date available")
trade_date = min(dates)
extra = collect_flow_and_revenue(trade_date)
out = ROOT / "artifacts"
out.mkdir(exist_ok=True)
(out / "fundamental_flow_coverage.json").write_text(
    json.dumps(extra, ensure_ascii=False, indent=2), encoding="utf-8")
coverage = {}
for market_name in ("TWSE", "TPEX"):
    flow = extra.get("flows", {}).get(market_name, [])
    revenue = extra.get("revenues", {}).get(market_name, [])
    coverage[market_name] = {
        "flow_rows": len(flow),
        "flow_usable": sum(1 for x in flow if x.get("usable")),
        "revenue_rows": len(revenue),
        "revenue_usable": sum(1 for x in revenue if x.get("usable")),
    }
print(json.dumps({"trade_date": trade_date, "coverage": coverage,
                  "errors": extra.get("errors"), "schemas": extra.get("schemas")},
                 ensure_ascii=False, indent=2))
