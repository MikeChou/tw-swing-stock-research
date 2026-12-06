import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tw_swing.historical_prices import fetch_tpex_monthly_history

symbol = sys.argv[1] if len(sys.argv) > 1 else "3105"
year_month = sys.argv[2] if len(sys.argv) > 2 else datetime.now(timezone.utc).strftime("%Y-%m")
rows = fetch_tpex_monthly_history(symbol, year_month)
if not rows:
    raise SystemExit(f"No TPEx historical rows returned for {symbol} {year_month}")
dates = sorted(row["trade_date"] for row in rows)
payload = {
    "market": "TPEx",
    "symbol": symbol,
    "requested_month": year_month,
    "row_count": len(rows),
    "first_trade_date": dates[0],
    "last_trade_date": dates[-1],
    "source_endpoint": rows[0]["source_endpoint"],
    "price_adjustment": "unadjusted",
    "source_volume_unit": rows[0].get("source_volume_unit"),
    "source_turnover_unit": rows[0].get("source_turnover_unit"),
    "volume_unit_normalized_to": "shares",
    "turnover_unit_normalized_to": "TWD",
    "sample_rows": rows[:3],
}
out = ROOT / "artifacts"
out.mkdir(exist_ok=True)
(out / "tpex_historical_smoke.json").write_text(
    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(payload, ensure_ascii=False, indent=2))
