"use strict";

const COLUMNS = [
  "market", "symbol", "trade_date", "foreign_net", "trust_net",
  "dealer_net", "total_net", "captured_at", "source_endpoint"
];

function normalizeMarket(value) {
  const market = String(value || "").toUpperCase();
  if (market === "TWSE") return "TWSE";
  if (market === "TPEX") return "TPEX";
  throw new Error("market must be TWSE or TPEX");
}

function latestSnapshots(rows) {
  const byDate = new Map();
  for (const row of rows || []) {
    if (!row || !/^\d{4}-\d{2}-\d{2}$/.test(String(row.trade_date || ""))) continue;
    const current = byDate.get(row.trade_date);
    if (!current || String(row.captured_at || "") > String(current.captured_at || "")) {
      byDate.set(row.trade_date, row);
    }
  }
  return [...byDate.values()].sort((a, b) => b.trade_date.localeCompare(a.trade_date));
}

function aggregatePeriod(dates, rows, n) {
  const sample = dates.slice(0, n);
  const byDate = new Map((rows || []).map(row => [row.trade_date, row]));
  const matched = sample.map(date => byDate.get(date.trade_date)).filter(Boolean);
  const fields = ["foreign_net", "trust_net", "dealer_net", "total_net"];
  const result = {};
  for (const field of fields) {
    result[field.replace("_net", "")] = sample.length === n && matched.length === n
      ? {status: "complete", observations: n, net_shares: matched.reduce((sum, row) => sum + Number(row[field]), 0)}
      : {status: "insufficient_coverage", observations: matched.length, required: n, net_shares: null};
  }
  return result;
}

function buildAggregates(snapshotRows, flowRows) {
  const dates = latestSnapshots(snapshotRows);
  const byDate = new Map();
  for (const row of flowRows || []) {
    const snap = dates.find(x => x.trade_date === row.trade_date);
    if (!snap || String(snap.captured_at) !== String(row.captured_at)) continue;
    byDate.set(row.trade_date, row);
  }
  const matched = [...byDate.values()];
  const aggregates = {
    inst5: aggregatePeriod(dates, matched, 5),
    inst20: aggregatePeriod(dates, matched, 20)
  };
  const complete = aggregates.inst20.total.status === "complete";
  return {
    status: complete ? "ok" : "partial",
    trading_days_found: dates.length,
    trade_dates: dates.map(x => x.trade_date),
    aggregates,
    latest_daily: matched.find(x => x.trade_date === dates[0]?.trade_date) || null,
    missing_stock_dates: dates.filter(x => !byDate.has(x.trade_date)).map(x => x.trade_date),
    errors: [],
    method: "Supabase verified snapshots only; each market trading date is deduplicated to its latest fully matched succeeded capture. Missing stock observations are never treated as zero."
  };
}

function createSupabaseReader({url, key, fetchImpl = fetch}) {
  if (!url || !key) throw new Error("Supabase reader is not configured");
  const base = url.replace(/\/+$/, "");
  async function select(view, params, range = null) {
    const headers = {apikey: key, Authorization: "Bearer " + key, Accept: "application/json"};
    if (range) {
      headers.Range = range.start + "-" + range.end;
      headers["Range-Unit"] = "items";
    }
    const response = await fetchImpl(base + "/rest/v1/" + view + "?" + params.toString(), {
      headers,
      cache: "no-store"
    });
    if (!response.ok) {
      const detail = await response.text().catch(() => "");
      throw new Error("Supabase " + view + " HTTP " + response.status + (detail ? ": " + detail.slice(0, 180) : ""));
    }
    const data = await response.json();
    if (!Array.isArray(data)) throw new Error("Supabase " + view + " returned a non-array response");
    return data;
  }
  return {
    async daily({market, date}) {
      const params = new URLSearchParams({
        select: COLUMNS.join(","),
        market: "eq." + normalizeMarket(market),
        trade_date: "eq." + date,
        order: "captured_at.desc",
        limit: "5000"
      });
      const rows = [];
      const pageSize = 1000;
      for (let start = 0; start < 5000; start += pageSize) {
        const page = await select("v_verified_institutional_flows", params, {
          start, end: start + pageSize - 1
        });
        rows.push(...page);
        if (page.length < pageSize) break;
      }
      const bySymbol = new Map();
      for (const row of rows) if (!bySymbol.has(row.symbol)) bySymbol.set(row.symbol, row);
      return [...bySymbol.values()].map(row => ({
        market: row.market,
        symbol: row.symbol,
        trade_date: row.trade_date,
        foreign_net_shares: Number(row.foreign_net),
        trust_net_shares: Number(row.trust_net),
        dealer_net_shares: Number(row.dealer_net),
        total_net_shares: Number(row.total_net),
        source: row.source_endpoint
      }));
    },
    async history({market, symbol, to}) {
      const normalized = normalizeMarket(market);
      const dateParams = new URLSearchParams({
        select: "market,trade_date,captured_at,rows_inserted,matched_rows,unique_symbols",
        market: "eq." + normalized,
        trade_date: "lte." + to,
        order: "trade_date.desc,captured_at.desc",
        limit: "100"
      });
      const snapshots = await select("v_verified_institutional_snapshot_dates", dateParams);
      const dates = latestSnapshots(snapshots).slice(0, 20);
      if (!dates.length) return buildAggregates([], []);
      const dateList = dates.map(x => x.trade_date).join(",");
      const flowParams = new URLSearchParams({
        select: COLUMNS.join(","),
        market: "eq." + normalized,
        symbol: "eq." + symbol,
        trade_date: "in.(" + dateList + ")",
        order: "trade_date.desc,captured_at.desc",
        limit: "100"
      });
      const flows = await select("v_verified_institutional_flows", flowParams);
      return buildAggregates(dates, flows);
    }
  };
}

module.exports = {normalizeMarket, latestSnapshots, aggregatePeriod, buildAggregates, createSupabaseReader};
