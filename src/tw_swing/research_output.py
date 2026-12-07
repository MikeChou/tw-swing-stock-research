"""Explainable S0 candidate research output built on the approved provisional scorer."""
from __future__ import annotations
from math import isfinite
from typing import Any
from .scoring import WEIGHTS, score_stock


def _reasons(score, inputs):
    d=score.details
    out=[]
    if inputs["sector_rs20"]>0: out.append(f"個股相對所屬市場指數 RS20 為正（{inputs['sector_rs20']:.2%}）")
    if inputs["revenue_yoy"]>0: out.append(f"最新公告月營收年增率為正（{inputs['revenue_yoy']:.2%}）")
    if d["flow5"]>0: out.append("近 5 日三大法人合計買超")
    if d["flow20"]>0: out.append("近 20 日三大法人合計買超")
    if inputs["closes"][-1]>d["ma20"]: out.append("收盤價位於 MA20 之上")
    if d["ma20"]>d["ma60"]: out.append("MA20 高於 MA60")
    if d["macd"] and d["macd"][0]>d["macd"][1]: out.append("MACD DIF 高於 Signal")
    return out or ["目前沒有符合既定正向條件的項目；保留分數明細供研究"]


def _conditions(score, inputs):
    d=score.details
    out=[]
    if inputs["closes"][-1]<=d["ma20"]: out.append("觀察收盤價能否重新站回 MA20")
    if d["ma20"]<=d["ma60"]: out.append("觀察 MA20 是否轉為高於 MA60")
    if d["macd"] and d["macd"][0]<=d["macd"][1]: out.append("觀察 MACD DIF 是否上穿 Signal")
    if d["rsi14"] is not None and d["rsi14"]>70: out.append("RSI 偏高，避免僅因短線強勢追價")
    if d["volume_ratio20"] is not None and d["volume_ratio20"]>3: out.append("成交量明顯放大，須確認收盤位置與後續承接")
    return out or ["持續追蹤既定技術與法人條件；本頁不產生正式買賣訊號"]


def build_research_watchlist(records: list[dict[str, Any]], limit: int=5) -> dict:
    """Score eligible records; exclude incomplete records without zero-filling."""
    if not isinstance(limit,int) or limit<1: raise ValueError("limit_must_be_positive_integer")
    accepted=[]; excluded=[]
    markets={"TWSE":{"accepted":0,"ignored":0},"TPEX":{"accepted":0,"ignored":0}}
    for row in records:
        market=row.get("market"); symbol=str(row.get("symbol") or "").strip()
        if market not in markets:
            excluded.append({"market":market or "UNKNOWN","symbol":symbol or "UNKNOWN","reason":"unsupported_or_missing_market"})
            continue
        try:
            if not symbol or not row.get("name") or not row.get("trade_date"): raise ValueError("missing_stock_identity_or_trade_date")
            inputs=row.get("score_inputs")
            if not isinstance(inputs,dict): raise ValueError("missing_score_inputs")
            score=score_stock(**inputs); close=inputs["closes"][-1]
            if not isinstance(close,(int,float)) or not isfinite(close) or close<=0: raise ValueError("invalid_observation_price")
            d=score.details
            item={
              "market":market,"symbol":symbol,"name":row["name"],"trade_date":row["trade_date"],"close":close,
              "score":score.total,
              "score_components":{"industry":score.sector,"fundamental":score.fundamental,"institutional":score.flow,"technical_price_volume":score.technical,"valuation_financial_risk":score.risk},
              "analysis_modules":{
                "industry":{"rs20":inputs["sector_rs20"],"breadth":inputs.get("sector_breadth")},
                "fundamental":{"revenue_yoy":inputs["revenue_yoy"],"revenue_3m_trend":inputs["revenue_3m_trend"]},
                "institutional":{"net_5":d["flow5"],"net_20":d["flow20"]},
                "technical":{"ma20":d["ma20"],"ma60":d["ma60"],"rsi14":d["rsi14"],"macd":d["macd"]},
                "volume":{"volume_ratio20":d["volume_ratio20"]},
                "valuation":{"pe":inputs["pe"],"eps":inputs["eps"]},
                "risk":{"risk_score":score.risk,"flags":score.flags}},
              "reasons":_reasons(score,inputs),
              "observation_price":{"latest_close":close,"ma20":d["ma20"],"ma60":d["ma60"]},
              "observation_conditions":_conditions(score,inputs),
              "risk_warnings":list(score.flags),
              "position_guidance":"依個人風險預算及實際停損距離計算；目前不自動決定投入金額或股數",
              "model_version":d["model_version"],"data_status":"scored_with_required_inputs"}
            accepted.append(item); markets[market]["accepted"]+=1
        except (KeyError,TypeError,ValueError) as exc:
            excluded.append({"market":market,"symbol":symbol or "UNKNOWN","reason":str(exc) or "invalid_scoring_input"})
            markets[market]["ignored"]+=1
    accepted.sort(key=lambda x:(x["score"],x["market"],x["symbol"]),reverse=True)
    selected=accepted[:limit]
    for rank,item in enumerate(selected,1): item["rank"]=rank
    return {"status":"ok" if selected else "no_eligible_candidates","ranking_type":"provisional_s0_research_watchlist",
      "model_version":"0.1-provisional","weights":dict(WEIGHTS),"candidate_count":len(selected),
      "eligible_count":len(accepted),"ignored_count":len(excluded),"markets":markets,"items":selected,
      "excluded":excluded,"warning":"研究候選排序；權重與規則尚未經完整回測驗證，不構成買賣訊號。缺少必要資料的個股直接排除，不以零值或平均分補足。"}
