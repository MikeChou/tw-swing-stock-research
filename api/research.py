"""Vercel serverless adapter for the S0 research pipeline.

POST accepts normalized, point-in-time source records. It intentionally does
not invent a database schema or fetch unverified tables. GET reports that the
source adapter is not configured yet.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.research_pipeline import build_s0_research_result

MAX_BODY_BYTES = 2_000_000


def _response(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        _response(self, 204, {})

    def do_GET(self):
        _response(self, 503, {
            "status": "source_adapter_not_configured",
            "message": "S0 評分引擎已可由標準化資料呼叫；正式資料庫讀取介面尚未設定。"
        })

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                _response(self, 413, {"status": "error", "error": "invalid_request_body_size"})
                return
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("request_body_must_be_object")
            required = (
                "securities", "prices", "market_trade_dates", "institutional",
                "revenue", "valuation", "industry", "as_of_date", "as_of_timestamp"
            )
            missing = [key for key in required if key not in payload]
            if missing:
                raise ValueError("missing_required_fields:" + ",".join(missing))
            for key in required[:7]:
                if not isinstance(payload[key], (list, dict)):
                    raise ValueError("invalid_field_type:" + key)
            result = build_s0_research_result(
                securities=payload["securities"],
                prices=payload["prices"],
                market_trade_dates=payload["market_trade_dates"],
                institutional=payload["institutional"],
                revenue=payload["revenue"],
                valuation=payload["valuation"],
                industry=payload["industry"],
                as_of_date=str(payload["as_of_date"]),
                as_of_timestamp=str(payload["as_of_timestamp"]),
                limit=payload.get("limit", 5),
            )
            _response(self, 200, result)
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            _response(self, 400, {"status": "error", "error": str(exc)})
        except Exception:
            _response(self, 500, {"status": "error", "error": "research_pipeline_failed"})

    def log_message(self, fmt, *args):
        return
